# PlanForge

A local agentic software project planning system. It turns a natural-language request and explicit effort capacity into requirements, an architecture comparison, a dependency-aware development roadmap and a reviewed or explicitly incomplete result.

**Current milestone:** Phases 00–04 functionally accepted; WEB.0–5 are integrated on main through PR #117. WEB.5 (#116) adds compiled same-origin serving, browser/security checks, consolidated dashboard and pre-Docker integration corrections. Owner real-provider acceptance and React-only cutover are accepted in PR #117; exact PR and merged-main CI passed. Phase 05 (#12) is in development on draft PR #119; main remains at the accepted Phase 04 baseline. See [Phase 05 plan](docs/PHASE_05.md). Pinned-image, Compose, actual demo initialization/reopen, offline native container lifecycle and owner VPN connectivity passed on the feature branch. Final audit, exact CI and owner history readback precede integration. See [current status](docs/STATUS.md), [verification](docs/VERIFICATION.md), [pre-Docker audit](docs/PRE_DOCKER_AUDIT.md) and [WEB.5 acceptance](docs/WEB5_ACCEPTANCE.md).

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

## Interactive application (React + FastAPI)

The approved local frontend replaces Streamlit. The earlier implementation remains available in retained Git history, not in this checkout. The CLI and both SQLite stores remain supported without data migration. Run one manager at a time against the same journal.

### Custom web API (WEB.1)

The approved local web transport is integrated. Run `uv sync --locked` and `uv run --locked python -m planforge.api` (loopback configured port). `/health` and `/api/v1/openapi.json` expose readiness and the versioned schema. See [WEB_API](docs/WEB_API.md) for trusted local write protocol. The production React frontend uses the same API.

**WEB.2 frontend foundation (accepted):** #110 / PR #111, [Workspace handover](docs/WEB2_WORKSPACE.md). Real project library, creation, history, settings and explicit planning admission now consume the typed local API. Offline Chromium exercised actual local Vite/FastAPI and temporary stores; Execution Studio is accepted in WEB.3 #112/#113 and Project Roadmap is accepted in WEB.4 #114/#115, owner live/browser evidence and integration accepted in WEB.5. The dev-only preview is synthetic. See PR CI for exact-head and integration evidence.

**WEB.3 Execution Studio:** [implementation handover](docs/WEB3_EXECUTION.md). Eight real evidence views and explicit live controls accepted in PR #113 with exact PR/main CI. No new backend authority, provider call from browser or dependency.

**WEB.4 Project Roadmap:** [implementation handover](docs/WEB4_ROADMAP.md). Seven real plan/revision views and exact native receipt save accepted in PR #115. Exact PR and merged-main CI passed (47 frontend and 478 Python tests, actual Chromium/native loopback agent/MCP save and restart). Owner live and compiled serving/security verified in WEB.5.

**WEB.5:** [#116](https://github.com/Aliz-f/planforge/issues/116) — [acceptance and cutover plan](docs/WEB5_ACCEPTANCE.md). The owner real-provider and parity evidence passed; legacy presentation code has been removed. Exact PR and merged-main CI passed.

### Run the compiled React application

Close any existing local API or CLI manager using the same journal first. From the repository root:

```bash
uv sync --locked
(cd frontend && npm ci && npm run build && npm run verify:production)
uv run --locked python -m planforge.api --serve-ui
```

Open http://127.0.0.1:8501 (or the configured PLANFORGE_UI_PORT). One local service serves both the compiled frontend and API; no Vite server required. Missing build fails before starting the owner. Restart after rebuilding. Without --serve-ui the launcher remains API-only for development. Do not run two managers on the same journal. See ADR-070, ADR-080 and WEB5_ACCEPTANCE.md for owner acceptance and the cutover evidence.

To inspect the real five-project demo seed without new model calls, use the owner-reviewed local seed installer described in [DEMO_SAMPLES.md](docs/DEMO_SAMPLES.md). Generated seed files are not tracked or automatically distributed yet; Docker and release redistribution are Phase 05 tasks.

### Docker Compose (Phase 05 candidate; branch only until accepted)

Requires Docker Engine 28+ (older releases have localhost publication caveats) and Compose v2 with --wait support. Use a trusted local machine and a dedicated Compose project; do not attach untrusted containers to its network. From the Phase 05 feature branch:

```bash
bash start.sh
# After successful readiness: Open in your browser: http://127.0.0.1:8501
# The launcher prints the actual published port, including custom .env settings.
docker compose -p planforge -f compose.yml stop
# Or remove the containers/network while preserving the named data volume:
docker compose -p planforge -f compose.yml down
```

No API key or VPN is needed for startup, project creation or historical inspection. For live planning, set the existing LEHMUS_API_KEY in your private local .env (or export it in your shell) and use campus/VPN with working container DNS/TLS. Compose reads only the allowlisted existing settings from shell/.env; both database paths and curated corpus path are fixed within the container. Host port and internal port are the same, only 127.0.0.1 is published. Do not share rendered Compose config, docker inspect output or environment: runtime keys may be visible to local Docker administrators. No public/multi-user service. The named data volume retains both databases and the stable manager lease; never use down --volumes for normal operation. Existing native data is not automatically imported. For the owner-local demo, prepare the verified seed mount as described in [DEMO_SAMPLES.md](docs/DEMO_SAMPLES.md), then run `bash start.sh --demo`. For a persistent demo mount setting, add PLANFORGE_DEMO_SEED=/absolute/path/to/your/private/readable/seed-copy to your local .env (deployment-only setting, not an application Settings key). Both launch modes leave containers running in the background and print the browser URL in the invoking terminal after readiness, without a separate logs command. Use `--no-build` only if you intend to reuse the existing image. The launcher uses fixed project names planforge and planforge-demo; existing differently named deployments must be managed explicitly to avoid port or volume confusion. Raw Compose commands remain supported. Current acceptance evidence and limitations are in [Phase 05](docs/PHASE_05.md).
