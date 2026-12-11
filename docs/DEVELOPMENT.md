# Development environment — locked Python and web toolchain

> **Current frontend direction (ADR-061, #104):** owner approved the [Figma redesign](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y). [PHASE_04_WEB.md](PHASE_04_WEB.md) is the active migration plan; Streamlit is retired in WEB.5F; historical code remains in retained Git commits. Existing native backend and data contracts remain. WEB.0–5 are integrated on main through PR #117. WEB.5 (#116) adds compiled same-origin serving, browser/security checks, consolidated dashboard and pre-Docker integration corrections. Owner real-provider acceptance and React-only cutover are accepted in PR #117; exact PR and merged-main CI passed. Phase 05 (#12) implementation and automated acceptance passed in PR #119; see [PHASE_05.md](PHASE_05.md).


Canonical sources: pyproject.toml (direct dependencies and supported Python), uv.lock (resolved dependencies), .python-version (Python 3.12). uv creates .venv automatically. Do not commit .venv. CI uses uv 0.13.9; use the same release where practical, or a compatible uv release that accepts the committed lock without changes. Use the same lock on all team machines and CI; Python patch updates within 3.12 are permitted.

## Daily workflow
    uv --version
    uv python install 3.12
    uv sync --locked
    uv run --locked python --version
    uv run --locked python -m unittest discover -s tests -v
    uv run --locked python -m compileall -q planforge scripts

Initial sync requires network/package cache; after sync tests can run with uv run --locked --offline. The provider smoke test is separate and requires VPN and .env. Do not activate environments manually or install project dependencies outside the uv project. If an unrelated Conda/venv is active, uv normally uses the project environment, not that environment. Do not use --active.

## Changing dependencies
    uv add <package>
    uv add --dev <package>
    uv remove <package>
    uv lock --check
    uv sync --locked

These commands are examples for when a real dependency change is needed. Commit pyproject.toml and uv.lock together. Keep validated SDK pin unless new evidence warrants a documented ADR and live compatibility checks. Do not pre-add dependencies before their work items. Accepted native RAG uses stdlib; MCP, OpenAI and HTTPX are intentionally used from the existing SDK-pinned locked dependency graph as recorded in prior ADRs. Preserve these validated versions/import checks; new independent dependencies must be declared via uv. Prefer minimal dependencies. Avoid unrelated upgrades; coordinate lock changes, regenerate from reconciled manifest and re-test if merge conflicts arise. Never hand-edit lock contents. CI must reject a missing/stale lock in steady state.

## Docker build and local deployment (Phase 05)
The root Dockerfile uses Node 22.16.0/npm 10.9.2 and uv 0.13.9 with Python 3.12 on Debian Bookworm slim. Build from the repository root with `docker build --pull -t planforge:local .`. The base image references now pin immutable manifest-index digests observed in successful Docker CI 48681354547; exact pinned build and Compose acceptance passed in CI. Existing npm and uv locks are checked before/after install, compiled frontend and explicit runtime source copied into a nonroot image (10001:10001), and startup uses /opt/venv/bin/python without installs. Never include .env, private data or imported corpus in the image. Use `bash start.sh` for the local Compose workspace or `bash start.sh --demo` after preparing the owner-local verified seed mount. Both print the actual URL after readiness and retain separate named volumes. Do not use a public bind, down --volumes for normal operation, or share runtime secrets. Actual pinned build, Compose, native lifecycle and owner VPN connectivity passed; final exact integration gates remain tracked. See [Phase 05](PHASE_05.md).

## References
- https://docs.astral.sh/uv/concepts/projects/sync/
- https://docs.astral.sh/uv/guides/integration/github/
- https://docs.astral.sh/uv/guides/integration/docker/

## Implemented journal and future dashboard development
Phase 01.7 implements stdlib SQLite, bounded safe native capture and shared managed lifecycle. No dependency change was needed for the journal. Coordinate separate data/execution.sqlite3 (journal) and data/planforge.sqlite3 (project memory) schemas, migrations and retention. Keep both ignored; no real user logs, DB dumps or exports in fixtures. Use outputs/ for generated reports; root journal-*.json and fresh-run.json are ignored. Use synthetic SDK events/messages, temporary SQLite DBs and deterministic clocks in offline tests. Legacy Phase 04 used Streamlit via uv; custom replacement uses uv for Python and npm lock for frontend. Phase 05 mount both DBs and exclude logs/credentials from image. See PHASE_01_7.md/PHASE_04.md. Test native middleware/usage capability in locked SDK before claiming support; no unsupported raw transport dumps or hidden reasoning.

For report-ready repository hygiene and explicit verified historical branch cleanup, see BRANCH_HISTORY.md. Current evidence and handover are in VERIFICATION.md and STATUS.md; historical snapshots linked there are immutable.

## Historical Streamlit shell (Phase 04.1; retired)

The only new direct dependency is Streamlit, pinned via uv add --no-sync --bounds exact streamlit. The resolved version is 1.68.0; the existing locked package versions were retained. Since local DNS was unavailable to the assistant, the lock was generated by isolated read-only GitHub Actions run 48523287556; its generated files were retrieved and committed unchanged, and the temporary resolver workflow was removed before the feature PR. No manual lock edits. Those launcher/AppTest instructions apply only to the retained historical source. Current shared worker/native loopback tests remain in ordinary offline unittest discovery; React/Chromium replaces AppTest. Do not add a separate UI dependency manifest, create a manager per rerun or introduce a second agent runtime.

## WEB migration toolchain

WEB.0 changes no dependencies. WEB.1 added pinned FastAPI/Uvicorn via uv with generated pyproject.toml + uv.lock; SDK versions preserved. WEB.2 choose supported Node LTS and npm versions, commit frontend/package.json and generated package-lock.json together; npm ci, typecheck, unit tests and build. No hand-edited locks, duplicate Python requirements file or committed frontend build assets. The generated API schema is explicitly versioned in docs/openapi.json. Add frontend CI in WEB.2. WEB.5F removed legacy Streamlit via pinned uv after parity and replacement tests; imports/compile checks updated. Existing Python CI and CLI remain throughout. Phase 05 build frontend in Node stage, copy built assets into locked Python runtime; localhost and both persisted DBs. See PHASE_04_WEB.md.

## WEB.1 local API launch
`uv sync --locked` then `uv run --locked python -m planforge.api`. The local API binds the existing configured port at 127.0.0.1. Do not share the journal with another owner. OpenAPI JSON is `/api/v1/openapi.json`; run `uv run --locked --offline python -m unittest discover -s tests -p test_web_api.py -v` for targeted HTTP tests. No new environment variable, no public bind or frontend asset serving yet.

Pre-WEB.2: see [audit](PRE_WEB2_AUDIT.md). Run full locked offline tests, compile checks and `uv run --locked --offline python -m scripts.export_web_openapi --check`; regenerate via the script when changing the API. Dev proxy must validate original browser Host/Origin before controlled upstream rewrite; forward CSRF unchanged, no wildcard CORS or remote target.

### WEB.2D local developer transport

See [frontend README](../frontend/README.md) and [transport handover](WEB2_TRANSPORT.md). Node 22.16.0/npm 10.9.2, npm ci, generated frontend API snapshot equality (`npm run verify:api`), tests and separate production/preview builds. Vite is loopback-only strict port 5173; forward allowlisted local API requests after validating original Host/Origin; use the existing PLANFORGE_UI_PORT setting in both shells (default 8501), not a new target URL or public bind. `uv run --locked --offline python -m scripts.test_web_frontend_transport` exercises actual Vite and Uvicorn using temporary stores and an offline runner. Do not run simultaneously with an existing dev server on port 5173. No new dependency; production static/CSP and browser acceptance remain WEB.5.

### WEB.2E Workspace regression

The existing `uv run --locked --offline python -m scripts.test_web_frontend_transport` now also exercises actual headless Chromium after the HTTP test, using Chrome DevTools Protocol and temporary profile/stores. Requires installed `google-chrome` (or `CHROME_BIN` for a compatible executable in local tests); CI verifies Chrome version. Only temporary local service/port 5173, no production data, provider or browser storage. Node tests use the locked environment; no additional package. See [workspace handover](WEB2_WORKSPACE.md).

### WEB.3 browser regression

The existing `uv run --locked --offline python -m scripts.test_web_frontend_transport` also exercises all eight execution routes, exact terminal download bytes and linked retry/clarification/cancel. The temporary synthetic runner emits an explicitly test-only captured fixture for graph, role, tool, source and artifact evidence; it never invokes a provider. Native behavior remains covered by the existing Python suite; owner live parity remains WEB.5. No new packages or lock changes.

### WEB.4 native loopback browser regression

`uv run --locked --offline python -m scripts.test_web_frontend_transport` now runs the existing offline runner transport/browser suite and then two real Chromium sessions against actual native SDK agents and MCP stdio with the existing synthetic loopback gateway from tests/test_orchestration.py. Uses fresh temporary stores; first native plan with Critic/save revision 1, server restart, read-only historical result, additive fresh plan/save revision 2 and prior full snapshot equality. JSON download equals exact live PlanResult, CSV/Markdown explicit download, all seven views; no real provider/private DB. Existing Chrome requirement, no new dependency. Full owner live acceptance remains WEB.5.

WEB.5C candidate: use the explicit `--serve-ui` launcher flag after `npm ci`, `npm run build`, `npm run verify:production` in frontend/. No new settings; the existing port and single-owner restrictions apply. Targeted HTTP tests: `uv run --locked --offline python -m unittest discover -s tests -p test_web_frontend.py -v`. Full compiled browser tests: `uv run --locked --offline python -m scripts.test_web_frontend_transport --compiled`. Default API-only + Vite workflow unchanged. ADR-070 describes CSP and snapshot limits.


### Real owner-local demo seed

See [DEMO_SAMPLES.md](DEMO_SAMPLES.md) for the owner-authorized fixed five-project generation command, isolated review exports, and offline seed installer. Phase 05 initializes only a fresh dedicated demo volume from the independently pinned reviewed seed; owner initialization and recreation passed. The generation script remains owner-only, not an application startup or image build step. Do not regenerate or distribute the private seed.

## WEB.5F dependency removal

The approved cutover used pinned uv 0.13.9 in read-only CI [48674855801](https://github.com/Aliz-f/planforge/actions/runs/48674855801), `uv remove --no-sync streamlit`, `uv lock --check`, `uv sync --locked`. The resolver verified the new package/version set is a subset of the previous graph; Streamlit and nine transitive packages removed, no upgrades. Generated manifest blob ae3d17bbcf5985ecf3c08c983cbf9cad418b4817 and lock bb2c02e19877d1d61469cb48a74187740415f51b verified against the committed Git blobs; temporary workflow removed. Compile only planforge and scripts; shared inspection/workspace/project tests retained, AppTest removed, React browser E2E unchanged. See [WEB5_ACCEPTANCE.md](WEB5_ACCEPTANCE.md).
