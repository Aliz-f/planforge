# Proposed local HTTP API v1 — WEB.1 contract draft

Approved architecture ADR-061; not implemented. Verify schemas against planforge/workspace.py, inspection.py, run_manager.py, journal_store.py and memory.py before coding. Explicit typed routes, not generic action endpoint. JSON shapes proposed; preserve existing fields and sanitized errors. Version API under /api/v1; generated OpenAPI and TypeScript types after implementation. No provider settings mutation/generic MCP route.

| Method / path | Existing boundary | Proposed response/behavior |
|---|---|---|
| GET /health | process state only | service ready; no key, DB paths or raw config |
| GET /workspace | idle, journal_health, safe settings projection | bounded counts/status, credential-configured bool, limits |
| GET /runs | journal_runs | bounded recent exact records, operation distinction; filtering/pagination after contract tests |
| GET /runs/{id} | snapshot + exact retained read | exact requested record and explicit current successor ID if any; detached status/controls/live result; save_available hint only |
| GET /runs/{id}/events?after_seq=0 | inspection | exact run/control/events/artifacts/cursor/more; max 100/page; missing 404 |
| GET /runs/{id}/stream?after_seq=0 | repeated bounded inspection | read-only SSE page updates, sequence cursor, reconnect/poll; no automatic execution |
| GET /runs/{id}/recorded-result | compare_run / exact summary-linked artifact | terminal diagnostic copy only, unavailable if omitted |
| GET /runs/{id}/export?format=json or jsonl or summary | journal_export, journal_bytes/jsonl | explicit terminal-only attachment, safe fixed filename |
| POST /runs | start | explicit request, capacity_hours, critic_enabled, interactive, capture_mode, project_id and submission_id; returns accepted run ID |
| POST /runs/{id}/answer | answer | explicit answers and submission_id; linked child ID |
| POST /runs/{id}/retry | retry | explicit new request/options/submission_id; linked child ID; no automatic ambiguous replay |
| POST /runs/{id}/cancel | cancel | cooperative cancel request, report actual state separately |
| GET /projects | projects | bounded project summaries |
| GET /projects/{id}/revisions/{revision} | project_revision | exact immutable revision; absent 404 |
| GET /projects/{id} | project_revision(id,None) | current accepted snapshot |
| POST /projects | create_project | explicit project_id/name/capture_mode; actual operation outcome and linked journal |
| POST /runs/{id}/save | save_project | approved literal true; server binds exact live receipt/expected revision; operation outcome, revision, journal linkage |
| POST /journal/purge | journal_purge | exact confirmation, idle, existing policy only |
| POST /journal/{id}/delete | journal_delete | exact typed ID and explicit confirmation, idle terminal-only, no project deletion |

Plan/task exports from already safe live/saved/retained result; optionally pure client formatting with provenance and CSV formula prefix protection, never reconstruct acceptance. Compare two distinct exact records. Saved revisions lack diagnostic fields. Endpoint-specific bounded request/response sizes, strict IDs/enum/bool/number validation (reject bool as number, NaN, extras), preserve existing limits/metadata policy. Never return raw exceptions, key, headers, raw provider transport, hidden reasoning, unsanitized settings or arbitrary paths. Error shape proposed {error:{code,message}} with safe messages; invalid 400/422, missing 404, stale/conflict/busy 409, unavailable 503; distinguish command acceptance vs actual persistence outcome (committed/rejected/unknown/cancelled/error). Never claim a timeout means a write did not happen.

## Owner lifetime / security

Single Workspace per FastAPI lifespan, one Uvicorn worker, no auto-reload with real DBs, loopback existing PLANFORGE_UI_PORT. Existing RunManager lease/queue/receipt/reconciliation and thread boundary retained. HTTP cancellation/disconnect must not implicitly cancel or replay admitted commands. Await explicit command future without cancellation propagating to it; on timeout/disconnect reconcile exact run or operation via reads, not automatic retry. Start/answer/retry reuse existing stable submission ID for same intent; no automatic retries of create/save. If API command correlation required, implement bounded process-local IDs with exact payload match, no persisted replay; test lost responses. Client cannot supply candidate data, grant, secret, DB path, arbitrary settings or expected revision to override manager authority. No public bind, wildcard CORS, or raw debug endpoints. Validate Host and Origin; require same-origin JSON mutations and explicit per-process anti-CSRF capability established by trusted local page; reject cross-site forms/fetch. Avoid logging private payloads/query values; Cache-Control no-store for sensitive responses. No production auth/security claim. Vite dev proxy must preserve approved origins/host semantics; test browser refresh. Built assets same origin, safe path resolution and CSP; no broad arbitrary static filesystem access.

SSE: bounded journal inspection by exact run ID, only new seq and matching artifact rows, do not advance cursor on failure, emit status/control updates even when no events, respect more pagination, keepalive, clean disconnect, terminal stream closes after drain, explicit missing/pruned result. Browser deduplicates by (run_id,seq) and artifact ID; reconnect using last observed cursor, fallback bounded polling. Never infer events/regenerate lost content. Terminal DB state may be committed while operation future still settling; report both, do not enable next action prematurely. No separate database transaction/schema migration needed for proposal. If new API contract cannot fit existing boundary, record ADR and add tests first.

## Implementation verification

Actual managed test gateway and temporary SQLite; test two tabs/stable submission identity, exact run vs successor, cursor gap/redaction/missing, safe error/validation, Origin/Host/CSRF, no credential in responses, metadata policy, read-only replay no dispatch, explicit save consent, stale/rejected/unknown, cancellation and restart. Real core manager, not simulated orchestration. No campus access needed for offline API acceptance. Routes, exact status codes and OpenAPI version to be confirmed in WEB.1; design proposal, not operational documentation.
