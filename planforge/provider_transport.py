"""Run-local HTTP attempt controls for stateless native chat inference only.

Do not retry whole agent calls, tools, project writes, or partially received
successful responses. Never log URLs, bodies, headers, raw exception text or
SDK objects. Counts measure application-observed HTTP transport dispatch,
not requests received or completed by the remote service.
"""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import errno
import math
import random
import socket
import ssl
from time import monotonic

import httpx

# Only these responses have a deliberately supported retry classification.
_RETRY_HTTP = {408:"request_timeout",429:"rate_limited",502:"bad_gateway",
               503:"service_unavailable",504:"gateway_timeout"}
_RETRY_CONNECTION_ERRNOS = {errno.ECONNREFUSED,errno.ECONNRESET,errno.ENETUNREACH,
                            errno.EHOSTUNREACH,errno.ETIMEDOUT}
_ERROR_ACTIONS = {
    "authentication_failed":"Check the local provider API key and permissions.",
    "invalid_request":"Review model configuration and supported request schema.",
    "rate_limited":"Respect provider rate limits; retry explicitly after service recovery.",
    "quota_exhausted":"Check provider quota before retrying.",
    "provider_attempt_timeout":"Check provider latency and connectivity before retrying.",
    "response_interrupted":"The provider response was interrupted; retry the run explicitly if appropriate.",
    "provider_unavailable":"Check campus/VPN connectivity and provider service status.",
    "provider_policy_violation":"Inspect the local provider configuration and transport policy.",
}


class ProviderFailure(RuntimeError):
    """Fixed local exception, intentionally contains no upstream data."""
    def __init__(self, code):
        super().__init__("Provider execution stopped: " + code)
        self.code = code


def retry_after_seconds(value, *, now=None):
    """Return a finite nonnegative delay or None; never persist the header."""
    if not isinstance(value,str) or len(value)>128:
        return None
    try:
        delay = float(value)
    except ValueError:
        try:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                return None
            delay = (date - (now or datetime.now(timezone.utc))).total_seconds()
        except (ValueError,TypeError,OverflowError):
            return None
    return max(0.0,delay) if math.isfinite(delay) else None


def classify_exception(exc):
    if isinstance(exc,(TimeoutError,httpx.TimeoutException)):
        # No retry of write timeouts or unknown connection-pool failures.
        return "provider_attempt_timeout",isinstance(exc,(TimeoutError,httpx.ConnectTimeout,httpx.ReadTimeout))
    if isinstance(exc,httpx.ConnectError):
        # TLS/certificate errors and unidentified connection errors are not
        # assumed transient. Inspect types/errno, never exception strings.
        pending,seen,transient = [exc],set(),False
        while pending and len(seen)<12:
            item = pending.pop()
            if id(item) in seen:
                continue
            seen.add(id(item))
            if isinstance(item,ssl.SSLError):
                return "provider_unavailable",False
            if isinstance(item,socket.gaierror):
                transient |= item.errno == socket.EAI_AGAIN
            elif isinstance(item,OSError):
                transient |= item.errno in _RETRY_CONNECTION_ERRNOS
            pending.extend(x for x in (item.__cause__,item.__context__) if x is not None)
        return "provider_unavailable",transient
    return "provider_unavailable",False


def classify_status(status):
    if status in _RETRY_HTTP:
        return _RETRY_HTTP[status],True
    if status in (401,403):
        return "authentication_failed",False
    if 400<=status<500 or 300<=status<400:
        return "invalid_request",False
    return "provider_unavailable",False


@dataclass
class LogicalTurn:
    number: int
    span: object = None
    requests: int = 0


@dataclass
class Attempt:
    turn: LogicalTurn
    number: int
    started: float
    deadline: float
    span: object = None
    status: int | None = None
    ended: bool = False


class ProviderPolicy:
    def __init__(self,state,settings,*,clock=monotonic,sleep=asyncio.sleep,jitter=random.uniform):
        self.state = state
        self.timeout = settings.provider_attempt_timeout_seconds
        self.max_retries = settings.max_provider_retries
        self.max_attempts = settings.max_model_turns + self.max_retries
        self.clock,self.sleep,self.jitter = clock,sleep,jitter
        self.current = ContextVar("provider_logical_turn",default=None)
        self.attempts = self.retries = self.failures = 0
        self.enabled = False
        self.failure = None
        self.workflow_retryable = False
        self.client = None

    @contextmanager
    def scope(self,turn):
        token = self.current.set(turn)
        try:
            yield
        finally:
            self.current.reset(token)

    def remaining(self):
        return self.state.deadline-self.clock()

    def guard(self):
        self.state.check_deadline()
        if self.failure:
            raise ProviderFailure(self.failure)

    def event(self,kind,attempt,status,**fields):
        capture = self.state.capture
        if capture is not None and not capture.failed:
            meta = {"logical_turn":attempt.turn.number,"attempt":attempt.number,**fields}
            capture.emit(kind,actor=attempt.span.actor if attempt.span else "application",
                         status=status,span=attempt.span,payload=meta,metadata=meta)

    def start(self,turn,number):
        self.guard()
        if (self.attempts>=self.max_attempts or
                number>1 and self.retries>=self.max_retries):
            self.fail("provider_policy_violation")
        self.attempts += 1
        self.retries += int(number>1)
        now = self.clock()
        attempt = Attempt(turn,number,now,min(self.state.deadline,now+self.timeout))
        capture = self.state.capture
        if capture is not None:
            actor = turn.span.actor if turn.span else "application"
            attempt.span = capture.span("provider",actor,turn.span)
        self.event("provider_attempt",attempt,"started",
                   timeout_ms=max(0,int((attempt.deadline-now)*1000)),
                   transport_attempts=self.attempts,transport_retries=self.retries)
        return attempt

    def end(self,attempt,*,code=None,completion=None,cancelled=False):
        if attempt.ended:
            return
        attempt.ended = True
        if code and not cancelled:
            self.failures += 1
        self.event("provider_attempt_end",attempt,
                   "cancelled" if cancelled else "error" if code else "ok",
                   error_code=code,http_status=attempt.status,
                   completion=completion,duration_ms=max(0,int((self.clock()-attempt.started)*1000)))
        if attempt.span is not None:
            self.state.capture.close(attempt.span)

    def fail(self,code,*,workflow_retryable=False):
        if self.failure is None:
            self.failure = code
            self.workflow_retryable = workflow_retryable
        raise ProviderFailure(self.failure) from None

    def summary(self):
        return {"transport_attempts":self.attempts if self.enabled else None,
                "transport_retries":self.retries if self.enabled else None,
                "transport_errors":self.failures if self.enabled else None,
                "transport_attempt_budget":self.max_attempts,
                "transport_retry_budget":self.max_retries,
                "transport_observed":self.enabled,
                "provider_failure_code":self.failure,
                "provider_workflow_retryable":self.workflow_retryable if self.enabled else None}

    def action(self):
        return _ERROR_ACTIONS.get(self.failure,_ERROR_ACTIONS["provider_unavailable"])

    async def close(self):
        if self.client is not None:
            await self.client.close()

    def retry_budget_exhausted(self,attempt):
        return attempt.number>=2 or self.retries>=self.max_retries or self.attempts>=self.max_attempts

    async def backoff(self,attempt,code,after):
        # At most one retry per turn, exponential base (0.25s first retry)
        # with bounded positive jitter; respect valid Retry-After or decline.
        if self.retry_budget_exhausted(attempt):
            return False
        delay = max(0.25 * 2**(attempt.number-1)+self.jitter(0.0,0.25),after or 0.0)
        if delay>=self.remaining():
            return False
        self.event("provider_retry",attempt,"info",error_code=code,
                   delay_ms=int(delay*1000),next_attempt=attempt.number+1)
        await self.sleep(delay)
        self.guard()
        return True


class DeadlineStream(httpx.AsyncByteStream):
    """Enforce an absolute attempt deadline on all response body reads.

    After successful response headers, never replay the request. An early close
    is explicitly distinguished from actual EOF; SDK finalization is separate.
    """
    def __init__(self,stream,policy,attempt):
        self.stream,self.policy,self.attempt = stream,policy,attempt

    async def __aiter__(self):
        iterator = self.stream.__aiter__()
        try:
            while True:
                left = self.attempt.deadline-self.policy.clock()
                if left<=0:
                    raise TimeoutError
                try:
                    async with asyncio.timeout(left):
                        chunk = await iterator.__anext__()
                except StopAsyncIteration:
                    self.policy.end(self.attempt,completion="body_eof")
                    return
                yield chunk
        except asyncio.CancelledError:
            self.policy.end(self.attempt,code="cancelled",cancelled=True)
            raise
        except (TimeoutError,httpx.TimeoutException):
            self.policy.end(self.attempt,code="provider_attempt_timeout")
            self.policy.fail("provider_attempt_timeout")
        except Exception:
            self.policy.end(self.attempt,code="response_interrupted")
            self.policy.fail("response_interrupted")

    async def aclose(self):
        try:
            await self.stream.aclose()
        finally:
            self.policy.end(self.attempt,completion="response_closed")


class BoundedTransport(httpx.AsyncBaseTransport):
    def __init__(self,policy,endpoint,*,inner=None):
        self.policy = policy
        self.endpoint = httpx.URL(endpoint)
        self.inner = inner if inner is not None else httpx.AsyncHTTPTransport(retries=0,trust_env=False)

    async def aclose(self):
        await self.inner.aclose()

    async def handle_async_request(self,request):
        policy = self.policy
        policy.guard()
        turn = policy.current.get()
        # This is deliberately not a generic retry client. Block other paths,
        # redirects, ambiguous writes and any unexpected SDK duplicate request.
        if (turn is None or turn.requests or request.method!="POST" or
                request.url!=self.endpoint):
            policy.fail("provider_policy_violation")
        turn.requests += 1
        try:
            body = request.content
        except httpx.RequestNotRead:
            policy.fail("provider_policy_violation")
        for number in (1,2):
            attempt = policy.start(turn,number)
            # Replay only the buffered stateless inference request, never any
            # application tool or surrounding agent execution.
            clone = httpx.Request(request.method,request.url,headers=request.headers,
                                  content=body,extensions=dict(request.extensions))
            response = None
            try:
                left = attempt.deadline-policy.clock()
                if left<=0:
                    raise TimeoutError
                async with asyncio.timeout(left):
                    response = await self.inner.handle_async_request(clone)
                attempt.status = response.status_code
            except asyncio.CancelledError:
                policy.end(attempt,code="cancelled",cancelled=True)
                raise
            except Exception as exc:
                code,retry = classify_exception(exc)
                policy.end(attempt,code=code)
                if retry and await policy.backoff(attempt,code,None):
                    continue
                policy.fail(code,workflow_retryable=retry and policy.retry_budget_exhausted(attempt)
                            and policy.remaining()>0)
            if 200<=response.status_code<300:
                response.stream = DeadlineStream(response.stream,policy,attempt)
                return response
            code,retry = classify_status(response.status_code)
            after = retry_after_seconds(response.headers.get("retry-after"))
            # Honor explicit provider opt-out without ever persisting headers.
            if response.headers.get("x-should-retry","").lower()=="false":
                retry = False
            # Do not expose upstream error bodies to the SDK/logging. In
            # particular, distinguish explicit quota exhaustion from a rate
            # limit using a bounded read of the error code only.
            try:
                if response.status_code==429:
                    import json
                    raw = bytearray()
                    left = max(0.0,attempt.deadline-policy.clock())
                    async with asyncio.timeout(left):
                        async for chunk in response.aiter_bytes():
                            if len(raw)+len(chunk)>16384:
                                break
                            raw.extend(chunk)
                    try:
                        data = json.loads(raw)
                        error = data.get("error",{}) if isinstance(data,dict) else {}
                        if isinstance(error,dict) and error.get("code") in ("insufficient_quota","quota_exceeded","billing_hard_limit_reached"):
                            code,retry = "quota_exhausted",False
                    except (ValueError,UnicodeError,RecursionError):
                        pass
            except asyncio.CancelledError:
                policy.end(attempt,code="cancelled",cancelled=True)
                raise
            except Exception:
                retry = False
            finally:
                await response.aclose()
            policy.end(attempt,code=code)
            if retry and await policy.backoff(attempt,code,after):
                continue
            # Do not bypass Retry-After (including unparseable header values)
            # or provider opt-out by starting a fresh workflow.
            policy.fail(code,workflow_retryable=retry and policy.retry_budget_exhausted(attempt)
                        and policy.remaining()>0 and response.headers.get('retry-after') is None)
        policy.fail("provider_policy_violation")
