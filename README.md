# PlanForge

A local agentic software project planning system. It turns a natural-language request and explicit effort capacity into requirements, an architecture comparison, a dependency-aware development roadmap and a reviewed or explicitly incomplete result.

**Current milestone:** Phases 00–03 (including 01.6, 01.7 and 02.3) functionally accepted; normal provider smoke and broader semantic/operational evaluation remain Phase 06 work. Local native RAG has 748 documents / 11,942 chunks after the explicit import; the owner measured 90% document-anchor Hit@5 and a complete native run with three exact imported citations and Critic approval. The Phase 02 runtime passed 357 offline tests; pre-Phase 03 audit #88 passed 368 tests and is merged. Phase 03.1 standalone versioned SQLite project repository is accepted (#8, PR #91, 395 tests); scoped MCP stdio is accepted (#9, PR #93, 407 tests); supervisor memory integration is accepted (#10, PR #95, 428 tests, live revision 1 → 2 and immutable history verified); Pre-UI consistency audit #97 / PR #98 hardens storage, capture and protocol boundaries; see [audit](docs/PRE_PHASE_04_AUDIT.md) and its live CI/merge state. Phase 04.1 local Streamlit shell is integrated (PR #99, 451 PR/main tests and actual owner browser execution). Phase 04.2 execution inspector is integrated (PR #100, 459 PR/main tests); Phase 04.3 project workspace integrated (PR #101); the historical main save/navigation AppTest failure was corrected in #105 (465 tests). Owner approved Figma redesign: Phase 04 now migrates to React + TypeScript and FastAPI (#104), with Streamlit retained temporarily until parity. [Migration plan](docs/PHASE_04_WEB.md) and [Figma](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y). Local API accepted in #106 (472 tests on PR and main); Pre-WEB.2 audit #108 / PR #109 is the current gate; see [audit](docs/PRE_WEB2_AUDIT.md). React follows verified audit integration. Docker follows cutover. See [current status](docs/STATUS.md) and [verification/evidence](docs/VERIFICATION.md).

## Implemented capabilities

- Three native Microsoft Agent Framework roles (Supervisor, Architect, Planner); optional fourth independent Critic role using the same model.
- Dynamic native agent-as-tool orchestration, typed deterministic validation, effort/dependency analysis, optional capacity-based scope reduction and advisory risk register.
- Optional bounded clarification and review/revision, architecture alternatives, read-only planning diagnostics.
- Shared local managed run lifecycle, bounded transport/workflow recovery, model/tool limits, cancellation and redacted SQLite execution history with offline export.
- Native Architect-only local retrieval with pinned, attributed upstream documentation, sparse TF-IDF and exact observed-source membership through validation, publication and review; no runtime network retrieval.
- CLI with deterministic Markdown/JSON, no autonomous implementation or external writes.

## Quick start

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/getting-started/installation/), University of Oulu campus/VPN for real Lehmus calls. POSIX local filesystem required for the managed run lock.

```bash
uv python install 3.12
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -v
test -f .env || cp .env.example .env
```

Set your course credential locally in .env; use LEHMUS_API_MODE=chat_completions. Never commit or paste secrets. Initial sync requires dependency access/cache; offline tests use synthetic loopback calls rather than the campus provider.

```bash
uv run --locked python -m planforge.cli --sample
uv run --locked python -m planforge.cli --sample --critic
uv run --locked python -m planforge.cli --request "Plan a Python task manager with login and CRUD" --capacity-hours 30
uv run --locked python -m planforge.cli --interactive --critic --request "Plan an online store" --capacity-hours 60
```

The sample is a real provider request, not a canned response. Explicit capacity is required for complete custom plans. Optional Critic mode requires an actual approving review of the exact latest validated/published candidate. Interactive mode permits at most two answered clarification rounds.

## Output and history

```bash
mkdir -p outputs
uv run --locked python -m planforge.cli --sample --format json --output outputs/plan.json
uv run --locked python -m planforge.cli --journal-list
uv run --locked python -m planforge.cli --journal-show RUN_ID --output outputs/journal-RUN_ID.json
```

Choose new filenames. Existing files are never overwritten; new exports are owner-only on POSIX. Stdout is one final document and diagnostics/run IDs go to stderr. Exit codes: 0 complete, 2 incomplete/infeasible or invalid usage, 1 execution/export error, 130 interrupted. History reads do not call the model; list returns up to 100 latest runs. Detailed local capture is default; use --journal-mode metadata to omit message/artifact payloads. Treat all exports as private, even after redaction. Journal status describes capture, not plan validity.

Optional whole-workflow recovery is off by default. Enable with PLANFORGE_AUTO_RETRY_RUN=true and PLANFORGE_MAX_RUN_RETRIES=1 for one eligible linked retry. Explicit unsuccessful-run retry requires a fresh request and --retry-run RUN_ID. Neither mode resumes a crashed model/tool execution from the journal.

## Documentation

| Purpose | Reference |
|---|---|
| Current project state and next work | [STATUS](docs/STATUS.md), [ROADMAP](docs/ROADMAP.md), [BACKLOG](docs/BACKLOG.md) |
| Course report evidence and actual results | [VERIFICATION](docs/VERIFICATION.md), [PHASE_01_AUDIT](docs/PHASE_01_AUDIT.md), [AI_USAGE](docs/AI_USAGE.md), [EVALUATION](docs/EVALUATION.md) |
| Current architecture and interfaces | [ARCHITECTURE](docs/ARCHITECTURE.md), [CONTRACTS](docs/CONTRACTS.md), [SPECIFICATION](docs/SPECIFICATION.md), [DECISIONS](docs/DECISIONS.md) |
| Development and validation | [DEVELOPMENT](docs/DEVELOPMENT.md), [CONFIGURATION](docs/CONFIGURATION.md), [LOCAL_VALIDATION](docs/LOCAL_VALIDATION.md), [examples](examples/README.md) |
| Phase 03 project memory | [Phase 03](docs/PHASE_03.md) |
| Historical milestone design | [Phase 01](docs/PHASE_01.md), [01.6](docs/PHASE_01_6.md), [01.7](docs/PHASE_01_7.md), [Phase 04 target](docs/PHASE_04.md) |
| Team workflow and cleanup | [AGENTS](AGENTS.md), [CONTRIBUTING](CONTRIBUTING.md), [REPOSITORY_AUDIT](docs/REPOSITORY_AUDIT.md), [BRANCH_HISTORY](docs/BRANCH_HISTORY.md) |

Use scoped PRs with passing CI, standard merge commits and preserved original commit SHAs. Explicit verified cleanup of fully merged historical refs is allowed under ADR-047; never rewrite history or delete active work. Alireza owns unclaimed implementation work until explicitly delegated. Three-person course project, no copied assignment code, no student IDs, credentials, raw private logs or personal reflections committed. Each student writes their own reflection without AI.

## Standalone knowledge retrieval

    uv run --locked --offline python -c 'from planforge.rag import search_knowledge; print(search_knowledge("SQLite concurrent writes"))'

Read [Phase 02 specification](docs/PHASE_02.md) and [corpus guide](knowledge_base/README.md). Standalone search does not call a model or itself authorize citations; only actual native Architect retrieval during a planning run grants eligible source evidence.

## Large local RAG corpus (Phase 02.3)

The bundled 15 curated documents are a fallback/demo. Phase 02.3 adds a pinned inventory of 733 documentation files from 10 licensed upstream collections. Download the actual source text explicitly to local knowledge_base/imported/ before using the expanded corpus:

    uv sync --locked
    uv run --locked --offline python -m scripts.import_knowledge
    uv run --locked --offline python -m scripts.import_knowledge --check
    uv run --locked --offline python -m scripts.evaluate_retrieval --top-k 5

The explicit importer uses public HTTPS; normal retrieval is local and offline (live planning still calls Lehmus). If imported/ already exists, use --check instead of rerunning the importer; do not overwrite or delete the local snapshot. No API key, embedding service or new dependency. See [source guide](knowledge_sources/README.md) for licensing, limits and benchmark interpretation. Functionally accepted: owner verified 733 imports (748 documents / 11,942 chunks total), 90% anchor Hit@5 on 40 queries, 1.819 ms median warm retrieval; actual native imported-source run COMPLETE with three exact citations and Critic approval. See docs/PHASE_02.md for limitations. A new clone still needs the explicit import.

## Persistent project repository (Phase 03.1)

The standalone trusted Python repository stores accepted candidate snapshots and their revision/run linkage in `data/planforge.sqlite3`, separate from `data/execution.sqlite3`. No new provider or dependency; CLI and native Supervisor read integration are available in Phase 03.3. See [repository contract and tests](docs/PHASE_03.md). Do not use the diagnostic journal as accepted project memory.

## Scoped MCP stdio (Phase 03.2)
The existing locked MCP SDK 2.3.0 provides actual subprocess discovery and invocation. A trusted host selects one project and optionally grants the exact create or accepted save operation; no authorization from tool arguments, no provider key in the server. See [Phase 03](docs/PHASE_03.md). Phase 03.3 exposes only selected-project read tools to the Supervisor; writes remain host-authorized.

## Selected-project continuation (Phase 03.3)

Create explicitly, plan with a selected project, and inspect revision history. The model has native read-only MCP tools. A save is a separate trusted operation after full plan review and typing SAVE; --save alone does not grant authorization. Omit --save for read-only planning. Project list/show are independent existing-only readers, with no journal initialization or manager lease. Project creation also accepts `--journal-mode metadata` under the operator capture policy.

    uv run --locked --offline python -m planforge.cli --project-create example --project-name "Example project"
    uv run --locked --offline python -m planforge.cli --project-list
    uv run --locked python -m planforge.cli --project example --sample --critic --save
    uv run --locked --offline python -m planforge.cli --project-show example --revision 1

Use an unused ID, review before approval, and check persistence status independently of planning status. No automatic replay. Continuation is additive; prior requirements, decisions and existing architecture selection/stack are protected. Selected-project interactive clarification and automatic workflow recovery are not supported. See [live validation](docs/LOCAL_VALIDATION.md); actual live continuation and immutable history verified; broader evaluation remains Phase 06.

## Temporary legacy interactive application (Phase 04)

The approved custom frontend is planned in [PHASE_04_WEB.md](docs/PHASE_04_WEB.md). Until WEB.5 cutover, the existing Streamlit app is a fallback and CLI remains supported. Do not run both managers on the same journal.

On the passing Phase 04.3 branch or integrated main, use the same local `.env` and locked environment as the CLI:

```bash
uv sync --locked
uv run --locked python -m planforge.ui.launch
```

Open http://127.0.0.1:8501 (or the configured PLANFORGE_UI_PORT). The launcher binds loopback and disables telemetry. Enter a goal, mandatory features and constraints, positive capacity, optional Critic/clarification and capture policy, then explicitly start. Existing projects can be selected for additive continuation without saving. Cancel active/waiting work or explicitly retry an unsuccessful retained run with resupplied input. The status panel polls actual shared manager state; closing a tab does not cancel the run. Open a retained run from the sidebar to reconnect. The application cannot run concurrently with another manager on the same journal DB. Do not expose it on a network; single trusted local user only. Phase 04.2 (#55) adds live and historical journal inspection: select Overview, Activity, Conversations, Tools, Feedback & revisions, RAG evidence, Metrics, Recorded result or Export. Use the Execution inspector navigation to select the exact retained run. Journal export is explicit and terminal-only. Projects provides actual trusted create, immutable revision selection/compare and explicit continuation. In Planner review a live accepted selected-project plan and authorize Save new revision; no automatic save or replay. Run history compares retained runs and exposes explicit journal maintenance. Structured plan tabs show requirements, architecture, tasks/DAG/ideal parallel schedule, risk/review, sources/decisions and Markdown/JSON downloads. Saved revisions lack live risk/review/trace; inspect the linked retained run. See docs/PHASE_04.md, docs/PHASE_04_1.md and docs/PHASE_04_2.md, docs/PHASE_04_3.md and the consolidated test in docs/LOCAL_VALIDATION.md.

### Custom web API (WEB.1)

The approved local web transport is integrated. Run `uv sync --locked` and `uv run --locked python -m planforge.api` (close Streamlit first; loopback configured port). `/health` and `/api/v1/openapi.json` expose readiness and the versioned schema. See [WEB_API](docs/WEB_API.md) for trusted local write protocol. React and final browser acceptance remain future stages.

**WEB.2 frontend foundation (accepted):** #110 / PR #111, [Workspace handover](docs/WEB2_WORKSPACE.md). Real project library, creation, history, settings and explicit planning admission now consume the typed local API. Offline Chromium exercised actual local Vite/FastAPI and temporary stores; Execution Studio is accepted in WEB.3 #112/#113 and Project Roadmap is accepted in WEB.4 #114/#115, owner live/browser and cutover WEB.5. The dev-only preview is synthetic. See PR CI for exact-head and integration evidence.

**WEB.3 Execution Studio:** [implementation handover](docs/WEB3_EXECUTION.md). Eight real evidence views and explicit live controls accepted in PR #113 with exact PR/main CI. No new backend authority, provider call from browser or dependency.

**WEB.4 Project Roadmap:** [implementation handover](docs/WEB4_ROADMAP.md). Seven real plan/revision views and exact native receipt save accepted in PR #115. Exact PR and merged-main CI passed (47 frontend and 478 Python tests, actual Chromium/native loopback agent/MCP save and restart). Full owner live, production static serving/security and legacy cutover remain WEB.5.

**WEB.5:** [#116](https://github.com/Aliz-f/planforge/issues/116) — [acceptance and cutover plan](docs/WEB5_ACCEPTANCE.md). Streamlit remains a fallback until the replacement passes real-provider and parity gates.

### Compiled React application (WEB.5C candidate)

Close the legacy launcher and any existing local API first. From the repository root:

```bash
uv sync --locked
(cd frontend && npm ci && npm run build && npm run verify:production)
uv run --locked python -m planforge.api --serve-ui
```

Open http://127.0.0.1:8501 (or the configured PLANFORGE_UI_PORT). One local service serves both the compiled frontend and API; no Vite server required. Missing build fails before starting the owner. Restart after rebuilding. Without --serve-ui the launcher remains API-only for development. Streamlit stays available as fallback until final acceptance, never concurrently on the same journal. See ADR-070 and WEB5_ACCEPTANCE.md; actual provider acceptance pending.
