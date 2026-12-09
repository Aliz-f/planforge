"""Provider controls: real pinned SDK loopback plus deterministic transport faults."""
import asyncio
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

from planforge.config import Settings
from planforge.journal_store import JournalStore
from planforge.observed import run_observed_plan
from planforge.provider_transport import (
    BoundedTransport, LogicalTurn, ProviderFailure, ProviderPolicy, retry_after_seconds,
    classify_exception,
)
from planforge.runtime import RunState
from test_orchestration import local_gateway


class ProviderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                                journal_db_path=Path(folder.name)/"execution.db")
        self.store = JournalStore.from_settings(self.settings)

    def invoke(self,faults=None,*,metadata=False,**overrides):
        with local_gateway("critic_fixed") as (gateway,_):
            gateway.faults = faults or {}
            gateway.stream_usage = True
            settings = replace(self.settings,base_url=gateway.base_url,**overrides)
            observed = asyncio.run(run_observed_plan("Plan a task manager",None,False,settings,
                capacity_hours=10,critic_enabled=True,store=self.store,
                capture_mode="metadata" if metadata else "detailed"))
            self.assertIsNone(gateway.failure)
        return observed,self.store.export_run(observed.run["run_id"]),gateway

    def test_native_wire_counts_without_retry(self):
        observed,data,gateway = self.invoke()
        self.assertEqual(observed.result["status"],"complete",observed.result)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["model_turns"],8)
        self.assertEqual(metrics["transport_attempts"],gateway.wire_requests)
        self.assertEqual(gateway.wire_requests,8)
        self.assertEqual(metrics["transport_retries"],0)
        self.assertEqual(metrics["transport_attempt_budget"],42)
        self.assertEqual(metrics["transport_errors"],0)
        starts = [e for e in data["events"] if e["kind"]=="provider_attempt"]
        ends = [e for e in data["events"] if e["kind"]=="provider_attempt_end"]
        self.assertEqual(len(starts),8)
        self.assertEqual({e["span_id"] for e in starts},{e["span_id"] for e in ends})
        model = {e["span_id"]:e for e in data["events"] if e["kind"]=="model_request"}
        for start in starts:
            self.assertEqual(start["actor"],model[start["parent_span_id"]]["actor"])
        self.assertEqual(data["run"]["settings_snapshot"]["provider_attempt_timeout_seconds"],45)
        self.assertEqual(metrics["token_usage"]["total_token_count"],160)

    def test_rate_limit_and_nested_transient_retry(self):
        error = {"error":{"message":"private-provider-error synthetic-key","code":"rate_limit_exceeded"}}
        observed,data,gateway = self.invoke({1:(429,{"Retry-After":"0.4"},error),
                                           3:(503,{},error)})
        self.assertEqual(observed.result["status"],"complete",observed.result)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual((metrics["model_turns"],metrics["transport_attempts"],
                          metrics["transport_retries"],metrics["transport_errors"]),(8,10,2,2))
        self.assertEqual(gateway.wire_requests,10)
        self.assertEqual(gateway.requests["architect"],1)
        self.assertEqual(metrics["tool_accepted"],4)
        self.assertEqual(metrics["token_usage"]["total_token_count"],160)
        retry = [e for e in data["events"] if e["kind"]=="provider_retry"]
        self.assertEqual([e["payload"]["error_code"] for e in retry],["rate_limited","service_unavailable"])
        self.assertGreaterEqual(retry[0]["payload"]["delay_ms"],400)
        self.assertEqual(retry[1]["actor"],"SoftwareArchitect")
        self.assertGreaterEqual(gateway.arrival_times[1]-gateway.arrival_times[0],0.39)
        self.assertNotIn("private-provider-error",json.dumps(data))
        self.assertNotIn("synthetic-key",json.dumps(data))

    def test_no_retry_auth_schema_quota_or_provider_opt_out(self):
        for status,headers,body,code in (
            (401,{},{},"authentication_failed"),(403,{},{},"authentication_failed"),
            (400,{},{},"invalid_request"),(501,{},{},"provider_unavailable"),
            (429,{},{"error":{"code":"insufficient_quota"}},"quota_exhausted"),
            (503,{"x-should-retry":"false"},{},"service_unavailable"),
            (302,{"Location":"https://example.invalid/v1/chat/completions"},{},"invalid_request"),
        ):
            with self.subTest(status=status,code=code):
                observed,data,gateway = self.invoke({1:(status,headers,body)})
                self.assertEqual(observed.result["status"],"error",observed.result)
                self.assertEqual(gateway.wire_requests,1)
                metrics = data["run"]["summary"]["metrics"]
                self.assertEqual(metrics["transport_attempts"],1)
                self.assertEqual(metrics["transport_retries"],0)
                self.assertEqual(metrics["provider_failure_code"],code)
                self.assertEqual(observed.result["tasks"],[])

    def test_one_retry_per_logical_call(self):
        observed,data,gateway = self.invoke({1:(503,{},{}),2:(503,{},{})})
        self.assertEqual(observed.result["status"],"error")
        self.assertEqual(gateway.wire_requests,2)
        self.assertEqual(data["run"]["summary"]["metrics"]["transport_retries"],1)
        self.assertEqual(data["run"]["summary"]["metrics"]["model_turns"],1)

    def test_global_retry_budget_and_zero_retry_mode(self):
        observed,data,gateway = self.invoke({1:(503,{},{}),3:(503,{},{})},max_provider_retries=1)
        self.assertEqual(observed.result["status"],"error",observed.result)
        self.assertEqual(gateway.wire_requests,3)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["transport_retries"],1)
        self.assertEqual(metrics["transport_attempts"],3)
        self.assertEqual(metrics["tool_accepted"],0)
        observed,data,gateway = self.invoke({1:(503,{},{})},max_provider_retries=0)
        self.assertEqual(gateway.wire_requests,1)
        self.assertEqual(data["run"]["summary"]["metrics"]["transport_retries"],0)

    def test_retry_after_exceeding_remaining_budget_does_not_retry(self):
        observed,data,gateway = self.invoke({1:(429,{"Retry-After":"9999"},{})})
        self.assertEqual(observed.result["status"],"error")
        self.assertEqual(gateway.wire_requests,1)
        self.assertFalse(any(e["kind"]=="provider_retry" for e in data["events"]))

    def test_metadata_capture_keeps_transport_metrics_only(self):
        observed,data,gateway = self.invoke({1:(502,{},{})},metadata=True)
        self.assertEqual(observed.result["status"],"complete",observed.result)
        metrics = data["run"]["summary"]["metadata"]["metrics"]
        self.assertEqual(metrics["transport_attempts"],9)
        self.assertEqual(metrics["transport_retries"],1)
        self.assertNotIn("Plan a task manager",json.dumps(data))
        self.assertEqual(data["run"]["journal_status"],"metadata")


class TransportUnitTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.settings = replace(Settings.from_env({}),provider_attempt_timeout_seconds=.03)
        self.state = RunState(max_tool_calls=16,max_revisions=2,timeout=10)
        self.delays = []
        async def sleep(seconds):
            self.delays.append(seconds)
        self.policy = ProviderPolicy(self.state,self.settings,sleep=sleep,jitter=lambda a,b:0)
        self.policy.enabled = True
        self.state.provider_policy = self.policy
        self.url = "https://example.invalid/v1/chat/completions"

    def request(self,url=None):
        return httpx.Request("POST",url or self.url,content=b"{}")

    async def test_header_timeout_retry_is_bounded(self):
        calls = 0
        async def handler(request):
            nonlocal calls
            calls += 1
            if calls == 1:
                await asyncio.sleep(.2)
            return httpx.Response(200,content=b"ok")
        transport = BoundedTransport(self.policy,self.url,inner=httpx.MockTransport(handler))
        with self.policy.scope(LogicalTurn(1)):
            response = await transport.handle_async_request(self.request())
            self.assertEqual(await response.aread(),b"ok")
            await response.aclose()
        self.assertEqual((calls,self.policy.attempts,self.policy.retries),(2,2,1))
        self.assertEqual(self.delays,[.25])
        await transport.aclose()

    async def test_stream_timeout_does_not_retry_after_response_headers(self):
        class SlowStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"partial"
                await asyncio.sleep(.2)
                yield b"late"
        async def handler(request):
            return httpx.Response(200,stream=SlowStream())
        transport = BoundedTransport(self.policy,self.url,inner=httpx.MockTransport(handler))
        with self.policy.scope(LogicalTurn(1)):
            response = await transport.handle_async_request(self.request())
            with self.assertRaises(ProviderFailure):
                await response.aread()
            await response.aclose()
        self.assertEqual((self.policy.attempts,self.policy.retries),(1,0))
        self.assertEqual(self.policy.failure,"provider_attempt_timeout")

    async def test_no_retry_partial_response_connection_failure(self):
        class BrokenStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"partial"
                raise httpx.ReadError("private")
        transport = BoundedTransport(self.policy,self.url,inner=httpx.MockTransport(
            lambda request:httpx.Response(200,stream=BrokenStream())))
        with self.policy.scope(LogicalTurn(1)):
            response = await transport.handle_async_request(self.request())
            with self.assertRaises(ProviderFailure):
                await response.aread()
            await response.aclose()
        self.assertEqual(self.policy.attempts,1)
        self.assertEqual(self.policy.failure,"response_interrupted")

    async def test_cancellation_never_retries(self):
        entered = asyncio.Event()
        async def handler(request):
            entered.set()
            await asyncio.sleep(10)
        transport = BoundedTransport(self.policy,self.url,inner=httpx.MockTransport(handler))
        with self.policy.scope(LogicalTurn(1)):
            task = asyncio.create_task(transport.handle_async_request(self.request()))
            await entered.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertEqual((self.policy.attempts,self.policy.retries),(1,0))
        self.assertIsNone(self.policy.failure)

    async def test_wrong_endpoint_rejected_before_dispatch(self):
        transport = BoundedTransport(self.policy,self.url,inner=httpx.MockTransport(
            lambda request:self.fail("unexpected request")))
        with self.policy.scope(LogicalTurn(1)),self.assertRaises(ProviderFailure):
            await transport.handle_async_request(self.request("https://example.invalid/project/write"))
        self.assertEqual(self.policy.attempts,0)

    async def test_duplicate_sdk_request_same_turn_rejected(self):
        transport = BoundedTransport(self.policy,self.url,inner=httpx.MockTransport(
            lambda request:httpx.Response(200,content=b"ok")))
        with self.policy.scope(LogicalTurn(1)):
            response = await transport.handle_async_request(self.request())
            await response.aread()
            await response.aclose()
            with self.assertRaises(ProviderFailure):
                await transport.handle_async_request(self.request())
        self.assertEqual(self.policy.attempts,1)

    def test_retry_after_and_nontransient_errors(self):
        now = datetime(2026,12,9,10,tzinfo=timezone.utc)
        self.assertEqual(retry_after_seconds("Wed, 09 Dec 2026 10:00:02 GMT",now=now),2)
        self.assertEqual(retry_after_seconds("1.5"),1.5)
        for value in ("nan","inf","invalid",None):
            self.assertIsNone(retry_after_seconds(value))
        self.assertFalse(classify_exception(httpx.WriteTimeout("private"))[1])
        self.assertFalse(classify_exception(httpx.ConnectError("unknown"))[1])
        self.assertTrue(classify_exception(httpx.ConnectTimeout("private"))[1])
