# Local HTTP API — browser access to the backend

FastAPI connects the browser to the same planning service used by the CLI. This layer receives requests, checks them, forwards commands to the Workspace and returns safe responses. It never gives the browser direct access to the provider, database or MCP.

[Home](../../README.md) · [Backend](../README.md) · [Complete API routes](../../docs/WEB_API.md)

**Contents**

- [1. Technology and architecture](#section-1)
- [2. Source file map](#section-2)
- [3. API reads and commands](#section-3)
- [4. Request lifecycle and response codes](#section-4)
- [5. Security and API contract checks](#section-5)
- [6. Start the API](#section-6)
  - [6.1. Check local readiness](#section-6-1)
- [7. Public source, local service](#section-7)

---

<a name="section-1"></a>

## 1. Technology and architecture

| Technology | Purpose | Design reason |
|---|---|---|
| FastAPI | Typed HTTP endpoints and OpenAPI | Keep browser and Python request/response shapes aligned |
| Uvicorn | One local ASGI worker | One shared Workspace owner, not distributed workers |
| JSON | Command and read payloads | Explicit, validated contract |
| SSE | Server-Sent Events | Read live events using a cursor without starting another run |
| Compiled React assets | Served on the same origin | No separate production frontend service or public CORS setup |

~~~mermaid
flowchart LR
    B["Browser"] --> S["Local security checks"]
    S --> A["FastAPI routes"]
    A --> W["Workspace / RunManager"]
    W --> A
    A --> B
~~~

---

<a name="section-2"></a>
<a name="1-modules"></a>
<a name="modules"></a>

## 2. Source file map

| File | Purpose |
|---|---|
| app.py | FastAPI routes, lifespan, one Workspace owner, local launcher |
| schemas.py | Strict request and response types and safe projections |
| security.py | Host, Origin, fetch-site, CSRF, JSON body limits and response headers |
| frontend.py | Serve fixed compiled UI assets and known routes |
| healthcheck.py | Readiness probe for the container |
| __main__.py | python -m planforge.api entry point |

---

<a name="section-3"></a>
<a name="3-reads-and-commands"></a>
<a name="reads-and-commands"></a>

## 3. API reads and commands

Read operations use exact project, revision or run IDs. History is returned in bounded pages, using the last record ID to request the next page (keyset pagination). Server-Sent Events (SSE) deliver ordered journal events. The client remembers the last sequence number, reconnects from it and rejects gaps. Reading never starts a new run.

Write commands require a local JSON request, an allowed Origin and an anti-CSRF token returned by the workspace endpoint. Start, answer and retry bind a submission ID to one exact request. HTTP 202 means the request was accepted for processing, not that planning finished. If create or save has an unknown outcome, read the current records before submitting another write. Only the server can authorize a live accepted plan save.

---

<a name="section-4"></a>
<a name="5-request-lifecycle-and-read-reconciliation"></a>
<a name="request-lifecycle-and-read-reconciliation"></a>

## 4. Request lifecycle and response codes

~~~mermaid
sequenceDiagram
    participant B as Browser
    participant A as HTTP adapter
    participant W as Workspace
    B->>A: GET /api/v1/workspace
    A-->>B: Safe settings and CSRF capability
    B->>A: POST /api/v1/runs (stable submission_id)
    A->>W: Validate and admit exact intent
    A-->>B: 202 + run identity
    B->>A: GET exact run stream with cursor
    A-->>B: Ordered events / current status
    B->>A: GET exact run
    A-->>B: Terminal state or current controls
~~~

| HTTP behavior | Meaning for the client |
|---|---|
| 202 | Admitted, not finished |
| 400 / 422 | Invalid shape or cursor; correct request |
| 403 | Local security admission denied |
| 404 | Exact requested record unavailable; do not substitute another |
| 409 | Conflict/busy/stale intent; reconcile actual state |
| 503 | Unavailable or uncertain operation; inspect before retry |

Start/answer/retry have explicit submission identity and bounded in-memory intent registry. A network failure is not proof that admission failed. Saving requires exact live receipt and explicit consent; it is not a generic POST of arbitrary plan JSON. Reads have no execution authority. The [full API table](../../docs/WEB_API.md) lists all routes and [OpenAPI](../../docs/openapi.json) is machine-readable.

---

<a name="section-5"></a>
<a name="4-design-and-safety"></a>
<a name="design-and-safety"></a>

## 5. Security and API contract checks

FastAPI serves the compiled UI and API from the same origin, so production needs no separate frontend server or public CORS setup. The server checks input before sending a command to the Workspace. It returns safe typed status, never credentials, raw provider exceptions or arbitrary paths. Host and Origin checks protect the local browser boundary; they do not provide public-service authentication. See [security](../../docs/SECURITY.md).

When changing an API contract, regenerate the OpenAPI snapshot and frontend generated types deliberately; run both contract checks:

~~~bash
uv run --locked --offline python -m scripts.export_web_openapi --check
(cd frontend && npm run verify:api)
~~~

The real HTTP and compiled-browser tests use isolated stores and offline test providers. They exercise strict admission, cursor reads, lost-response reconciliation, native save and restart without calling Lehmus.

---

<a name="section-6"></a>
<a name="2-running"></a>
<a name="running"></a>

## 6. Start the API

~~~bash
uv sync --locked
uv run --locked python -m planforge.api
~~~

Default listener is 127.0.0.1:8501. For the compiled browser app, build frontend/ first and add --serve-ui. Container mode is intended only for the existing localhost-published Compose deployment.

GET /health is an unversioned readiness check. Business routes and the schema are under /api/v1. See [full API reference](../../docs/WEB_API.md) and [OpenAPI schema](../../docs/openapi.json).

<a name="section-6-1"></a>
<a name="offline-service-check"></a>

### 6.1. Check local readiness

~~~bash
curl --fail http://127.0.0.1:8501/health
~~~

Run only against your own local service. A healthy response indicates service readiness, not Lehmus connectivity or model semantic quality. The safe workspace projection is used by UI Settings; avoid exposing CSRF capabilities or private journal data when reporting issues.

---

<a name="section-7"></a>
<a name="6-when-the-source-becomes-public"></a>
<a name="when-the-source-becomes-public"></a>

## 7. Public source, local service

Public GitHub visibility is not public API access. Keep the loopback publication, one worker, same-origin policy and scoped routes. A public reverse proxy would invalidate the trusted-local assumptions; it needs separate authentication/authorization design, not just a changed bind address. See [public release](../../docs/PUBLIC_RELEASE.md).
