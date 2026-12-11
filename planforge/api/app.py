"""FastAPI transport for the single local PlanForge Workspace."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import hashlib
import json
import secrets
from typing import Annotated, Literal

from fastapi import FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response, StreamingResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from planforge.config import Settings, load_settings
from planforge.clarification import MAX_QUESTIONS, MAX_ANSWER_CHARS, MAX_ROUNDS
from planforge.inspection import journal_bytes, journal_jsonl
from planforge.journal import MAX_EVENTS, TERMINAL_STATES
from planforge.safety import contains_configured_secret
from planforge.workspace import Workspace, WorkspaceError, WorkspaceNotFound, WorkspaceInvalidCursor
from planforge.validation import validate_plan

from .schemas import (Accepted, Answer, Consent, CreateProject, Delete, Purge, Start,
                      RunSummary, RunDetails, EventPage, WorkspaceStatus, ProjectDetails, RecordedResult,
                      ProjectSummary, Health, ProjectOperation, JournalDelete, JournalPurge)
from .security import LocalSecurity, error
from .frontend import BUILD_ROOT, FrontendBuild, FrontendBuildError

PREFIX = "/api/v1"
RunId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Cursor = Annotated[int, Query(ge=0, le=MAX_EVENTS)]
PageSize = Annotated[int, Query(ge=1, le=100)]
ListCursor = Annotated[str, Query(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
MAX_SUBMISSIONS = 1024


class ApiError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def missing():
    return ApiError(404, "not_found", "Requested record is unavailable.")


def conflict():
    return ApiError(409, "conflict", "Operation is not available in the current state.")


def create_app(settings: Settings | None = None, *, workspace_factory=Workspace, frontend_root=None):
    """Explicit test-only factory injection; production creates one real owner."""
    settings = settings if settings is not None else load_settings()
    # Validate a requested build before constructing the single workspace owner.
    frontend = FrontendBuild.load(frontend_root) if frontend_root is not None else None
    csrf = secrets.token_urlsafe(32)

    @asynccontextmanager
    async def lifespan(app):
        owner = await asyncio.to_thread(workspace_factory, settings)
        app.state.owner = owner
        app.state.submissions = {}
        app.state.submission_lock = asyncio.Lock()
        try:
            if frontend is not None:
                # Advertise the browser address, not the internal bridge bind.
                print(f"PlanForge UI: Open http://127.0.0.1:{settings.ui_port} in your browser.",
                      flush=True)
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
        except WorkspaceInvalidCursor:
            raise ApiError(422, "invalid_cursor", "Cursor unavailable; refresh from an observed position.") from None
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
        value = await query("api_page", run_id, after_seq)
        if value is None:
            raise missing()
        return value

    async def exact(run_id):
        value = await query("api_exact", run_id)
        if value is None:
            raise missing()
        return value

    def validate_start(payload):
        check(payload.model_dump())
        if (not payload.request.strip() or len(payload.request) > settings.max_input_chars
                or validate_plan([], payload.capacity_hours)["capacity_hours"] is None
                or (payload.project_id is not None and payload.interactive)
                or (settings.journal_mode == "metadata" and payload.capture_mode == "detailed")):
            raise ApiError(422, "invalid_request", "Invalid request or unsupported planning options.")
        if not settings.api_key or settings.api_mode != "chat_completions":
            raise ApiError(503, "provider_unavailable", "Configure the supported local provider before starting.")

    @app.get("/health", response_model=Health)
    async def health():
        await query("idle")
        return {"ready": True}

    @app.get(PREFIX + "/workspace", response_model=WorkspaceStatus)
    async def workspace():
        return safe({"idle": await query("idle"), "journal": await query("journal_health"),
                     "credential_configured": bool(settings.api_key),
                     "provider_ready": bool(settings.api_key and settings.api_mode == "chat_completions"),
                     "limits": {"max_input_chars": settings.max_input_chars,
                                "max_queued_runs": settings.max_queued_runs,
                                "max_model_turns": settings.max_model_turns,
                                "max_tool_calls": settings.max_tool_calls,
                                "max_revisions": settings.max_revisions,
                                "run_timeout_seconds": settings.run_timeout_seconds,
                                "max_clarification_questions": MAX_QUESTIONS,
                                "max_clarification_answer_chars": MAX_ANSWER_CHARS,
                                "max_clarification_rounds": MAX_ROUNDS,
                                "capture_mode": settings.journal_mode},
                     "csrf_token": csrf})

    @app.get(PREFIX + "/runs", response_model=list[RunSummary])
    async def runs(limit: PageSize = 100, before_id: ListCursor | None = None,
                   project_id: ListCursor | None = None):
        return await query("api_runs", limit, before_id, project_id)

    @app.post(PREFIX + "/runs", response_model=Accepted, status_code=202)
    async def start(payload: Start):
        validate_start(payload)
        return await submit("start", payload, payload.request, payload.options())

    @app.get(PREFIX + "/runs/{run_id}", response_model=RunDetails)
    async def run(run_id: RunId):
        return await exact(run_id)

    @app.get(PREFIX + "/runs/{run_id}/events", response_model=EventPage)
    async def events(run_id: RunId, after_seq: Cursor = 0):
        return await page(run_id, after_seq)

    @app.get(PREFIX + "/runs/{run_id}/stream", response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}})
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
                    control = current["status"]
                    if current["events"] or previous != control:
                        yield "id: %d\nevent: page\ndata: %s\n\n" % (
                            current["cursor"], json.dumps(current, ensure_ascii=True, allow_nan=False))
                        cursor = current["cursor"]
                        previous = control
                    # State and cursor page are read together in one owner dispatch.
                    # Never close on a terminal snapshot newer than the page.
                    if (not current["more"] and control["state"] in TERMINAL_STATES
                            and not control["live_pending"] and not control["operation_settlement_unknown"]):
                        break
                    if not current["more"]:
                        yield ": keepalive\n\n"
                        await asyncio.sleep(.5)
                    current = await page(run_id, cursor)
            except ApiError as exc:
                yield "event: unavailable\ndata: %s\n\n" % json.dumps(
                    {"error": {"code": exc.code, "message": exc.message}})
            except Exception:
                yield 'event: unavailable\ndata: {"error":{"code":"unavailable","message":"Stream unavailable."}}\n\n'
        return StreamingResponse(frames(), media_type="text/event-stream",
                                 headers={"X-Accel-Buffering": "no"})

    @app.get(PREFIX + "/runs/{run_id}/recorded-result", response_model=RecordedResult)
    async def recorded(run_id: RunId):
        state = await exact(run_id)
        if (state["run"]["state"] not in TERMINAL_STATES or state["live_pending"]
                or state["operation_settlement_unknown"]):
            raise conflict()
        value = await query("compare_run", run_id)
        artifact = value["artifact"]
        payload = artifact.get("payload") if artifact else None
        if not isinstance(payload, dict) or payload.get("omitted"):
            raise missing()
        return {"provenance": "recorded", **value}

    @app.get(PREFIX + "/runs/{run_id}/export", response_class=Response,
             responses={200: {"content": {"application/json": {"schema": {"type": "object"}},
                                          "application/x-ndjson": {"schema": {"type": "string"}}}}})
    async def export(run_id: RunId, format: Literal["json", "jsonl", "summary"] = "json"):
        state = await exact(run_id)
        if (state["run"]["state"] not in TERMINAL_STATES or state["live_pending"]
                or state["operation_settlement_unknown"]):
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
        await exact(run_id)
        return await submit("answer", payload, run_id, payload.answers)

    @app.post(PREFIX + "/runs/{run_id}/retry", response_model=Accepted, status_code=202)
    async def retry(run_id: RunId, payload: Start):
        check(run_id)
        await exact(run_id)
        validate_start(payload)
        return await submit("retry", payload, run_id, payload.request, payload.options())

    @app.post(PREFIX + "/runs/{run_id}/cancel", response_model=RunDetails)
    async def cancel(run_id: RunId, payload: Consent):
        check(run_id)
        await command("cancel_exact", run_id)
        return await exact(run_id)

    @app.get(PREFIX + "/projects", response_model=list[ProjectSummary])
    async def projects(limit: PageSize = 100, after_id: ListCursor | None = None):
        return await query("api_projects", limit, after_id)

    @app.post(PREFIX + "/projects", response_model=ProjectOperation)
    async def create_project(payload: CreateProject):
        check(payload.model_dump())
        if settings.journal_mode == "metadata" and payload.capture_mode == "detailed":
            raise ApiError(422, "invalid_request", "Operator policy restricts journal capture.")
        return await command("create_project", payload.project_id, payload.name, payload.capture_mode)

    @app.get(PREFIX + "/projects/{project_id}", response_model=ProjectDetails)
    async def project(project_id: RunId):
        return await query("project_revision", project_id, None)

    @app.get(PREFIX + "/projects/{project_id}/revisions/{revision}", response_model=ProjectDetails)
    async def revision(project_id: RunId, revision: Annotated[int, Path(ge=0, le=2**63-1)]):
        return await query("project_revision", project_id, revision)

    @app.post(PREFIX + "/runs/{run_id}/save", response_model=ProjectOperation)
    async def save(run_id: RunId, payload: Consent):
        check(run_id)
        await exact(run_id)
        return await command("save_project", run_id, payload.approved)

    @app.post(PREFIX + "/journal/purge", response_model=JournalPurge)
    async def purge(payload: Purge):
        return await command("journal_purge", True)

    @app.post(PREFIX + "/journal/{run_id}/delete", response_model=JournalDelete)
    async def delete(run_id: RunId, payload: Delete):
        check(run_id)
        if payload.confirmation != run_id:
            raise ApiError(422, "confirmation", "Exact run ID confirmation required.")
        await exact(run_id)
        return await command("journal_delete", run_id, True)

    # Security middleware is the enforcing boundary; document the actual protocol
    # explicitly for generated clients.
    generate_openapi = app.openapi

    def openapi():
        schema = generate_openapi()
        schema.setdefault("components", {}).setdefault("securitySchemes", {})["LocalCSRF"] = {
            "type": "apiKey", "in": "header", "name": "X-PlanForge-CSRF",
            "description": "Per-process same-origin token from GET /api/v1/workspace."}
        schema["components"]["schemas"]["ApiError"] = {
            "type": "object", "required": ["error"], "properties": {"error": {
                "type": "object", "required": ["code", "message"], "properties": {
                    "code": {"type": "string"}, "message": {"type": "string"}}}}}
        for path in schema["paths"].values():
            for method in ("get", "post"):
                if method in path:
                    responses = path[method]["responses"]
                    codes = (403, 404, 409, 422, 503) + ((413, 415) if method == "post" else ())
                    for code in codes:
                        responses[str(code)] = {"description": "Safe local API error",
                            "content": {"application/json": {"schema": {
                                "$ref": "#/components/schemas/ApiError"}}}}
            operation = path.get("post")
            if operation is not None:
                operation["security"] = [{"LocalCSRF": []}]
                params = operation.setdefault("parameters", [])
                if not any(p.get("name") == "Origin" for p in params):
                    params.append({"name": "Origin", "in": "header", "required": True,
                                   "schema": {"type": "string"}})
        return schema

    app.openapi = openapi
    if frontend is not None:
        frontend.install(app)
    return app


def main():
    import argparse
    import uvicorn
    parser = argparse.ArgumentParser(description="PlanForge single local service", allow_abbrev=False)
    parser.add_argument("--serve-ui", action="store_true", help="Serve the compiled React application with the API")
    parser.add_argument("--container", action="store_true",
                        help="Bind all container interfaces; requires --serve-ui and loopback-only host publication")
    args = parser.parse_args()
    if args.container and not args.serve_ui:
        parser.error("--container requires --serve-ui")
    settings = load_settings()
    try:
        app = create_app(settings, frontend_root=BUILD_ROOT if args.serve_ui else None)
    except FrontendBuildError as exc:
        parser.error(str(exc))
    # Docker bridge forwarding needs a non-loopback listener inside the
    # container. Host publication must still be loopback-only; this is not
    # authentication or a safe public listener. Keep LocalSecurity unchanged.
    uvicorn.run(app, host="0.0.0.0" if args.container else "127.0.0.1", port=settings.ui_port,
                workers=1, reload=False, proxy_headers=False, access_log=False,
                **({"timeout_graceful_shutdown": 15} if args.container else {}))
