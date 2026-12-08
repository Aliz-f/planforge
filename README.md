# PlanForge

An agentic software project planning system that converts natural-language ideas into grounded requirements, software architectures and feasible development roadmaps.

**Current status:** Phase 00 foundation under review. The live provider and three-agent workflow are not yet validated. Start with [STATUS](docs/STATUS.md).

## Documentation
- [AGENTS.md](AGENTS.md): required session startup and handover instructions for all coding assistants.
- [Specification](docs/SPECIFICATION.md), [architecture](docs/ARCHITECTURE.md), [contracts](docs/CONTRACTS.md), [decisions](docs/DECISIONS.md).
- [Roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md), [team workflow](CONTRIBUTING.md).
- [Configuration](docs/CONFIGURATION.md), [verification](docs/VERIFICATION.md), [evaluation](docs/EVALUATION.md), [AI usage](docs/AI_USAGE.md).
- [Local validation](docs/LOCAL_VALIDATION.md): copy-paste commands and approval gates.

## Setup
Python 3.12 recommended. Live tests require University of Oulu campus network or VPN.

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    cp .env.example .env
    # Edit .env locally with the course credential.
    python -m unittest discover -s tests -v
    python -m scripts.smoke_test

The offline tests require no network or credentials. The live smoke test must verify text, an actual function invocation and nested native agent delegation. UI, RAG, MCP, memory and Docker are planned, not implemented in Phase 00.

Three-person team; no code reused from assignments 2 and 3. Final submission includes code or public repository link, report and agent table. Never commit credentials, student IDs, private course material or reflections. The personal reflection must be written without AI assistance.
