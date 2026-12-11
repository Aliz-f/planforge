# Local HTTP API v1

The application exposes explicit typed REST routes and read-only event streams. It does not expose a generic agent/MCP action endpoint. The versioned business prefix is /api/v1; GET /health is unversioned. The [OpenAPI JSON](openapi.json) is the authoritative generated machine contract.

## 1. Endpoints

| Method / path | Application boundary | Response and behavior |
|---|---|---|
| GET /health | process state only | service ready; no key, DB paths or raw config |
| GET /workspace | idle, journal_health, safe settings projection | bounded counts/status, credential-configured and provider-ready flags, typed safe limits, process-local CSRF capability |
| GET /runs?limit=100&before_id=…&project_id=… | journal_runs | bounded stable keyset pages, optional project filter, actual recorded outcome and elapsed_ms, operation distinction |
| GET /runs/{id} | snapshot + exact retained read | exact requested record and explicit current successor ID if any; detached status/controls/live result; save_available hint only |
| GET /runs/{id}/events?after_seq=0 | inspection | exact run/control/events/artifacts/cursor/more; max 100/page; missing 404; ahead-of-record cursor 422 |
| GET /runs/{id}/stream?after_seq=0 | repeated bounded inspection | read-only SSE page updates, sequence cursor, reconnect/poll; no automatic execution |
| GET /runs/{id}/recorded-result | compare_run / exact summary-linked artifact | terminal diagnostic copy only, unavailable if omitted |
| GET /runs/{id}/export?format=json or jsonl or summary | journal_export, journal_bytes/jsonl | explicit terminal-only attachment, safe fixed filename |
| POST /runs | start | explicit request, capacity_hours, critic_enabled, interactive, capture_mode, project_id and submission_id; returns accepted run ID |
| POST /runs/{id}/answer | answer | explicit answers and submission_id; linked child ID |
| POST /runs/{id}/retry | retry | explicit new request/options/submission_id; linked child ID; no automatic ambiguous replay |
| POST /runs/{id}/cancel | cancel | cooperative cancel request, report actual state separately |
| GET /projects?limit=100&after_id=… | projects | bounded ID-keyset project summaries |
| GET /projects/{id}/revisions/{revision} | project_revision | exact immutable revision; absent 404 |
| GET /projects/{id} | project_revision(id,None) | current accepted snapshot |
| POST /projects | create_project | explicit project_id/name/capture_mode; actual operation outcome and linked journal |
| POST /runs/{id}/save | save_project | approved literal true; server binds exact live receipt/expected revision; operation outcome, revision, journal linkage |
| POST /journal/purge | journal_purge | exact confirmation, idle, existing policy only |
| POST /journal/{id}/delete | journal_delete | exact typed ID and explicit confirmation, idle terminal-only, no project deletion |

Plan exports use already safe live/saved/recorded plan data with explicit provenance; task CSV guards formula prefixes. Diagnostic exports are separate and terminal-only.

## 2. Admission and errors

A single Workspace lives for the FastAPI lifespan with one worker. POST requires approved Host, same-origin Origin, valid fetch-site when present, JSON and the process-local X-PlanForge-CSRF capability from GET /workspace. Request bodies are bounded to 128 KiB and reject duplicate keys, invalid UTF-8/Unicode, nonfinite numbers and invalid request shapes. Cancel/save require literal approved: true; purge requires exact PURGE; delete requires exact run ID confirmation. No arbitrary settings, database paths, raw candidate data or provider keys from the browser.

Errors use a safe error code/message. Invalid request 400/422, denied 403, missing 404, stale/conflict/busy 409, unknown/unavailable 503. Start/answer/retry return 202 with admitted run ID, not a completed plan. HTTP disconnect does not cancel admitted work. The stable process-local 1024-entry submission registry binds IDs to canonical request intent; same intent can reconcile to original admission, changed intent conflicts. Historical IDs still present after restart conflict rather than replay. Retention can remove old dedupe anchors, so inspect records before an explicit new command.

## 3. Exact read semantics

Runs are ordered by created_at and run_id descending; before_id is the last record on the previous page, with the same project filter. Project pages use ascending ID and after_id. Page length is not total count; missing/filter-mismatched anchor is rejected. Exact retained reads never substitute a recovered successor. Recovered relationships are separately identified. Saved project snapshots are immutable and omit diagnostic fields.

SSE reads by exact run ID, last processed sequence and bounded page size. It emits status updates even without events, drains terminal pages, reconnects safely, and rejects future/gapped cursors. The browser validates and deduplicates pages before updating its cursor; bounded polling is a fallback. It never writes during observation. A missing or omitted artifact stays unavailable. Terminal recorded state and operation settlement are distinct.

## 4. Persistence and consent

Create and save are separately trusted host operations. A save is tied to the exact current eligible live candidate, current expected revision and explicit approval. The client cannot create a receipt. Reopening historical data or downloading exports never restores it. Conflict/unknown outcomes are read-reconciled, not automatically replayed. A terminal unused live receipt protects single-record journal deletion; retention is a separate explicit operator policy.

## 5. Serving and development

Run python -m planforge.api locally, or --serve-ui after a compiled frontend build. Native binds loopback; explicit container mode binds internally and must only be published to host loopback. Same-origin CSP and no-store response policy; no public CORS or direct DB/MCP routes. The Vite development proxy checks original local origin/host/fetch-site, only forwards known routes and the CSRF capability, and does not forward arbitrary credentials. See [security](SECURITY.md).

Regenerate the schema intentionally using uv run --locked --offline python -m scripts.export_web_openapi > docs/openapi.json, then (cd frontend && npm run generate:api). Verify both snapshots in CI. See [API implementation guide](../planforge/api/README.md) for local tests.
