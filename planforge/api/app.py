"""FastAPI transport for the single local PlanForge Workspace."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import hashlib
import json
import secrets
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response, StreamingResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from planforge.config import Settings, load_settings
from planforge.inspection import journal_bytes, journal_jsonl
from planforge.journal import MAX_EVENTS, TERMINAL_STATES
from planforge.safety import contains_configured_secret
from planforge.workspace import Workspace, WorkspaceError, WorkspaceNotFound

from .schemas import Accepted, Answer, Consent, CreateProject, Delete, Identifier, Purge, Start
from .security import LocalSecurity, error

PREFIX = "/api/v1"
RunId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Cursor = Annotated[int, Query(ge=0, le=MAX_EVENTS)]
MAX_SUBMISSIONS = 1024


class ApiError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def missing():
    return ApiError(404, "not_found", "Requested record is unavailable.")


def conflict():
    return ApiError(409, "conflict", "Operation is not available in the current state.")


def create_app(settings: Settings | None = None, *, workspace_factory=Workspace):
    """Explicit test-only factory injection; production creates one real owner."""
    settings = settings if settings is not None else load_settings()
    csrf = secrets.token_urlsafe(32)

    @asynccontextmanager
    async def lifespan(app):
        owner = await asyncio.to_thread(workspace_factory, settings)
        app.state.owner = owner
        app.state.submissions = {}
        app.state.submission_lock = asyncio.Lock()
        try:
            yield
        finally:
            await asyncio.to_thread(owner.close)

    app = FastAPI(title="PlanForge local API", version="1", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=PREFIX + "/openapi.json")
    app.add_middleware(LocalSecurity, port=settings.ui_port, token=csrf)

    @app.exception_handler(ApiError)
    async def api_error(request, exc):
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error(422, "invalid_request", "Invalid request fields or values.")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        return error(exc.status_code, "http_error", "HTTP request unavailable.")

    @app.exception_handler(Exception)
    async def internal(request, exc):
        return error(503, "unavailable", "Local service unavailable. Inspect state before retrying.")

    def check(value):
        if contains_configured_secret(value, settings.api_key):
            raise ApiError(422, "sensitive_input", "Sensitive content is not permitted.")
        return value

    def safe(value):
        if contains_configured_secret(value, settings.api_key):
            raise ApiError(503, "unavailable", "Requested data cannot be displayed.")
        return value

    async def settle(future, *, timeout=5, command=False):
        try:
            # Disconnect and HTTP timeout never cancel the admitted owner command.
            value = await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(future)), timeout)
            return safe(value)
        except WorkspaceNotFound:
            raise missing() from None
        except WorkspaceError:
            if command:
                raise conflict() from None
            raise ApiError(503, "unavailable", "Local record temporarily unavailable.") from None
        except TimeoutError:
            raise ApiError(503, "outcome_unknown" if command else "unavailable",
                           "Inspect the exact local state before retrying.") from None

    async def query(action, *args):
        check(list(args))
        try:
            future = app.state.owner.submit(action, *args)
        except WorkspaceError:
            raise ApiError(503, "unavailable", "Local workspace unavailable.") from None
        return await settle(future)

    async def command(action, *args):
        try:
            future = app.state.owner.submit(action, *args)
        except WorkspaceError:
            raise ApiError(503, "unavailable", "Local workspace unavailable.") from None
        return await settle(future, timeout=30, command=True)

    async def submit(action, payload, *args):
        # Manager's durable ID dedupe remains authoritative. This process additionally
        # binds each ID to its exact intent; old IDs after restart fail closed.
        data = check(payload.model_dump(mode="json"))
        key = payload.submission_id
        digest = hashlib.sha256(json.dumps([action, args[0] if action != "start" else None, data],
                                           sort_keys=True, allow_nan=False).encode()).hexdigest()
        async with app.state.submission_lock:
            previous = app.state.submissions.get(key)
            if previous is not None:
                if previous[0] != digest:
                    raise conflict()
                future = previous[1]
            else:
                if len(app.state.submissions) >= MAX_SUBMISSIONS:
                    raise ApiError(503, "submission_limit", "Local submission registry full; restart explicitly.")
                if await query("submission_exists", key):
                    raise conflict()
                try:
                    future = app.state.owner.submit(action, *args, key)
                except WorkspaceError:
                    raise ApiError(503, "unavailable", "Local workspace unavailable.") from None
                app.state.submissions[key] = (digest, future)
        return Accepted(run_id=await settle(future, timeout=30, command=True))

    async def page(run_id, after_seq):
        value = await query("inspection", run_id, after_seq)
        if value is None:
            raise missing()
        return value

    async def exact(run_id):
        value = await page(run_id, 0)
        live = await query("snapshot", run_id)
        successor = None
        if live and live["run"]["run_id"] != run_id:
            successor = live["run"]["run_id"]
            live = None
        operation = value["run"]["settings_snapshot"].get("operation")
        pending = bool(live and live["live_pending"])
        if operation is not None:
            pending = pending or not await query("idle")
        return {"run": live["run"] if live else value["run"],
                "control": live["control"] if live else value["control"],
                "result": live["result"] if live else None,
                "elapsed_ms": live["elapsed_ms"] if live else None,
                "live_pending": pending, "save_available": bool(live and live["save_available"]),
                "successor_run_id": successor}

    @app.get("/health")
    async def health():
        return {"ready": True}

    @app.get(PREFIX + "/workspace")
    async def workspace():
        return safe({"idle": await query("idle"), "journal": await query("journal_health"),
                     "credential_configured": bool(settings.api_key),
                     "limits": {"max_input_chars": settings.max_input_chars,
                                "max_queued_runs": settings.max_queued_runs,
                                "max_model_turns": settings.max_model_turns,
                                "max_tool_calls": settings.max_tool_calls,
                                "capture_mode": settings.journal_mode},
                     "csrf_token": csrf})

    @app.get(PREFIX + "/runs")
    async def runs():
        return await query("api_runs")

    @app.post(PREFIX + "/runs", response_model=Accepted, status_code=202)
    async def start(payload: Start):
        return await submit("start", payload, payload.request, payload.options())

    @app.get(PREFIX + "/runs/{run_id}")
    async def run(run_id: RunId):
        return await exact(run_id)

    @app.get(PREFIX + "/runs/{run_id}/events")
    async def events(run_id: RunId, after_seq: Cursor = 0):
        return await page(run_id, after_seq)

    @app.get(PREFIX + "/runs/{run_id}/stream")
    async def stream(run_id: RunId, request: Request, after_seq: Cursor = 0):
        last = request.headers.get("last-event-id")
        if last is not None:
            if not last.isascii() or not last.isdecimal() or len(last) > 4 or int(last) > MAX_EVENTS:
                raise ApiError(422, "invalid_cursor", "Invalid stream cursor.")
            after_seq = max(after_seq, int(last))
        initial = await page(run_id, after_seq)

        async def frames():
            cursor = after_seq
            current = initial
            previous = None
            try:
                while not await request.is_disconnected():
                    status = await exact(run_id)
                    control = {"state": status["run"]["state"], "control": status["control"],
                               "live_pending": status["live_pending"],
                               "successor_run_id": status["successor_run_id"]}
                    if current["events"] or previous != control:
                        payload = {**current, "status": control}
                        yield "id: %d\nevent: page\ndata: %s\n\n" % (
                            current["cursor"], json.dumps(payload, ensure_ascii=True, allow_nan=False))
                        cursor = current["cursor"]
                        previous = control
                    if (not current["more"] and control["state"] in TERMINAL_STATES
                            and not control["live_pending"]):
                        break
                    if not current["more"]:
                        yield ": keepalive\n\n"
                        await asyncio.sleep(.5)
                    current = await page(run_id, cursor)
            except ApiError as exc:
                yield "event: unavailable\ndata: %s\n\n" % json.dumps(
                    {"error": {"code": exc.code, "message": exc.message}})
        return StreamingResponse(frames(), media_type="text/event-stream",
                                 headers={"X-Accel-Buffering": "no"})

    @app.get(PREFIX + "/runs/{run_id}/recorded-result")
    async def recorded(run_id: RunId):
        await page(run_id, 0)
        value = await query("compare_run", run_id)
        if value["artifact"] is None:
            raise missing()
        return {"provenance": "recorded", **value}

    @app.get(PREFIX + "/runs/{run_id}/export")
    async def export(run_id: RunId, format: Literal["json", "jsonl", "summary"] = "json"):
        state = await exact(run_id)
        if state["run"]["state"] not in TERMINAL_STATES or state["live_pending"]:
            raise conflict()
        value = await query("journal_export", run_id)
        if format == "summary":
            body = journal_bytes({"run": value["run"], "control": value.get("control")})
        else:
            body = journal_jsonl(value) if format == "jsonl" else journal_bytes(value)
        extension = "jsonl" if format == "jsonl" else "json"
        return Response(body, media_type="application/x-ndjson" if format == "jsonl" else "application/json",
                        headers={"Content-Disposition": f'attachment; filename="planforge-{run_id}.{extension}"'})

    @app.post(PREFIX + "/runs/{run_id}/answer", response_model=Accepted, status_code=202)
    async def answer(run_id: RunId, payload: Answer):
        check(run_id)
        return await submit("answer", payload, run_id, payload.answers)

    @app.post(PREFIX + "/runs/{run_id}/retry", response_model=Accepted, status_code=202)
    async def retry(run_id: RunId, payload: Start):
        check(run_id)
        return await submit("retry", payload, run_id, payload.request, payload.options())

    @app.post(PREFIX + "/runs/{run_id}/cancel")
    async def cancel(run_id: RunId, payload: Consent):
        check(run_id)
        await command("cancel_exact", run_id)
        return await exact(run_id)

    @app.get(PREFIX + "/projects")
    async def projects():
        return await query("projects")

    @app.post(PREFIX + "/projects")
    async def create_project(payload: CreateProject):
        check(payload.model_dump())
        return await command("create_project", payload.project_id, payload.name, payload.capture_mode)

    @app.get(PREFIX + "/projects/{project_id}")
    async def project(project_id: RunId):
        return await query("project_revision", project_id, None)

    @app.get(PREFIX + "/projects/{project_id}/revisions/{revision}")
    async def revision(project_id: RunId, revision: Annotated[int, Path(ge=0, le=2**63-1)]):
        return await query("project_revision", project_id, revision)

    @app.post(PREFIX + "/runs/{run_id}/save")
    async def save(run_id: RunId, payload: Consent):
        check(run_id)
        return await command("save_project", run_id, payload.approved)

    @app.post(PREFIX + "/journal/purge")
    async def purge(payload: Purge):
        return await command("journal_purge", True)

    @app.post(PREFIX + "/journal/{run_id}/delete")
    async def delete(run_id: RunId, payload: Delete):
        check(run_id)
        if payload.confirmation != run_id:
            raise ApiError(422, "confirmation", "Exact run ID confirmation required.")
        return await command("journal_delete", run_id, True)

    return app


def main():
    import uvicorn
    settings = load_settings()
    uvicorn.run(create_app(settings), host="127.0.0.1", port=settings.ui_port,
                workers=1, reload=False, proxy_headers=False, access_log=False)
