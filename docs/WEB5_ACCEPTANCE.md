# WEB.5 — Final frontend acceptance and production cutover (#116)

WEB.4 accepted on 2026-12-10: [PR #115](https://github.com/Aliz-f/planforge/pull/115) standard merge `e9a1873c94240c01faba212d134a0c0b8987441b`, exact second parent and retained remote source `688ee33d4a35487bb6464ab14137e13533346fa1`, identical tree `2816fd8e2227883e232599416577c2728675fb52`. Exact PR [frontend](https://github.com/Aliz-f/planforge/actions/runs/48599817911) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48599816742), merged-main [frontend](https://github.com/Aliz-f/planforge/actions/runs/48603040757) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48603040525) all passed. Main logs: 47/47 frontend, 478/478 Python in 84.535s, real Chromium Workspace/Execution Studio/native Roadmap, actual MCP save revision 1/restart/additive revision 2/unchanged revision 1. Native agents used a synthetic loopback model gateway, not Lehmus; no real provider or private DB acceptance. #114 closed completed. #104/#55/#56 stay open through WEB.5.

## Scope and gates

Parent #104; functional acceptance #55/#56. Work on `feat/web5-frontend-acceptance`. Maintain native agents, RAG, MCP persistent memory, exact native acceptance/save authorization, single local manager, immutable revisions, explicit consent, no automatic ambiguous replay and no production preview data. Preserve Streamlit until real-provider replacement acceptance. No direct main push or history rewrite.

| Stage | Required work | Acceptance |
|---|---|---|
| A | Repository/functional parity audit; selection guidance; journal maintenance | Read-only route tests; exact retention/delete consent, terminal/idle guards, same coordinator, explicit uncertainty reconciliation and no replay; temporary-store tests |
| B | Compare all 17 approved Figma screens | Runtime screenshots at 1440px plus representative narrow screens; record intentional departures and missing/omitted evidence |
| C | Serve compiled SPA through FastAPI | Explicit local GET/HEAD routes, static containment, missing-build handling, API/health errors never served as HTML, scoped CSP and unchanged API protections |
| D | Regression, security, accessibility | Compiled browser/HTTP tests, keyboard navigation, focus, responsive layout, dependency/security review; native save/RAG/MCP and CLI regression |
| E | Owner real Lehmus acceptance | Isolated test stores, actual native agents, RAG and exact Critic evidence, authorized save/restart/additive revision, immutable prior snapshot, no private exports or secrets |
| F | Retire Streamlit | Only after E and functional parity; uv-managed lock and tests, remove obsolete launcher and shims, CLI preserved |
| G | Final integration | Exact-head PR/main CI, standard merge, source retained, docs and issue closure; then Phase 05 |

## Preliminary audit (source and design inventory, not runtime acceptance)

- All 17 approved Figma frames located in read-only metadata; handoff 13:53. Desktop width 1440. Production route counterparts exist; actual screenshot comparison remains 0/17.
- Journal purge/delete already exist in FastAPI and typed client but lack production UI and shared command intents; legacy project_page provides them. Keep exact PURGE/run-ID consent and existing server protection. Never replay after a lost response.
- Unselected execution/roadmap landing pages used misleading future-stage placeholders. This first candidate replaces them with selection guidance and separate not-found UI; Settings accurately describes detailed review. New source and real-browser regression assertions are staged, not yet executed.
- API CSP default-src none is unsuitable for SPA HTML; scope UI policy without loosening API security. No static hosting yet.
- Offscreen mobile sidebar links potentially focusable when closed; missing Escape, focus management and aria-expanded; settings link lacks navigation-close callback. Verify in real browser before acceptance.

## Verification and handover

Baseline main CI above is verified. New branch changes require exact PR CI; no new local tests, live provider, private database, dependency change or design modification. Next implement journal maintenance with shared command coordinator and temporary-store regressions. Do not remove Streamlit. Record actual test evidence and AI usage.

## WEB.5A candidate: diagnostic maintenance

Settings now exposes explicit configured retention and single exact terminal journal deletion with inspect-before-consent. Shared command coordinator rechecks idle and exact identity/eligibility, blocks duplicate dispatch, displays actual deletion boolean/retention count, and reconciles ambiguous responses via current journal health, exact target presence/absence and bounded history without replay or attribution. Existing API contracts and backend protected-row policy unchanged. Single-record deletion is conservatively disabled while a live unused save receipt is available; retention can remove diagnostic evidence and unsaved live results, so warn and require literal PURGE. History links to maintenance. Added three command tests and temporary-store Chromium assertions (exact consent, delete, purge, unchanged project snapshot). New code/test execution pending exact draft CI, no private DB/real provider. Next check CI, fix failures, complete design and accessibility audit before cutover.

## WEB.5A verification and WEB.5B evidence candidate

Exact source ac8854bd05d333939ebfd46e55236b8e900acd74 passed [frontend 48605198425](https://github.com/Aliz-f/planforge/actions/runs/48605198425) (51/51, actual Chromium journal deletion/retention, unchanged project snapshot, native MCP save/restart) and [Python 48605198413](https://github.com/Aliz-f/planforge/actions/runs/48605198413) (478/478 in 93.625s). No real provider or private DB. WEB.5A functional parity corrections offline verified; comprehensive review continues.

WEB.5B candidate adds reproducible screenshots of 17 real production React routes served by Vite/FastAPI in existing temporary-store browser regressions (not preview fixtures or actual Lehmus). Desktop 1440x1120 except execution overview 1440x1408; four representative mobile captures at 390x844. Capture includes route/viewport/scroll bounds; CI validates all files and uploads short-lived test-only artifact. Actual visual comparison and intentional-difference review are still required; no pixel equivalence claim. Mobile sidebar now inert/hidden when closed, modal background inert, explicit close and focus, Escape/Tab handling, Settings closes on navigation, resize restores desktop links. New keyboard assertions and capture verification require exact CI. No native, API, database or dependency changes.

## WEB.5B initial visual evidence

251bd7eb72152af20a13d8a30b6db97e08daacef exact [frontend 48606788066](https://github.com/Aliz-f/planforge/actions/runs/48606788066) and [Python 48606787894](https://github.com/Aliz-f/planforge/actions/runs/48606787894) passed (51 frontend, 478 Python in 71.016s; real Chromium mobile keyboard and native loopback regressions). All 21 screenshots and metadata were retrieved and inspected against 17 actual Figma frame renders; all viewport bounds passed. See [WEB5_VISUAL_AUDIT.md](WEB5_VISUAL_AUDIT.md). First corrections: CTA contrast, obsolete planning help, critical-path amber and legend, stable stacked usage, actual artifact selection, selected-project capture and removal of drawer transition. Candidate CI pending.

Visual correction candidates now also include exact observed elapsed intervals and live role cards, paged requirement-to-task matrix, selected requirement details, numeric risk heatmap, and native completed overview capture. All are presentation-only. See WEB5_VISUAL_AUDIT.md. Exact head CI and follow-up visual inspection required.

## WEB.5B verified baseline and WEB.5C candidate

Exact visual head d81bc2c32881e141ba30e9d319ce1649316f7f01 passed [frontend](https://github.com/Aliz-f/planforge/actions/runs/48608619264) (53/53) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48608619289) (478/478 in 67.298s), actual Chromium and native loopback MCP, and [21 captures](https://github.com/Aliz-f/planforge/actions/runs/48608619264/artifacts/16434876463) reinspected. Offline design audit/correction pass complete, not pixel-equivalence or actual provider acceptance. WEB.5C candidate implements explicit --serve-ui mode (ADR-070) with trusted bounded build snapshot, exact GET/HEAD route allowlist and scoped UI HTML CSP; API-only mode, existing protections and schema unchanged. Actual compiled HTTP and full browser regressions added alongside retained Vite regression; candidate exact CI pending. No legacy retirement.

## WEB.5C verified and WEB.5D candidate

Exact compiled head 9c7a49751e018175e8ee6c79e7d4d52a3d4aa1b9 passed [frontend](https://github.com/Aliz-f/planforge/actions/runs/48610433092) (53 frontend, Vite and compiled real Chromium, scoped CSP, 21 captures, actual native loopback MCP and immutable revision) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48610433185) (483 tests in 96.850s, OpenAPI unchanged). WEB.5C offline gate met. WEB.5D first candidate adds security defense-in-depth, safe revision bounds, keyboard skip and route focus, accurate sidebar current state and reflow styling. Exact new CI pending; no public deployment, owner/private data or real Lehmus acceptance.

WEB.5D second candidate: actual browser negative tests for inert markup-like project and RAG records and blocked inline script/frame on temporary local page; keyboard skip and route focus checks; responsive measurements at 320/390/768/1024 for 17 captured screens; independent locked Python/npm advisory checks. See [WEB5_SECURITY_AUDIT.md](WEB5_SECURITY_AUDIT.md). Exact CI/advisory triage pending.

Exact pre-remediation head d85560d529c8813c8af27e47625880ce2bd93a4a passed frontend 48612281062 (53/53, compiled/native, 68 reflow checks, 21 captures, actual CSP negatives) and Python 48612281101 (484/484 in 96.704s), but advisory 48612281585 failed one dotenv finding. Read-only pinned uv 0.13.9 resolver 48612763141 / artifact 16437590214 generated exact 1.2.2 update and verified only that locked package version changed. Downloaded files independently hashed: pyproject.toml 7d28ea97fd4e7834a80a12a7ad373b523159f99b; uv.lock 3bd660fa3e8a7f0337180897485e6e11b733cdfe. Apply only the generated patch, remove temporary resolver workflow, retain permanent advisory gates, and rerun exact-head full CI. No waiver, no other package upgrades, no actual operator .env access. Post-update CI pending.

## WEB.5E.1 real-execution UI corrections (candidate)

Owner screenshot archive shows a completed standalone Lehmus run, not saved-project acceptance. Roadmap scope optimization, source excerpts and immutable revision comparison now use labeled values/lists rather than raw JSON. JSON downloads remain exact. Natural display ordering (not CPM changes), default task details/table, collapsible waves, off-page mapping indicators, capacity warning and recorded architecture grouping. No inferred architecture edges, no change to receipt authority. Exact CI pending.

Corrective navigation and notification: admission notice reads only exact run, polls while unsettled and shows observed terminal state; accepted result offers roadmap link. In-memory last selected run supports navigation outside exact routes but never grants authority or silently changes explicit project context. Settings humanizes units and labels. Exact CI pending.

Execution corrections: compact observed span map and event rows; default inspectors; readable/compact/raw selected message views, system instructions opt-in; tool outcome distinction, recorded source absence explanation, formatted durations/tokens and structured counters; terminal Live title. Exact evidence remains accessible, no inferred dialogue/authority. CI pending.

Corrective follow-up: recent retained run selector (read-only exact identities), explicit standalone/clarification guidance, readable selected text and opt-in long context, budget meters only for actual charged counters/limits, separate knowledge/MCP sections and actual error/later same-parent tool links, high-impact security advisory warning. Architect, supervisor and Critic guidance tightened for relevant retrieval, genuinely conflicting requests and missing ownership authorization. Strict runtime validation/receipt/save authority unchanged. Actual missing-RAG/first-Critic-error cause remains unknown without the specific redacted journal; prompt changes are not live-provider verification. Intermediate browser assertion incorrectly expected generic incomplete for clarification; changed to exact distinct state. New candidate CI required.

Corrective head d1766e8ad3452c95f088d0bcc6c6f44f8fe82e64 passed exact frontend 48620112206 (54/54, compiled/Vite, 68 reflow checks, 21 captures, actual native loopback save/restart) and Python 48620112199 (484/484 in 77.766s), advisory 48620112237. Retrieved/inspected all 21 capture viewports in artifact 16440832268; selected readable messages and labeled roadmap comparison visible. This final test-only candidate additionally asserts successful admitted-run transition, exact last-selected navigation with unchanged run/project records, no raw JSON in all roadmap views and source-level no diagnostic payload/pre elements. Repeat exact-head CI before acceptance; actual Lehmus project-memory gate still open.

## WEB.5E.1 follow-up readability candidate

Owner screenshots 21–24 reveal crossing graph edges, clipped task titles, long retrieved excerpts and raw timestamp/identity displays. Replaced index-based graph with exact dependency layers, orthogonal routes, full-width interactive nodes and optional selected-neighbor view; unresolved dependencies explicitly reported, no inferred edges. Architecture source cards collapse excerpts/identifiers, readable bounded previews, explicit exact text. No runtime, contract or persistence changes. CI pending.

Follow-up readability audit: shared run-ID display keeps both ends and reveals exact full identity on demand; timestamps show browser-local date/time with zone and exact ISO tooltip; history status and duration formatted. Applied to workspace, saved project library, selection routes, roadmap header/source, execution header/inspector, sidebar, and routine notices. Explicit write/reconciliation confirmations and raw evidence preserve exact values. Source cards reused for execution knowledge; planning context selection and no-project guidance clarified. No schema, native runtime, dependency, persistence or authority changes. Exact candidate CI pending.

## WEB.5E.1 message explorer correction

Owner observed repeated role-user messages at agent and model boundaries, and context replay after tools. Capture source confirms intentional agent_start/end and model_request/response/error observations. New default activity groups exact ordered unique agent/tool boundaries, model view groups exact run/span/parent/actor and shows response with collapsed inputs and exact repeated prefix within the same invocation, raw view exposes every relevant loaded event. Unmatched/ambiguous boundaries stay separate. Structured function calls/results expose recorded names, arguments, call IDs and values; no guessed sender, recipient or model reasoning. No journal/API/runtime or prompt changes. Prior readability head 0c79e0e frontend failed narrow workspace viewport; added measured diagnostic and stable resize check, still requires real browser pass. Exact candidate CI pending.

Message candidate 62b634ad76f2957c24dae18c8dd02fcb5a70ab8d: frontend job 149439664468 passed 61/61 unit tests, typecheck failed unused ReadableValue import; browser job 149439665451 passed actual exact model boundary grouping, collapsed repeated context, typed tool output and complete raw request access, then failed prior workspace overflow at 390px (scrollWidth 434; long project H3). 20cfdad removed unused import and exposed full selected raw event. Follow-up fixes the actual heading min-content width and full identifier expansion; no hidden overflow. Exact final CI pending. No real Lehmus or owner data.

## WEB.5E.1 inline architecture references

Exact prior 386354a CI: Python/advisory and frontend unit/build passed; actual Workspace browser passed (including Messages and narrow layout), native continuation test timed out because it clicked a matching run ID in the project list rather than the selected-project detail. Corrected exact target. Architecture rationale, component mappings/responsibilities, decisions, tradeoffs, assumptions and alternatives now present explicit known requirement/source references as clickable labels. Source numbering is first observed prose appearance, then remaining declared/recorded IDs; duplicate or missing references remain unresolved. Read-only selected detail, original rationale, exact chunk provenance and exports preserved; no raw JSON or external fetch. Unit and browser checks added. Candidate CI pending.

Reference browser coverage uses existing native loopback gateway with actual local SQLite knowledge retrieval; synthetic gateway cites the exact returned ID in rationale (test-only flag). Checks requirement/source selection, excerpt and full-ID disclosure, original rationale, focus return and unchanged result. No real provider or application runtime change. Candidate exact CI pending.

## WEB.5E.1 unified dashboard navigation

Owner requested simpler navigation and synchronized Figma. Prior citation exact head 459d2860ad85b9afdd91c319e0ecb4a56d0775a1 passed all three workflows 48628373950/48628373381/48628373438. Dashboard is one shared shell on /, /history and /planning/new; only Projects, Runs, New plan panels; no parallel action cards, stale sidebar run context or duplicated journey explanation. Two global links Dashboard and Settings & help; exact execution/roadmap/revision routes and compatibility selectors remain valid. Projects use compact selectable rows and a single detail pane with explicit continuation, saved roadmap, linked execution, scoped runs and comparison; focus moves to selected details. Runs use fewer columns and direct exact roadmap links only for completed planning records, with inspection availability checked separately. No inferred run or automatic writes. Preview remains isolated and reflects dashboard panels. Figma revision page 28:50 (same file 1S8Q8q1ivYX6TQUTZ0x01y), 18 frames initially cloned and revised, original 17 retained. First candidate a3d9522 frontend unit/typecheck/build success; browser 149449165363 failed test clicking pagination before async list loaded, fixed by wait for enabled next page. Exact CI required. Real Lehmus acceptance remains outstanding.

Unified navigation intermediate candidate f3f3a9f passed frontend unit/typecheck/build, advisory audit and Workspace Chromium scenario (panel switch, actual project creation/selection focus, pagination, execution evidence, journal maintenance and mobile keyboard navigation). Native browser test asserted the exact completed-run link before asynchronous history load settled; now waits for that exact link, not a generic header. Earlier 29a5fef test asserted obsolete empty-project label; corrected. Final Figma navigation revision contains 19 editable frames, including Projects (28:51), New plan (28:178), Runs (28:2744), Settings (31:201), 8 execution and 7 roadmap/comparison frames. Original 17 frames preserved; font Inter and zero raster fills confirmed. Actual full regression pending.


### Pre-Docker integration reconciliation (2026-12-10)

Exact corrected code `729dbc5277702b885c199ccdebe71e295f1a4f7a` passed all three workflows: [frontend](https://github.com/Aliz-f/planforge/actions/runs/48634033981) 66/66 tests and real Vite/compiled Chromium; [Python](https://github.com/Aliz-f/planforge/actions/runs/48634034012) 484/484 in 69.580s; [advisories](https://github.com/Aliz-f/planforge/actions/runs/48634034053) both jobs succeeded. Actual browser logs confirm native loopback MCP save, restart, additive revision 2, immutable revision 1, exact recorded plan comparison and no recorded CSP violations in normal compiled use. Synthetic loopback model gateway, not actual Lehmus.

See [PRE_DOCKER_AUDIT.md](PRE_DOCKER_AUDIT.md) for phase inventory, confirmed fixes, updated design and prerequisites. Owner live acceptance, legacy retirement and exact PR/main integration are still required; Phase 05 not started.


## Guided owner acceptance

Exact audit head `89bac6c653289ba815d88d7d86cf55c0ff28f7f4` all three CI workflows passed: [Python](https://github.com/Aliz-f/planforge/actions/runs/48635284717) 484/484 in 91.450s, [frontend](https://github.com/Aliz-f/planforge/actions/runs/48635284806) 66/66, Vite and compiled actual Chromium, native loopback MCP and retained comparison, 21 capture artifact verification; [advisories](https://github.com/Aliz-f/planforge/actions/runs/48635284731) both succeeded.

With campus/VPN connected and the official local credential already configured, use a clean checkout of the current draft branch. Build the production assets, then run the guided owner-only helper:

```bash
uv sync --locked
(cd frontend && npm ci && npm run verify:api && npm run build && npm run verify:production)
uv run --locked python -m scripts.web5_owner_acceptance
```

The helper creates fresh private stores, chooses a local port, launches the real compiled service twice, and performs only read-only HTTP/CLI verification. The owner creates the synthetic project, generates both plans and explicitly approves each save in the browser. It validates exact saved plan fields, native tool/transport/consent evidence, additive continuation, immutable revision 1 and CLI parity. The final JSON is safe summary evidence only; keep raw stores/logs local. An incomplete run stops acceptance without automatically retrying or deleting any data. Visual/export checks are reported by the owner, not inferred from automated reads. CI exercises the verifier with the existing actual native loopback browser scenario; that does not verify the official Lehmus endpoint. No legacy retirement or merge before actual owner acceptance.


### Owner save-notification correction

Owner reported an eligible live Lehmus result at base/current revision 0 with the success banner still visible. The client previously required an idle command slot even for the same accepted run. The save slot now permits the exact admitted run/project to replace its admission notice after explicit approval and fresh workspace/run/project checks; other notices, pending commands and unknown outcomes remain blocked. No authority is derived from the banner. Native receipt, revision, validation, Critic, duplicate dispatch and reconciliation boundaries are unchanged. Added coordinator negatives and browser regression (checkbox enabled with banner; continuation saves without dismissal). Guided helper no longer instructs dismissing the success notice. Exact candidate CI and live save/restart/revision 2 remain pending; do not retire Streamlit or merge yet.


### Owner first save succeeded; restart helper correction

Owner provided both isolated acceptance SQLite stores and clean shutdown log. Actual revision 1 committed (planning b4baf023e3bc4c76878851c0fb04e88c; save 6bae6a53667a40f5be2e96590a1ad19d), exact stored candidate and retained artifact fields/capacity/source rows match; 72.721s, 40,377 tokens, 6/6 native tools, 2 RAG sources, Critic approve, both SQLite quick_check OK. Twelve-event save journal shows explicit approval, native MCP response and committed revision. Helper stopped with generic OSError after first server shutdown, no second startup. Old port probe omitted SO_REUSEADDR; local socket reproduction showed errno 98 with closed HTTP-like TCP connection in TIME_WAIT, while matching Uvicorn reuse option succeeds. Exact original errno was not logged; diagnosis strongly supported, not proven. Probe now sets SO_REUSEADDR while rejecting active listeners, with regression test and safe errno diagnostic. Explicit --resume verifies the original isolated workspace contains exactly one project at revision 1 and three matching completed runs, exact unredacted recorded artifact, native consent/RAG/Critic/save and current/immutable snapshots, then launches fresh service on a new local port. Does not recreate or resave revision 1; summary explicitly distinguishes recorded resume evidence from same-process live evidence. Run `uv run --locked python -m scripts.web5_owner_acceptance --resume data/web5-owner.3yt6yhkd` with existing 32000/120/420 overrides. Continue with revision 2 only. Prior head 1ed3cdb CI all green; new CI and owner second revision acceptance pending. No runtime, frontend, dependency or Docker change.
