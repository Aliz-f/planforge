# Local HTTP API

FastAPI serves the browser and exposes the same managed planning service used by the CLI. The HTTP layer is an adapter, not another agent runtime. It does not give the browser direct access to the provider, database or MCP.

## 1. Modules

| File | Purpose |
|---|---|
| app.py | FastAPI routes, lifespan, one Workspace owner, local launcher |
| schemas.py | Strict request and response types and safe projections |
| security.py | Host, Origin, fetch-site, CSRF, JSON body limits and response headers |
| frontend.py | Serve fixed compiled UI assets and known routes |
| healthcheck.py | Readiness probe for the container |
| __main__.py | python -m planforge.api entry point |

## 2. Running

~~~bash
uv sync --locked
uv run --locked python -m planforge.api
~~~

Default listener is 127.0.0.1:8501. For the compiled browser app, build frontend/ first and add --serve-ui. Container mode is intended only for the existing localhost-published Compose deployment.

GET /health is an unversioned readiness check. Business routes and the schema are under /api/v1. See [full API reference](../../docs/WEB_API.md) and [OpenAPI schema](../../docs/openapi.json).

## 3. Reads and commands

Reads return exact project, revision or run IDs. Run history uses bounded keyset pagination. The stream is read-only SSE with actual ordered journal events and cursor updates. Reconnect from the last observed cursor, reject gaps and never fabricate a successor result. Reads do not start a run.

Mutations require explicit local JSON requests, exact Origin and a process-local anti-CSRF capability from the workspace read. Start, answer and retry use stable submission IDs bound to the exact intent. HTTP 202 means admitted, not completed. Unknown create/save outcomes require read reconciliation, not an automatic duplicate write. Only the server can authorize an exact live accepted plan save.

## 4. Design and safety

Same-origin compiled serving avoids a public CORS setup and separate production server. The backend returns safe typed status and rejects unexpected inputs before dispatch. No credentials, raw provider exceptions or arbitrary paths are sent to the browser. Host and origin checks are not production authentication; the service is local-only. See [security](../../docs/SECURITY.md).

When changing an API contract, regenerate the OpenAPI snapshot and frontend generated types deliberately; run both contract checks:

~~~bash
uv run --locked --offline python -m scripts.export_web_openapi --check
(cd frontend && npm run verify:api)
~~~

The real HTTP and compiled-browser tests use isolated stores and offline test providers. They exercise strict admission, cursor reads, lost-response reconciliation, native save and restart without calling Lehmus.
