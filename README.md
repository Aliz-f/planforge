# PlanForge

An agentic software project planning system that converts natural-language ideas into grounded requirements, software architectures and feasible development roadmaps.

**Current status:** Phase 00 foundation merged; Phase 01 core implementation underway. Live provider compatibility passed with Chat Completions; Phase 01.4 exposes the bounded native planning workflow through a CLI with deterministic Markdown/JSON output; Phase 01.5's corrected typed-tool workflow passed its first complete live sample (29/30 h, three native agents and three successful tool calls, 28.112 s). See STATUS and VERIFICATION; separate smoke and broader scenario checks remain open. Start with [STATUS](docs/STATUS.md).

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

## Run the planner
Connect to campus/VPN with your local .env configured. The sample flag runs the actual native workflow, not a canned response.

    uv run --locked python -m planforge.cli --sample
    uv run --locked python -m planforge.cli --request "Plan a Python task manager with login and CRUD" --capacity-hours 30

For an explicit new file export:

    mkdir -p outputs
    uv run --locked python -m planforge.cli --sample --format json --output outputs/task-manager.json

JSON includes the rendered Markdown and observed trace. Exit codes: 0 complete, 2 incomplete/infeasible or invalid CLI usage, 1 execution/export error, 130 interrupted. Existing files are never overwritten by --output. Choose a new filename per run. See [sample requests](examples/README.md) and [LOCAL_VALIDATION](docs/LOCAL_VALIDATION.md). Full live acceptance is Phase 01.5; no RAG or persistence yet. Do not include secrets in request arguments or commit generated outputs.

Three-person team; no code reused from assignments 2 and 3. Final submission includes code or public repository link, report and agent table. Never commit credentials, student IDs, private course material or reflections. The personal reflection must be written without AI assistance.
