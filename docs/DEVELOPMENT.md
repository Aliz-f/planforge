# Development environment — uv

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

These commands are examples for when a real dependency change is needed. Commit pyproject.toml and uv.lock together. Keep validated SDK pin unless new evidence warrants a documented ADR and live compatibility checks. Do not pre-add dependencies before their work items. Accepted native RAG uses stdlib; MCP, OpenAI and HTTPX are intentionally used from the existing SDK-pinned locked dependency graph as recorded in prior ADRs. Preserve these validated versions/import checks; new independent dependencies (including Streamlit for #11) must be declared via uv. Prefer minimal dependencies. Avoid unrelated upgrades; coordinate lock changes, regenerate from reconciled manifest and re-test if merge conflicts arise. Never hand-edit lock contents. CI must reject a missing/stale lock in steady state.

## Future Docker
Use a pinned uv image/binary with Python 3.12, copy pyproject.toml and uv.lock before source for layer caching, uv sync --locked --no-dev, run application via uv or the managed interpreter. Keep .env out of images/build context. Mount data volume, do not install dependencies on every startup, and run in the locked environment. No second dependency manifest.

## References
- https://docs.astral.sh/uv/concepts/projects/sync/
- https://docs.astral.sh/uv/guides/integration/github/
- https://docs.astral.sh/uv/guides/integration/docker/

## Implemented journal and future dashboard development
Phase 01.7 implements stdlib SQLite, bounded safe native capture and shared managed lifecycle. No dependency change was needed for the journal. Coordinate separate data/execution.sqlite3 (journal) and data/planforge.sqlite3 (project memory) schemas, migrations and retention. Keep both ignored; no real user logs, DB dumps or exports in fixtures. Use outputs/ for generated reports; root journal-*.json and fresh-run.json are ignored. Use synthetic SDK events/messages, temporary SQLite DBs and deterministic clocks in offline tests. Phase 04 add actual Streamlit dependency via uv only with implemented UI; Phase 05 mount both DBs and exclude logs/credentials from image. See PHASE_01_7.md/PHASE_04.md. Test native middleware/usage capability in locked SDK before claiming support; no unsupported raw transport dumps or hidden reasoning.

For report-ready repository hygiene and explicit verified historical branch cleanup, see BRANCH_HISTORY.md. Current evidence and handover are in VERIFICATION.md and STATUS.md; historical snapshots linked there are immutable.
