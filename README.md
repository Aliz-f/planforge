# PlanForge

An agentic software project planning system that converts natural-language ideas into grounded requirements, software architectures and feasible development roadmaps.

**Current status:** Phase 00 foundation merged; Phase 01 core implementation underway. Live provider compatibility passed with Chat Completions; Phase 01.3 implements a bounded native run_plan API (PR #21, offline CI validated); CLI/Markdown rendering and live production acceptance remain pending. Start with [STATUS](docs/STATUS.md).

## Development policy
Use issue-based feature branches and validated PRs. Merge commits only; preserve original commit SHAs in main and retain every development branch. No squash, rebase or automatic deletion. Peer approval optional. See [CONTRIBUTING](CONTRIBUTING.md) and ADR-015 for settings and verification.

## Documentation
- [AGENTS.md](AGENTS.md): required session startup and handover instructions for all coding assistants.
- [Specification](docs/SPECIFICATION.md), [architecture](docs/ARCHITECTURE.md), [contracts](docs/CONTRACTS.md), [decisions](docs/DECISIONS.md).
- [Phase 01 implementation plan](docs/PHASE_01.md): five subphases, scope and acceptance.
- [Roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md), [team workflow](CONTRIBUTING.md).
- [Configuration](docs/CONFIGURATION.md), [verification](docs/VERIFICATION.md), [evaluation](docs/EVALUATION.md), [AI usage](docs/AI_USAGE.md).
- [Development environment](docs/DEVELOPMENT.md): uv dependency policy and commands.
- [Local validation](docs/LOCAL_VALIDATION.md): copy-paste commands and validation gates.

## Setup (uv)
Install uv using https://docs.astral.sh/uv/getting-started/installation/ (Manjaro: `sudo pacman -S uv`). Python 3.12 is selected by .python-version; pyproject.toml restricts the supported minor version. Live tests require University of Oulu campus network or VPN.

    uv --version
    uv python install 3.12
    uv sync --locked
    uv run --locked python -m unittest discover -s tests -v
    uv run --locked python -m compileall -q planforge scripts
    test -f .env || cp .env.example .env
    # Edit .env locally with the course credential; set LEHMUS_API_MODE=chat_completions.
    uv run --locked python -m scripts.smoke_test

The initial sync needs access to package repositories (or a populated uv cache). After syncing, offline tests need no LLM, VPN or credentials. `uv run --locked --offline python -m unittest discover -s tests -v` checks without external network access; orchestration tests use a synthetic loopback HTTP server. The live smoke test must verify text, an actual function invocation and nested native agent delegation. UI, RAG, MCP, memory and Docker are planned, not yet implemented.

Three-person team; no code reused from assignments 2 and 3. Final submission includes code or public repository link, report and agent table. Never commit credentials, student IDs, private course material or reflections. The personal reflection must be written without AI assistance.
