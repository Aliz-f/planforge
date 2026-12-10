# Phase 04 replacement — Figma-approved custom web application

Owner approved the Figma design 2026-12-10. Issue #104; WEB.0–5 accepted; owner WEB.5E and final WEB.5F/G retirement/integration passed. ADR-061 supersedes Streamlit as the target; existing CLI, native agents, deterministic planning, RAG, MCP, RunManager and both SQLite stores remain authoritative.

## Baseline and integration

Main 8f60b0ab595ab52000fa3e92d48adb193ab40a80 integrates #101. PR CI 48533905346 passed 463 tests; main CI 48534278164 failed one AppTest after a committed save but before operation settlement. Draft UX PR #103 exact head 476abd5da3cd30ecabe70952cb8316f9bfe16ecc CI 48554564438 passed 472 tests in 77.228s; owner rejected Streamlit UX and approved new design. Do not merge rejected presentation branch. Keep commits and source ref; preserve failure history. Port test-readiness correction independently (not cherry-pick). Phase 04.1 historical live acceptance stands; #55/#56 consolidated browser acceptance transfers to replacement.

Standard merge PRs, no force push/direct main update. Owner Alireza; one implementation branch per stage from passing integrated main. Legacy UI temporary fallback, not second final product; cannot run simultaneously with another manager on same journal. Remove only after parity; never delete existing data. WEB.0 moves shared adapter/projections to planforge/workspace.py and planforge/inspection.py, legacy imports re-export same objects. No new dependencies/lock/schema/settings.

## Approved design

[Figma](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y) — 17 editable desktop screens, illustrative content, 215 verified navigation links, three starting points, no real backend invocation. [Handoff](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y?node-id=13-53). Shared explicit project/run identity; navigation never starts/cancels/saves. Primary mode switch separates **Execution Studio** (how generated, blue #3156D3) and **Project Roadmap** (what to build, teal #087E76). Inter, navy sidebar #142238, light surface #F4F6FA, accessible status text, not color alone. Design samples never become production data.

| Screen | Figma node | Stage |
|---|---|---|
| Workspace overview / projects & history | 8:1005 | WEB.2 |
| New request | 8:783 | WEB.2 |
| Live execution | 11:50 | WEB.3 |
| Execution overview / timeline / agent graph | 3:12 | WEB.3 |
| Event stream / selected event | 5:26 | WEB.3 |
| Messages | 5:377 | WEB.3 |
| Native tools and knowledge | 5:625 | WEB.3 |
| Candidate changes / review lineage | 5:871 | WEB.3 |
| Metrics | 6:26 | WEB.3 |
| Evidence export | 6:340 | WEB.3 |
| Roadmap / Gantt | 3:211 | WEB.4 |
| Task planner / dependency waves | 6:576 | WEB.4 |
| Requirement coverage matrix | 6:848 | WEB.4 |
| Architecture | 8:50 | WEB.4 |
| Risks / independent review | 8:305 | WEB.4 |
| Save / export | 8:555 | WEB.4 |
| Immutable revision comparison | 11:382 | WEB.4 |

Execution Studio: observed graph (span IDs/parents; chronology separate), live timeline/statuses, sequence/cursor, actual captured message text/role/known recipient, native tool requested/admitted/dispatched/returned/accepted distinctions, MCP operation outcomes and host-bound args, retrieval source IDs/score/excerpts, errors, validation and feedback, exact candidate/review refs and before/after fields, usage coverage and charged budgets. Missing/omitted/redacted payloads explicit; never infer dialogue, recipient or hidden reasoning. Compare only two actual artifacts; distinguish candidate changes within a run from immutable saved revisions across runs.

Project Roadmap: complete accepted live result, labelled read-only recorded copy or saved revision. Gantt from deterministic analysis, critical path, dependency DAG/waves, task detail with acceptance criteria/mappings, priority/effort/capacity, requirements matrix, architecture components and alternatives, decisions/assumptions, source evidence, deferrals/scope optimization, risk matrix and exact Critic verdict. No implementation status or real dates inferred. Saved record lacks live review/risk fields; link retained run if available. Incomplete/failed results show reason/evidence, no accepted roadmap. Explicit consent/revision check for live accepted receipt only; no automatic save/replay. Terminal journal JSON/JSONL/summary separate from Markdown/JSON/task CSV (formula-safe).

## Architecture and dependency decision

React + TypeScript + Vite; Tailwind CSS and selected shadcn/ui source components; React Flow graphs; Recharts charts; semantic HTML for tables/accessible fallback; deterministic Gantt/coverage board using actual fields. FastAPI + Uvicorn local HTTP layer. Reuse Workspace owner loop initially via lifespan, bounded detached queries and explicit commands; no manager per request/tab or duplicate orchestration. Single loopback HTTP service serving built static frontend in final deployment; development Vite loopback proxy to API, exact trusted origins, no broad CORS. SSE read-only cursor updates and bounded polling fallback; no provider stream directly to browser. Local trusted single-user boundary, not hosted SaaS. No runtime Node dependency for final serving built assets. Implemented contract WEB_API.md and generated openapi.json.

Python dependencies use uv only; direct pins/generated uv.lock in WEB.1. Frontend npm and generated package-lock.json in WEB.2, npm ci, supported Node LTS/npm version recorded at implementation. No invented versions or hand-edited locks. No dependency added merely to plan. No external fonts/assets/CDN at runtime; bundle licensed assets or local fallback. No API credentials/config secrets sent to frontend. Phase 05 proposed multi-stage Node build + uv Python runtime, both DBs mounted.

## Development stages and gates

Estimates are engineering effort, not deadlines or measured effort. Prior planning used Dec 18 18:00; confirm official Moodle deadline. Prioritize course-required working integration over optional polish.

| Stage | Scope and dependencies | Estimated effort | Acceptance |
|---|---|---:|---|
| WEB.0 | Preparation: ADR, neutral bridge, design mapping and contract proposal | 2–3 h | Existing CLI/UI tests and neutral import guard pass; no API/frontend claimed |
| WEB.1 | API foundation after WEB.0: FastAPI lifespan, strict schemas, local security, commands, bounded cursor reads and SSE | 5–7 h | Offline actual manager/native loopback, duplicate submit, exact IDs, missing/terminal states, cancellation/clarification/retry, consent, no leaked secrets, cursor reconnect; OpenAPI snapshot |
| WEB.2 | React shell after WEB.1 and verified audit #108/#109: toolchain/locks, routes, shared context, workspace/library, create/request form, typed API client | 5–7 h | Build/typecheck/component tests, real API integration, start once, explicit controls, refresh/reconnect, no model call by navigation; clear loading/empty/error states |
| WEB.3 | Execution Studio after WEB.2: all eight screens, exact replay/live updates, graphs, messages, tools, RAG/MCP evidence, candidate diff and metrics | 7–10 h | Synthetic/real retained records; exact sequence/parent/reference associations, redaction/omission, no fabricated events, partial usage, terminal export equality, UI responsive/keyboard |
| WEB.4 | Roadmap after WEB.2/3: all seven screens (six roadmap/result views plus immutable compare), save/continue, history/maintenance | 7–10 h | Actual plan/schema mappings, dependency/Gantt accuracy, optional/deferred/empty states, exact save receipt/conflicts, restart/revision and export tests |
| WEB.5 | Cutover after WEB.3/4: end-to-end offline + owner live acceptance, remove legacy UI/Streamlit dependency/shims, CI/README | 4–6 h | Actual browser evidence, CLI parity, no regressions, generated locks, clean build, preserve DBs, standard merged PR/main CI; close #55/#56/#104 only after gate |

Total estimate 30–43 hours including preparation. Sequential integration; pure component work can be coordinated in parallel once API contracts stable. #12 Phase 05 Docker after WEB.5, #13 Phase 06 evaluation, #14/#15 report/release. Report design/prototype and implemented verification separately.

## Cutover and verification

Keep existing Python full suite/native loopback tests throughout. Add API tests with temporary stores/one owner, security regressions, frontend unit/component/browser E2E (Playwright or equivalent), production build check. Verify old synthetic run fd235f3601c14dfb89b38cac3fe0ee7d if retained (80 events, six artifacts, 33,909 tokens, 9 model turns, 5/5 native tools, 38/40h; real data differs from Figma sample). No new call needed for replay. Owner runs consolidated live synthetic create/plan/review/save/restart/additive continuation workflow on campus VPN with existing credentials; preserve exact revision 1, check revision 2 and linked save journal. Test invalid/failed/missing/metadata-only records, keyboard, resize, reload/back, safe exports. No live induced faults required. Remove streamlit with uv remove only after replacement equivalent tests; retain neutral projection and core tests, archive historical docs/evidence, update CI import checks/compile targets/README. Never delete user data.

Next: WEB.2 after verified audit #108/#109 integration; verify repository head, read AGENTS, this plan, WEB_API and generated docs/openapi.json.

## WEB.0 accepted / WEB.1 active
PR #105 standard merge `f95d7021657de5fd973c1239c15b82a6d968a61b`, exact second parent `f7af5a0f4bd4b6a8c2562ca182ee491b05f01b00`, source retained and identical tree; CI 48560857608 and 48562510492 each passed 465 tests. WEB.1 accepted through #106; no frontend yet. See WEB_API.md and generated OpenAPI.

WEB.1 accepted via [PR #106](https://github.com/Aliz-f/planforge/pull/106) standard merge `003925e08af62d8cd36e80f1a5bde3f8ae343612`; source `83caa1bcbd00d4b6834a2c3f837c4a1af3abd1ca` retained as exact second parent, identical tree `49afad97d2a84f6a2c92ca6228bed5a3d978011a`. [Final PR CI](https://github.com/Aliz-f/planforge/actions/runs/48566495283) passed 472 tests in 88.922s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48567038515) passed 472 in 81.926s; compilation, SDK imports, locked dependency and generated OpenAPI equality passed. Seven new HTTP tests vs 465-test baseline. Actual Uvicorn local HTTP lost-response reconciliation, native framework/MCP save and restart, clarification/retry/cancel, multi-page exact cursor/export, metadata omission, strict local security. No campus provider, private database or actual browser run. Next WEB.2 React foundation; #104/#55/#56 remain open through WEB.5.

## Pre-WEB.2 design audit handover

All 17 mapped Figma frame IDs verified (2 WEB.2, 8 WEB.3, 7 WEB.4). Two existing text nodes corrected, with unchanged layout: 8:1177 (workspace) now says continue the latest revision; 8:963 (new request) says continue the latest saved revision. Both corrected screens visually inspected. Existing 215 prototype links are historical verification, not rerun here. Settings/help is read-only safe workspace status and limits, not operator mutation. Use actual paged project/history data, actual elapsed/outcome, distinct selected/standalone flows, and exact latest native base revision, never sample Critic defaults or historical continuation. See ADR-063, [audit](PRE_WEB2_AUDIT.md), WEB_API.md. Browser acceptance remains open.

## WEB.2 implementation sequence (#110)

2026-12-10: [PR #109](https://github.com/Aliz-f/planforge/pull/109) standard merge `553c72be158fb0f13ae94d0198c098a454a9d634`; retained exact source `4bb696e507f9284f78f5165a9ff1b79f0e8aa6fd` is the second parent, identical tree `881156be9c18743dc2d5ddb5d78a6120a2ef26f2`. [Exact PR CI](https://github.com/Aliz-f/planforge/actions/runs/48572834088) and [merged-main CI](https://github.com/Aliz-f/planforge/actions/runs/48573304498) succeeded, including full locked unittest, compile, schema equality and unchanged lock. #108 closed completed; no browser/live/SAST acceptance claim.

Owner supplied Figma Make export for all 17 approved designs. A generation and B static source audit are complete; C staged source import, cleanup, explicit preview isolation, generated npm lock and tests; D generated OpenAPI REST client/local CSRF and exact-origin proxy; E actual Workspace routes/project creation/history/start-once. WEB.3 and WEB.4 adapt the retained preview visual components to actual data, not sample data. WEB.5 parity and owner browser acceptance remain unchanged. See [import audit](WEB2_FRONTEND_IMPORT.md). No backend architecture change; C remains draft until a real lock and CI pass.

## WEB.2C/D staged verification

Exact C draft head `abd3e15eb4115db3496773feb95627177c87d9ec` passed [frontend CI 48585634206](https://github.com/Aliz-f/planforge/actions/runs/48585634206) and [Python CI 48585634320](https://github.com/Aliz-f/planforge/actions/runs/48585634320). D corrected code `a0da9dcd1e5bb1c524e89a159d5e2698a564ea42` passed [frontend checks 48588602086](https://github.com/Aliz-f/planforge/actions/runs/48588602086) (18 Node tests, generated contract equality, strict typecheck, production build/isolation, preview build, unchanged npm lock, real Vite/Uvicorn integration). Initial D code `8b909278f0855d8f9e5cb5571bc24812d0aaa752` [48588043171](https://github.com/Aliz-f/planforge/actions/runs/48588043171) failed typecheck on `Object.hasOwn` against ES2020 lib; corrected lib to ES2022, kept build target ES2020 and modern local browser requirement. No dependencies or lock changes.

See [transport handover](WEB2_TRANSPORT.md). The actual local HTTP integration exercised temporary stores, real Vite and Uvicorn and native managed dispatch with a synthetic offline runner. Next E wires the real Workspace pages to the named client, read-only status/help, keyset paging and explicit start/create. C/D stay in the WEB.2 draft; no merge or accepted browser/AI functionality claim until the remaining stage gates. WEB.3/4 adapt actual run/plan projections; WEB.5 static serving, real browser/live checks and Streamlit removal.

## WEB.2E staged verification

Code `691327ad7b07487e0adadaaa196daab6d769485e` [frontend checks 48591144015](https://github.com/Aliz-f/planforge/actions/runs/48591144015) passed 26 tests, strict typecheck, generated contract equality, production/preview builds, fixture isolation, unchanged npm lock and actual Chromium 158.0.8127.88 on Vite/Uvicorn temporary SQLite stores. [Python CI 48591144246](https://github.com/Aliz-f/planforge/actions/runs/48591144246) also succeeded. Browser verified keyset pagination, actual project creation, exact revision 0, selected and standalone admission, duplicate-click protection, refresh/history/settings, mismatch/missing identity, 390px viewport and no persistent browser storage. One actual create, two browser planning submissions, exactly one additional transport test dispatch, no implicit reruns or saves. The initial integrated code `087216fd1162d9d2d2eff97a5abdfe73daa38906` [48590649224](https://github.com/Aliz-f/planforge/actions/runs/48590649224) failed typecheck on an unused import; corrected. Final follow-up preserves unknown operation journal linkage and verifies it in existing unit test; exact final head CI required.

See [workspace handover](WEB2_WORKSPACE.md). The first two approved Figma screens are adapted to actual local API data; exact run/snapshot landing routes are read-only and detailed WEB.3/4 views remain. Offline browser acceptance is limited to this stage. WEB.5 owner live campus/browser and visual parity, static hosting/CSP and Streamlit removal remain gates.

## WEB.2 accepted; WEB.3 staged

WEB.2 accepted: standard merge [#111](https://github.com/Aliz-f/planforge/pull/111) `1374b859242c6b0268ec6655e345517f92571ee8`; exact source `8ea003cb8086e44d2fc0afbec38597c7535c7594` retained as second parent and remote ref; identical tree `8125f0733a9a0ecd138e1d0442bf9fcb7dc9f24e`. Exact PR CI [frontend 48592270613](https://github.com/Aliz-f/planforge/actions/runs/48592270613), [Python 48592270588](https://github.com/Aliz-f/planforge/actions/runs/48592270588), merged-main [frontend 48593329366](https://github.com/Aliz-f/planforge/actions/runs/48593329366), [Python 48593329283](https://github.com/Aliz-f/planforge/actions/runs/48593329283) all passed (26 frontend, 478 Python, actual offline Chromium). #110 closed completed.

WEB.3 #112 / draft PR #113 on `feat/web3-execution-studio`: actual eight-screen evidence projection and explicit exact live controls implemented; final verification pending. Initial unused-import diagnostics in earlier builds and message union inference failure at f0b51aeb fixed; [48595424026 real-http job](https://github.com/Aliz-f/planforge/actions/runs/48595424026) passed actual Chromium with eight views, byte-equal downloaded journal, linked retry, linked clarification and cooperative cancellation using temporary stores and an explicitly synthetic runner. Latest test run 48595898322 passed 38 Node tests before message-projection typecheck failed, corrected with explicit observation type. No provider/native LLM invocation claim from browser tests. See [WEB3_EXECUTION.md](WEB3_EXECUTION.md); final exact CI and standard merge required. WEB.4 Roadmap and WEB.5 owner live/cutover pending.

## WEB.3 accepted; WEB.4 staged

WEB.3 accepted: standard merge [#113](https://github.com/Aliz-f/planforge/pull/113) `300ed1d47d1ede8921917a391f2b58f50c94dfd9`; exact source `211b1b26aaf4de7f90587276af17258b16c427ef` retained as second parent and remote ref; identical tree `457262f0bc7b74fc914e7d161bb73c3164db3141`. Exact PR CI [frontend 48596382164](https://github.com/Aliz-f/planforge/actions/runs/48596382164), [Python 48596382156](https://github.com/Aliz-f/planforge/actions/runs/48596382156), merged-main [frontend 48597259038](https://github.com/Aliz-f/planforge/actions/runs/48597259038), [Python 48597258874](https://github.com/Aliz-f/planforge/actions/runs/48597258874) all passed (38 frontend, 478 Python, actual Chromium). #112 closed completed.

WEB.4 #114 / draft PR #115 on `feat/web4-project-roadmap`: all seven roadmap views implemented, using exact live/recorded/saved provenance, relative-hour Gantt and dependency modes, coverage, architecture, risk/review, safe exports, native receipt save and immutable revision comparison. [48598954154 real-http job](https://github.com/Aliz-f/planforge/actions/runs/48598954154) passed actual Chromium using the native agents against the existing offline loopback gateway and actual MCP stdio persistence: all seven views, explicit save revision 1, restart, historical diagnostic no-save, additive continuation save revision 2, prior revision identical, exact JSON export and CSV/Markdown downloads. Initial typecheck failed on one unused import; corrected. [48599090669 frontend job](https://github.com/Aliz-f/planforge/actions/runs/48599090669) passed 47 Node tests, strict types and both builds. Subsequent task-table/graph, interactive Gantt selection and operation evidence code requires exact final CI. No real provider/private DB, full visual/keyboard/security acceptance. See [WEB4_ROADMAP.md](WEB4_ROADMAP.md); final exact CI and standard merge required. WEB.5 production cutover and owner live acceptance remain.

## WEB.4 final acceptance and WEB.5 start

WEB.4 accepted on 2026-12-10: [PR #115](https://github.com/Aliz-f/planforge/pull/115) standard merge `e9a1873c94240c01faba212d134a0c0b8987441b`, exact second parent and retained remote source `688ee33d4a35487bb6464ab14137e13533346fa1`, identical tree `2816fd8e2227883e232599416577c2728675fb52`. Exact PR [frontend](https://github.com/Aliz-f/planforge/actions/runs/48599817911) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48599816742), merged-main [frontend](https://github.com/Aliz-f/planforge/actions/runs/48603040757) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48603040525) all passed. Main logs: 47/47 frontend, 478/478 Python in 84.535s, real Chromium Workspace/Execution Studio/native Roadmap, actual MCP save revision 1/restart/additive revision 2/unchanged revision 1. Native agents used a synthetic loopback model gateway, not Lehmus; no real provider or private DB acceptance. #114 closed completed. #104/#55/#56 stay open through WEB.5.

WEB.5 [#116](https://github.com/Aliz-f/planforge/issues/116) starts from accepted main on `feat/web5-frontend-acceptance`; no cutover or legacy deletion yet. See [WEB5_ACCEPTANCE.md](WEB5_ACCEPTANCE.md).


### Pre-Docker integration reconciliation (2026-12-10)

Exact corrected code `729dbc5277702b885c199ccdebe71e295f1a4f7a` passed all three workflows: [frontend](https://github.com/Aliz-f/planforge/actions/runs/48634033981) 66/66 tests and real Vite/compiled Chromium; [Python](https://github.com/Aliz-f/planforge/actions/runs/48634034012) 484/484 in 69.580s; [advisories](https://github.com/Aliz-f/planforge/actions/runs/48634034053) both jobs succeeded. Actual browser logs confirm native loopback MCP save, restart, additive revision 2, immutable revision 1, exact recorded plan comparison and no recorded CSP violations in normal compiled use. Synthetic loopback model gateway, not actual Lehmus.

See [PRE_DOCKER_AUDIT.md](PRE_DOCKER_AUDIT.md) for phase inventory, confirmed fixes, updated design and prerequisites. Owner live acceptance, legacy retirement and exact PR/main integration are still required; Phase 05 not started.

### WEB.5E/F cutover candidate — 2026-12-11

Owner actual browser planning/saves and recorded-pair readback/CLI/export/comparison passed at 86904d7; explicit qualification: no second pre-save helper observation. WEB.5F removes Streamlit launcher, dependency, config, shims and AppTest only; retains shared backend test coverage and React Chromium regressions. See [WEB5_ACCEPTANCE.md](WEB5_ACCEPTANCE.md). Exact final PR and merged-main CI remain mandatory before Phase 05.


### Final WEB.5 integration — 2026-12-11

WEB.5 accepted on 2026-12-11: [PR #117](https://github.com/Aliz-f/planforge/pull/117) standard merge `4d325bf6300fec4f9344d594090b12a9dd5fb3b5`, exact retained second parent `9c66e273f6e5861c317a61b220163d472fd68aa1`, identical tree `1733f132a0db13cd3027f99763f5521832c40186`. Exact PR [Python 48675733371](https://github.com/Aliz-f/planforge/actions/runs/48675733371), [frontend 48675733047](https://github.com/Aliz-f/planforge/actions/runs/48675733047), [advisories 48675733015](https://github.com/Aliz-f/planforge/actions/runs/48675733015) and merged-main [Python 48676148184](https://github.com/Aliz-f/planforge/actions/runs/48676148184), [frontend 48676148241](https://github.com/Aliz-f/planforge/actions/runs/48676148241), [advisories 48676148247](https://github.com/Aliz-f/planforge/actions/runs/48676148247) all passed: 489 Python (main 80.425s), 67 JS tests, actual Vite/compiled Chromium, native loopback MCP and restart, lock/OpenAPI/import checks. Owner real Lehmus browser R1/R2 and recorded-pair verification, exact consent and save, immutable R1, additive R2, CLI parity, historical authority absent, browser inspection and 15 exports separately verified. Second pre-save helper observation was missed and remains explicitly false. Streamlit retired; 10 packages removed by uv, no retained version changes; 7 obsolete AppTests removed and shared tests retained. #116/#104/#55/#56 closed completed. Source branch `feat/web5-frontend-acceptance` retained unchanged. No private data committed. Phase 05 #12 is next; no Docker implementation yet.
