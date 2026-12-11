# Local validation guide

> **Current frontend direction (ADR-061, #104):** owner approved the [Figma redesign](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y). [PHASE_04_WEB.md](PHASE_04_WEB.md) is the active migration plan; Streamlit is retired in WEB.5F; historical code remains in retained Git commits. Existing native backend and data contracts remain. WEB.1–4 provide integrated local API and React frontend; WEB.5 accepted compiled serving, dashboard and offline browser acceptance. Owner real-provider acceptance was verified at 86904d7; final cutover CI/integration passed on PR #117; see [pre-Docker audit](PRE_DOCKER_AUDIT.md).


Phases 01–04 functional acceptance is complete; no need to rerun successful samples solely for evidence. The dated Phase 04 legacy validation sections below are historical, not runnable procedures in the current React-only checkout. Current native UI launch is documented in README; Phase 05 acceptance evidence and completed owner readback in [PHASE_05.md](PHASE_05.md). Historical commands, intermediate failures and earlier acceptance steps remain in the [immutable pre-audit validation log](https://github.com/Aliz-f/planforge/blob/79f760f91dd2f8238125bbe097e01e5b3a5928fd/docs/LOCAL_VALIDATION.md).

## Reproduce the locked baseline

```bash
git switch main
git pull --ff-only origin main
uv python install 3.12
uv lock --check
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
git diff --exit-code -- pyproject.toml uv.lock
```

No VPN/LLM credentials are needed for offline tests; native SDK integration tests use synthetic HTTP/SSE loopback traffic. Verify GitHub CI on exact PR head and after merge. Preserve source/merge SHA and actual evidence; see CONTRIBUTING and BRANCH_HISTORY.

## Provider compatibility and real workflows

Set LEHMUS_API_KEY locally in .env (never commit it), use Chat Completions, connect campus/VPN. Normal selected-mode smoke #3 passed on replacement jwwqblcgkizlhxjjbkcp (ADR-082); prior comparative diagnostic on historical model passed native Chat Completions but not Responses. Phase 06 E01/E02 managed attempts timed out; do not repeat them or accepted smoke solely for evidence. See PHASE_06_METRICS.md.

```bash
uv run --locked python -m scripts.smoke_test
# Optional diagnosis only, not a fallback or production workflow:
uv run --locked python -m scripts.smoke_test --diagnose
uv run --locked python -m planforge.cli --sample --critic
```

The sample is a real model run. For targeted advisory exercise (if relevant after future changes):

```bash
PLANFORGE_AUTO_RETRY_RUN=true PLANFORGE_MAX_RUN_RETRIES=1 \
uv run --locked python -m planforge.cli --request "Plan a small Python web task manager with mandatory authentication, per-user CRUD, input validation and tests within 30 hours. Notifications optional. Use get_run_status before delegation, ask the architect to use check_architecture_coverage and the planner to use analyze_task_schedule before check_candidate, where feasible. These are planning diagnostics, not product requirements." --capacity-hours 30 --critic
```

All optional tools remain optional; count only actual observed native dispatches. For completed plans require deterministic validation, mandatory coverage, application-owned candidate publication and exact approving review in Critic mode. Do not equate complete journal with complete plan. Do not induce real campus transport failures, raise limits to hide errors, or claim synthetic tests are campus tests.

## Local history and export

```bash
mkdir -p outputs
uv run --locked --offline python -m planforge.cli --journal-list
uv run --locked --offline python -m planforge.cli --journal-show RUN_ID --output outputs/journal-RUN_ID.json
```

Replace RUN_ID with actual stderr ID. Use a fresh filename, no concatenated JSON. These commands do not call the provider; list returns up to 100 latest runs. Inspect final state, actual events and span relationships, safe arguments/results, validation/publication/review links, token usage coverage and limits. Read after disconnecting VPN if separately verifying offline DB replay. Do not share raw private journal contents. Use metadata capture with --journal-mode metadata for minimized data. New explicit export files are owner-only on POSIX; a failed write may leave a partial new file.

## Clarification, failure and retry

```bash
uv run --locked python -m planforge.cli --interactive --critic --request "Plan an online store" --capacity-hours 60
uv run --locked python -m planforge.cli --sample --critic --retry-run RUN_ID
```

Use synthetic answers, no credentials. Blank answer/EOF stops; up to two answered rounds. Explicit retry requires a retained finished unsuccessful session and resupplied request. Optional automatic recovery is off by default, at most one extra linked run if enabled and eligible. Export each linked run independently. Ctrl-C is cooperative cancellation; upstream may continue. Restart marks interrupted managed runs, never silently replays them. Broader scenarios and integrated evaluations remain #13.

## Later milestones

Native RAG (#7/#85), MCP/project memory (#8–10) and React/FastAPI WEB.5 (#104/#116) are accepted. Streamlit retired; Docker #119 is accepted, including supplementary owner readback. Use current README for compiled frontend launch; do not treat historical Streamlit procedures as current. See ROADMAP, CONTRACTS and EVALUATION.

## Standalone retrieval (#6)

    uv run --locked --offline python -m unittest discover -s tests -p test_rag.py -v
    uv run --locked --offline python -c 'from planforge.rag import search_knowledge; import json; print(json.dumps(search_knowledge("SQLite concurrent writes"), indent=2))'

No provider or credential required. Check result IDs, attribution and scores, then try an unrelated query. Native RAG journal acceptance passed separately in #7/#85; see PHASE_02.md.

## Native RAG targeted acceptance (#7)

    uv lock --check
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p test_rag_integration.py -v
    uv run --locked --offline python -m unittest discover -s tests -v

After CI passes and exact branch checked out, use university network/VPN and existing local .env. Do not copy credentials. Target one synthetic project with explicit Python constraint and request for relevant SQLite/architecture evidence; do not raise limits or enable recovery to force success. Use a fresh private output directory (outside repo).

    out=$(mktemp -d)
    uv run --locked python -m planforge.cli --request 'Plan a small Python web task manager with mandatory authentication, per-user CRUD, input validation and automated tests within 30 hours. Notifications optional. Ask the SoftwareArchitect to use search_knowledge for SQLite concurrent writes and simple architecture tradeoffs, then cite only actual returned relevant IDs. This is planning guidance, not a product feature.' --capacity-hours 30 --critic --journal-mode detailed --format json --output "$out/plan.json"
    # Copy the actual final Journal run ID from stderr (32 hex), then:
    uv run --locked --offline python -m planforge.cli --journal-show RUN_ID --output "$out/journal.json" >/dev/null

Inspect exit code, exact HEAD, COMPLETE/structural/native validation, actual retrieval events and returned rows/scores, final source IDs and resolved records, actual approval and exact candidate alias, omissions/redactions, duration and counts. No requirement to rerun prior Phase 01 demonstrations. Share only inspected redacted synthetic evidence; never real credentials or raw sensitive content. If no retrieval/empty/failure occurs, retain evidence and investigate; do not claim successful live acceptance.

## Large corpus import and retrieval evaluation (#85)

Run against exact passing PR head from repository root; no campus/provider access for the first two steps. Existing local changes must be preserved.

    uv lock --check
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p test_corpus_import.py -v
    uv run --locked --offline python -m scripts.import_knowledge
    uv run --locked --offline python -m scripts.import_knowledge --check
    umask 077
    out=$(mktemp -d)
    uv run --locked --offline python -m scripts.evaluate_retrieval --top-k 5 > "$out/retrieval-benchmark.json"

The explicit importer requires public HTTPS, not a key/VPN. Expected 733 imported plus 15 bundled documents, actual chunks and latency must be reported. If installed import already exists, --check it first; do not delete or overwrite data automatically. Share the actual import/check JSON, benchmark JSON and exact HEAD, not raw source files or credentials. Evaluate result/misses before choosing a targeted campus run with imported citations. Keep all existing execution limits.

Phase 02.3 import, benchmark and targeted live acceptance already passed; no repeat download or live sample is required simply to record evidence. Use these commands for a fresh clone or intentional evaluation. The stricter --check verifies existing source metadata and original notice blobs without downloading. Benchmark metrics are document anchors, not semantic answer accuracy.

## Phase 03.1 offline repository tests (#8)

    uv lock --check
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p test_memory.py -v
    uv run --locked --offline python -m unittest discover -s tests -v

Tests use temporary SQLite files and synthetic accepted candidate/evidence fixtures. No actual project database, journal, campus key, imported corpus or network needed; no actual native save/load workflow until #10. Test exact PR/main CI before acceptance.

## Phase 03.2 actual MCP stdio tests (#9)

    uv lock --check
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p test_mcp_stdio.py -v
    uv run --locked --offline python -m unittest discover -s tests -v

Actual SDK subprocesses, temporary synthetic DBs and grants, no network or campus credentials. Do not start the server with a real key or untrusted scope; ordinary CLI remains unchanged until #10.

## Phase 03.3 native memory acceptance (#10)

Historical acceptance procedure: PR #95 and merged main passed. For a new demonstration use current passing main or the exact retained source; no need to rerun the accepted scenario. Use a new dedicated synthetic project ID and separate test DB paths within data; if either path/ID already exists, choose another unused pair/ID instead of removing or overwriting anything. The user must run the live provider workflow on campus/VPN with their local configured Lehmus key. Do not copy .env, credentials, or raw private project/journal exports into Git.

```bash
git fetch origin
git switch feat/p03-03-supervisor-memory
git pull --ff-only origin feat/p03-03-supervisor-memory
git rev-parse HEAD
uv lock --check
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -v
export PLANFORGE_DB_PATH=data/phase03-live-projects.sqlite3
export PLANFORGE_JOURNAL_DB_PATH=data/phase03-live-journal.sqlite3
# Choose unused paths above before executing create.
uv run --locked --offline python -m planforge.cli --project-create memory-demo --project-name "Synthetic task manager"
uv run --locked python -m planforge.cli --project memory-demo --sample --capacity-hours 40 --critic --save --format json --output data/phase03-live-plan1.json
uv run --locked --offline python -m planforge.cli --project-show memory-demo --revision 1
# Each CLI invocation is a fresh process. Preserve requirements, selected pattern,
# existing stack and decisions, and add exactly one new requirement.
uv run --locked python -m planforge.cli --project memory-demo --request "Continue the saved synthetic task manager. Preserve all prior requirement records and decisions, the selected architecture pattern and existing stack. Add search of tasks as a new required feature, with tests. Adjust the roadmap within 45 hours." --capacity-hours 45 --critic --save --format json --output data/phase03-live-plan2.json
uv run --locked --offline python -m planforge.cli --project-show memory-demo --revision 1
uv run --locked --offline python -m planforge.cli --project-show memory-demo --revision 2
uv run --locked --offline python -m planforge.cli --journal-list
```

For each accepted plan, review the printed plan first and type SAVE only if acceptable; blank/EOF or anything else declines. Do not pipe automatic approval. A complete plan alone is not a saved revision. Check persistence.status=committed, revision 1 then 2, base_revision 0 then 1, exact native get_project and required Critic approval, unique accepted run linkage, unchanged revision 1, prior requirement/decision preservation, new requirement in revision 2, and the linked save journal (use --journal-show with persistence.journal_run_id and accepted run ID). Record actual HEAD, exit codes, revision numbers and sanitized event/status evidence; retain raw files locally. If incomplete, conflict, unknown, cancellation or journal failure, inspect storage/history, stop and report rather than automatically retrying or replaying writes. The offline provider fixture is not campus acceptance. No need to rerun already accepted earlier milestones.

### Resume the existing live test after the continuation repair

If revision 1 was already committed by the successful search-focused run, do not recreate or overwrite the database. Use the same exported PLANFORGE_DB_PATH and PLANFORGE_JOURNAL_DB_PATH, confirm the updated exact passing branch HEAD, and inspect current revision. Continue that actual baseline with a new mandatory feature (task status management, pending/in progress/completed, unit and integration tests), 60h capacity and --critic --save. Use a fresh output filename, review both prior and new requirements before typing SAVE. Verify revision 1 unchanged, revision 2 committed from base_revision=1, and export both planning and save journals using their actual run IDs. If incomplete, export detailed failed run via --journal-show rather than repeatedly rerunning. No deletion/replay.

Final #10 acceptance passed. Preserve the existing synthetic demo DBs and exports locally; no further live invocation required for this gate. For the Phase 04 demonstration use a dedicated synthetic workspace and the same shared manager/authorization contracts.

## Pre-Phase 04 audit (#97)

From the accepted audit commit run `uv sync --locked` and `uv run --locked --offline python -m unittest discover -s tests -v`. The targeted regressions are in `tests/test_pre_ui_audit.py` (`uv run --locked --offline python -m unittest discover -s tests -p test_pre_ui_audit.py -v`). Tests use temporary synthetic DBs and actual local MCP stdio where applicable; no provider credentials required. Project list/show are nonmutating readers; an absent DB lists no projects, while a missing project/revision is an explicit error. Explicit `--project-create ... --journal-mode metadata` is supported; read-only query commands reject capture/planning flags. Verify exact PR and merged-main CI before beginning #11. No additional live provider invocation was performed for this audit.

## Historical Phase 04.1 shell validation (#11)

**Historical only:** the Streamlit commands in this and the following two Phase 04 sections require the retained pre-cutover source and lock. Do not execute them on the current checkout; use the compiled React application below.

```bash
git fetch origin
git switch feat/p04-01-streamlit-shell
git pull --ff-only origin feat/p04-01-streamlit-shell
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -p 'test_ui*.py' -v
uv run --locked python -m planforge.ui.launch
```

Before the live run, optionally export fresh synthetic PLANFORGE_DB_PATH and PLANFORGE_JOURNAL_DB_PATH inside data/ (do not overwrite the accepted demo). Close any CLI manager using this journal. Open the configured loopback port. In Planner, choose New plan, enter a synthetic task manager with mandatory auth, CRUD, tests and 40h capacity; enable Critic, detailed capture, no interactive clarification. Start once; observe real state transitions, then inspect completed result and exact review. If incomplete, record actual diagnostic rather than claim success. Cancel/clarification/retry are tested offline; no deliberate live faults required. Reopen the retained run in another tab to verify no duplicate start. After stopping the app, export the actual redacted journal via CLI --journal-show RUN_ID; share synthetic evidence and exact HEAD, not .env or private data. Manual browser layout and keyboard access verification remain owner tasks. Full event replay and project writes are later phases. No additional Phase 03 live run required.

## Historical Phase 04.2 inspector validation (#55)

After exact branch CI passes:
```bash
git fetch origin
git switch feat/p04-02-execution-inspector
git pull --ff-only origin feat/p04-02-execution-inspector
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -p 'test_ui*.py' -v
uv run --locked python -m planforge.ui.launch
```

Use the same synthetic UI journal from #11 for offline replay first. Navigate to Execution inspector and select fd235f3601c14dfb89b38cac3fe0ee7d. Verify actual 80 events, six artifacts, nine model turns, five successful tools, two cited retrieved chunks, 33,909 tokens, 36.146s measured wall duration, exact recorded Critic approval, and 38/40h recorded result. In Planner reopen retained run to verify elapsed ~36.1s. Activity search/filter, Conversations, Tools, Feedback & revisions, RAG evidence, Metrics, Recorded result, Export; explicitly prepare and download JSON, compare parsed object to CLI --journal-show for the same ID. Restart app and verify exact same retained data without a model call. Check resizing, Tab navigation and meaningful control labels. For actual live update evidence, start one fresh synthetic request with Critic and detailed capture; observe live graph/timeline grow during execution, then final summary and replay. If no provider or run fails, keep actual failure evidence, do not claim live acceptance. Share synthetic screenshots and journal only, not credentials or private data. No project write or plan export in #55.

## Historical consolidated Phase 04 local acceptance (#55/#56)

Owner requested complete Phase 04 implementation before local testing. Use integrated main after successful PR/main CI (or the exact passing PR #101 branch if integration pending). Stop all earlier app/CLI managers first.

```bash
git fetch origin
git switch main
git pull --ff-only origin main
git rev-parse HEAD
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -p 'test_ui*.py' -v
```

A. Optional prior journal replay: preserve the prior UI DB environment and start `uv run --locked python -m planforge.ui.launch`. In Execution inspector select fd235f3601c14dfb89b38cac3fe0ee7d if retained. Expect 80 events, six artifacts, 33,909 tokens, 9 model turns, 5/5 native tools, 38/40h, two cited retrieved records. Reopen in Planner, elapsed about 36.1s, no live save permission after restart. Check filters, graph, recorded result and terminal JSON/JSONL/summary export. No new model call. Stop the app.

B. New synthetic workspace (do not overwrite existing DBs):

```bash
DEMO_TAG=$(date +%Y%m%d-%H%M%S)
export PLANFORGE_DB_PATH="data/p04-projects-${DEMO_TAG}.sqlite3"
export PLANFORGE_JOURNAL_DB_PATH="data/p04-journal-${DEMO_TAG}.sqlite3"
uv run --locked python -m planforge.ui.launch
```

Open configured loopback port (default 8501). Projects → Create project, ID p04-demo, name Synthetic task manager, detailed mode. Confirm revision zero and separate committed create journal. Continue current revision in Planner. Use capacity 60h, Critic on, detailed, clarification off (selected project), request: "Design a Python FastAPI and SQLite modular monolith task manager for a solo developer. Mandatory task CRUD, input validation, unit and integration tests. Keep the scope small and local. Use stable requirement IDs and preserve the selected architecture for later continuation." Start once. Observe live graph/Activity while running, then inspect Conversations, Tools, Feedback, Metrics and RAG evidence if observed. Complete required exact Critic approval; if incomplete keep actual diagnostics and do not save. Review all plan panels and exports, verify project remains revision zero before consent. Check the consent checkbox and Save new revision once; expect committed revision 1 and linked operation journal. Download revision 1 JSON from Projects (keep it unchanged for comparison).

C. Restart app using same env, inspect revision 1 and old run, verify no reconstructed save grant. Continue current revision with capacity 80h, Critic and detailed capture; request: "Continue the saved project. Preserve all prior requirement IDs, descriptions and priorities, architectural decisions, selected architecture pattern and technology stack. Add a new mandatory requirement for task status management (pending, in progress, completed), including unit and integration tests. Update the roadmap within capacity and obtain Critic approval of the final candidate." Review and explicitly save only if complete. Expect base revision 1 and committed revision 2; verify revision 1 unchanged, prior requirements/decisions/pattern/stack retained, new requirement and tasks, compare revisions and planning runs. Inspect linked native read and save journals. Download saved revision 2, both planning journals and both save journals. No additional provider invocation needed to check export or replay. If an operation is unknown/conflict, inspect actual state and do not replay.

D. Check browser resize, keyboard Tab navigation and elapsed display. Retention/deletion: use a disposable terminal journal only, not the acceptance records. Wrong typed ID must not delete; exact confirmation removes only that journal and saved revisions remain. Offline tests already cover conflict, cancellation, clarification and protected records. Do not induce live faults unless needed. Stop app and optionally run CLI --journal-list, --project-show p04-demo --revision 1 and --revision 2 with same environment to compare immutable snapshots. Share exact HEAD, synthetic screenshots and downloaded redacted journals/records, not .env or private data. No claim that all live checks have passed until evidence verified.

## WEB.0 preparation and future acceptance
Use locked full Python suite and compile checks; tests/test_frontend_boundary.py now verifies shared imports and the absence of the retired module/dependency. No new provider call necessary. Historical Streamlit procedures above are archived evidence, not runnable current procedures. WEB.1–5 gates in PHASE_04_WEB.md; WEB.5 repeats consolidated synthetic browser workflow with the new routes, exact retained replay and owner-approved two-mode UI. WEB.1 local API launcher and WEB.5 offline custom-browser checks are available; owner real-provider acceptance remains separate. Preserve existing DBs and previous actual evidence.

## WEB.1 local HTTP validation
Use temporary fixture stores in `tests/test_web_api.py`; do not test against private journals. Run locked Python test discovery and compile checks. The native local gateway test exercises actual framework dispatch and explicit MCP save/restart, not Lehmus. Verify GET `/health`, `/api/v1/openapi.json`, `/api/v1/workspace` on the configured loopback port if running locally; no secrets or payloads in terminal logs. Use the same-origin CSRF protocol in WEB_API.md. Real browser and campus gate remains WEB.5.

Pre-WEB.2 audit verification: full locked unittest suite and generated OpenAPI equality, including focused keyset, future-cursor, settlement/recovery and JSON boundary tests. See [PRE_WEB2_AUDIT](PRE_WEB2_AUDIT.md). No actual browser or provider call in this audit.

WEB.5C candidate offline: build frontend with locked npm, then run `uv run --locked --offline python -m scripts.test_web_frontend_transport --compiled`. Tests use temporary stores, not owner databases; actual native SDK/MCP loopback is not Lehmus. For owner use `uv run --locked python -m planforge.api --serve-ui` after build; do not start another manager against the same journal. Real-provider acceptance procedure follows WEB.5E.


## Historical WEB.5 owner acceptance (completed via #117)

Follow the isolated-store procedure in [pre-Docker audit](PRE_DOCKER_AUDIT.md). Do not run two managers on one journal or expose course credentials. Record observed native RAG/Critic, actual save, restart, additive revision 2, immutable revision 1 and CLI read/export parity. Do not mark the gate complete on offline browser evidence alone.


## Guided owner acceptance

Exact audit head `89bac6c653289ba815d88d7d86cf55c0ff28f7f4` all three CI workflows passed: [Python](https://github.com/Aliz-f/planforge/actions/runs/48635284717) 484/484 in 91.450s, [frontend](https://github.com/Aliz-f/planforge/actions/runs/48635284806) 66/66, Vite and compiled actual Chromium, native loopback MCP and retained comparison, 21 capture artifact verification; [advisories](https://github.com/Aliz-f/planforge/actions/runs/48635284731) both succeeded.

With campus/VPN connected and the official local credential already configured, use a clean checkout of the current draft branch. Build the production assets, then run the guided owner-only helper:

```bash
uv sync --locked
(cd frontend && npm ci && npm run verify:api && npm run build && npm run verify:production)
uv run --locked python -m scripts.web5_owner_acceptance
```

The helper creates fresh private stores, chooses a local port, launches the real compiled service twice, and performs only read-only HTTP/CLI verification. The owner creates the synthetic project, generates both plans and explicitly approves each save in the browser. It validates exact saved plan fields, native tool/transport/consent evidence, additive continuation, immutable revision 1 and CLI parity. The final JSON is safe summary evidence only; keep raw stores/logs local. An incomplete run stops acceptance without automatically retrying or deleting any data. Visual/export checks are reported by the owner, not inferred from automated reads. CI exercises the verifier with the existing actual native loopback browser scenario; that does not verify the official Lehmus endpoint. No legacy retirement or merge before actual owner acceptance.

### Current WEB.5 owner evidence and cutover regression

Owner accepted at checkout 86904d761725f36ba0711933bd22fe9cd31fdf71 using recorded-pair mode. Native exact save/approval and R1/R2 readback confirmed, old R1 independently compared across two uploads, all 15 exports checked; CLI parity and owner inspection true. The second pre-save helper observation was missed and remains explicitly false. No additional inference required. For current offline checks use `uv sync --locked`, `uv run --locked --offline python -m unittest discover -s tests -v`, `uv run --locked --offline python -m scripts.export_web_openapi --check`, and the frontend locked build/browser workflows. See WEB5_ACCEPTANCE.md for exact evidence.

## Phase 05.1 listener candidate (#12)

Focused offline tests from repo root: `uv run --locked --offline python -m unittest discover -s tests -p test_container_launcher.py -v` and full suite (includes bridge-header security regression). Native launch remains `uv run --locked python -m planforge.api --serve-ui`. The new exact `--container` argument is reserved for the eventual Docker deployment with host-loopback publication; do not run it directly on the host. Actual bridge, host/adjacent-peer access and lifecycle tests are pending 05.6. No Lehmus or real seed access required for this slice.

## Phase 05.2–05.3 image/Compose candidate

Run from the feature checkout on Docker Engine 28+ and Compose v2. `docker compose up --build -d --wait`, open http://127.0.0.1:8501, `docker compose stop`, then `docker compose up -d --force-recreate --wait` to check retained data. `docker compose down` preserves named volumes; do not add --volumes for an actual workspace. The disposable CI script scripts/docker_compose_smoke.py uses random project name, port 18501, no API key and a dedicated temporary volume, which it removes after testing. No actual provider call. Do not run these commands against a live acceptance workspace or disclose rendered environment/config. The seed overlay is not implemented yet; no live provider/VPN test required for image and idle persistence checks. See [PHASE_05.md](PHASE_05.md).

## Docker validation (Phase 05)

Use Docker Engine 28+ and Compose v2 with --wait. Normal `bash start.sh` and owner-local `bash start.sh --demo` (see [demo guide](DEMO_SAMPLES.md)) print the actual loopback browser address after readiness. Keep both databases and lease in the dedicated local volume; no down --volumes except isolated CI fixtures. With VPN and no provider key, owner container DNS/TCP/certificate TLSv1.3 passed. Offline CI uses actual native SDK/MCP/RAG/Critic with test-only loopback model responses, graceful/abrupt active-run lifecycle and immutable revision checks. Final code CI passed the post-native-commit SIGKILL test. The additional exact original demo GET-only readback subsequently passed; do not repeat solely for evidence. Do not regenerate or disclose raw seed/journals. Exact gate evidence and remaining limits: [PHASE_05.md](PHASE_05.md).


## Phase 06 live gates

[PHASE_06_LIVE.md](PHASE_06_LIVE.md) is a historical reproducibility record, not an instruction to rerun. Normal smoke evidence recorded; E01/E02 stopped after four managed timeouts. Remaining live and independent human evaluation criteria are open in #13; see [metrics](PHASE_06_METRICS.md). No new live inference, sample generation or WEB.5 repeat under the current gate.
