# WEB.2D — API transport and local security integration (#110, draft #111)

## Status and scope

Exact C draft head `abd3e15eb4115db3496773feb95627177c87d9ec` passed [frontend CI 48585634206](https://github.com/Aliz-f/planforge/actions/runs/48585634206) and [Python CI 48585634320](https://github.com/Aliz-f/planforge/actions/runs/48585634320). D corrected code `a0da9dcd1e5bb1c524e89a159d5e2698a564ea42` passed [frontend checks 48588602086](https://github.com/Aliz-f/planforge/actions/runs/48588602086) (18 Node tests, generated contract equality, strict typecheck, production build/isolation, preview build, unchanged npm lock, real Vite/Uvicorn integration). Initial D code `8b909278f0855d8f9e5cb5571bc24812d0aaa752` [48588043171](https://github.com/Aliz-f/planforge/actions/runs/48588043171) failed typecheck on `Object.hasOwn` against ES2020 lib; corrected lib to ES2022, kept build target ES2020 and modern local browser requirement. No dependencies or lock changes.

Implemented without changing the existing FastAPI/OpenAPI contract, uv/npm locks, dependency versions, native agent orchestration, MCP scope, journal/project DB schemas or save authority. The production shell is still deliberately unavailable for business operations until E and later real views. No UI/preview data is used as actual evidence.

| Files | Behavior |
|---|---|
| frontend/scripts/generate-api.mjs, src/api/generated.ts | Deterministic generation of 44 schemas and 19 operation types/specs from docs/openapi.json; CI equality; fail on unsupported schema composition; no dependency added. |
| src/api/validation.ts, client.ts | Structural validation incl exact literal consent, bounded path/query, JSON responses, safe integers, opaque unknown payloads; typed named methods; memory-only CSRF, no implicit command retries, unknown-outcome error. |
| src/api/events.ts | Explicit fetch SSE parser, sequence and artifact deduplication, cursor atomically committed, exact run, status/settlement, one reconnect then bounded polling, abortable observation. |
| src/api/adapters.ts | Real run/project summaries, actual outcome and nullable elapsed, selected project stats from exact snapshot, safe workspace flags; no planning algorithms. |
| frontend/dev/localProxy.ts, vite.config.ts | Loopback dev host/port, original Host/Origin/Fetch Metadata checks, exact rewrite to existing local port, allowlisted routes, bounded JSON buffer, CSRF forwarded unchanged, no CORS/cookies/Authorization, streaming. |
| frontend/tests/api.test.mjs, proxy.test.mjs, foundation.test.mjs | Generation, strict inputs/safe numeric fields, command no replay and unknown outcome, exact path/identity, explicit save consent, cursor gaps/duplicates/artifact mismatch, SSE parsing/reconnect/fallback, actual HTTP mock upstream boundary. |
| scripts/test_web_frontend_transport.py, frontend/tests/real-http.mjs | Uvicorn actual FastAPI/Workspace/RunManager plus actual Vite, temporary project/journal stores, offline synthetic runner, no real key/provider. |
| .github/workflows/frontend.yml | Generated contract check, permanent locked build/test/isolation and separate real HTTP job; Python existing checks preserved. |

## Verified execution

[Code frontend CI 48588602086](https://github.com/Aliz-f/planforge/actions/runs/48588602086): Node 22.16.0/npm 10.9.2, npm ci, npm run verify:api, 18/18 tests (6 C + 12 D), strict typecheck, production build, production preview fixture isolation, independent design preview build, lock unchanged. Real HTTP job 149301911837: generated actual CSRF token read/kept private, exact workspace/project/revision reads, hostile origin and missing/wrong CSRF rejected, SPA refresh returns main entry, same stable submission ID returns same run, changed intent conflicts, one managed runner dispatch, SSE drain and Last-Event-ID reconnect, exact run result, journal export equals upstream response, unavailable/missing run and ineligible save rejected. Both frontend jobs passed. Python CI for code head [48588601924](https://github.com/Aliz-f/planforge/actions/runs/48588601924); verify exact final head after docs update.

## Limits and next step

No browser DOM/visual test, provider/campus network, real user database, dependency CVE scan or production static/CSP. The schema generator is a deliberately bounded subset, not a general OpenAPI/JSON Schema validator; backend is the authoritative validator. Rejecting unsafe integers in opaque payloads can make a record unavailable rather than misrepresent it. Response/SSE frame reads bounded to 128 MiB; oversize/malformed data unavailable. In-memory observation is scoped to one exact run, caller must abort on navigation and explicitly resume if polling exhausted. Preview mocks still isolated and retained for visual adaptation; UI has not been wired. No direct calls to provider/DB/MCP, no generic browser dispatcher. Temporary real-http test does not run native LLM calls; existing Python offline/native integration tests cover core. No new package; existing lock remains.

WEB.2E: stable shared client and exact project/run context, real paginated project/library/history, current project detail and explicit create, safe read-only settings, planning form using actual limits, explicit start with stable intent and unknown-outcome handling, no navigation-triggered write. Add view/component/browser-compatible tests and keep draft until accepted scope and CI. Then WEB.3 actual execution evidence views, WEB.4 Roadmap/save/compare, WEB.5 actual browser/live parity and remove legacy only after acceptance.
