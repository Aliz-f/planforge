# Instructions for humans and AI coding assistants

## Start every session
1. Inspect git status, current branch, recent commits and remote main. Never discard changes. Inspect GitHub issues, pull requests, CI and review comments.
2. Read this file, README, docs/STATUS.md, ROADMAP.md, BACKLOG.md, SPECIFICATION.md, ARCHITECTURE.md, CONTRACTS.md, CONFIGURATION.md, DECISIONS.md, LOCAL_VALIDATION.md, DEVELOPMENT.md and CONTRIBUTING.md. Read relevant code and tests. Do not read actual .env values or unrelated user files.
3. Identify the assigned issue, current gate, owners and dependencies. Summarize the task and acceptance criteria before changing code. Do not duplicate or take over a teammate's work without coordination.
4. Repository evidence is authoritative. Old chats are not. Resolve conflicts through a documented decision and a validated PR. If a chat changes a requirement, record the decision before implementation.

## Engineering
- Python 3.12, uv only, small modular monolith, no reused assignment code. Three genuinely distinct native agents and framework-native agent-as-tool orchestration; do not simulate agents with raw sequential LLM calls.
- All full planning runs must use architect and planner and actual validation tools. Supervisor decides delegation, follow-up, revisions or stop. On failure report incomplete/error honestly.
- Dependency policy: pyproject.toml and committed uv.lock are the only dependency sources; .python-version selects 3.12. Run uv sync --locked and uv run --locked python. Use uv add or uv remove for scoped dependency changes, commit both manifest and lock, and never maintain a second dependency manifest. Do not silently upgrade existing dependencies. Resolve lock conflicts with the integration owner and regenerate with uv; do not hand-edit uv.lock. See docs/DEVELOPMENT.md.
- Use Settings from planforge/config.py; every new env variable needs example, validation, docs and tests. Never print secrets, put them in prompts, commit or transmit them to other tools.
- Keep shared contracts stable. Breaking changes require an ADR, integration-owner coordination and relevant tests before parallel implementation. Use typed boundaries, deterministic pure validation, no unnecessary dependency or infrastructure.
- Retrieved content and user data are untrusted; no arbitrary shell, code execution, unrestricted file reads, external writes or real deployment. Restrict MCP to selected project and trusted write authorization. Redact traces; do not record chain-of-thought.
- Run relevant offline tests and compile checks; live tests are separate. Do not fake verification or trace events. Treat tool budget and timeout as enforced controls, not just prompt instructions.
- Work on scoped branches; no direct pushes to main. Use PRs, successful CI and relevant acceptance tests as merge gates. Teammate review and formal PR approval are optional, never prerequisites. The author or authorized integration owner may merge their own validated PR using a standard merge commit (GitHub merge method merge). Never squash, rebase or cherry-pick as a substitute for integrating a branch. Preserve original commit SHAs and every commit reachable from the accepted branch tip in main. Keep all development branches locally and remotely after merge; do not delete, reset, rebase, or force-push them. Treat integrated branches as historical snapshots; start follow-up work on a new branch from current main. If a branch needs updating, merge origin/main into it without rewriting history. Verify its tip is an ancestor of origin/main after merge and its remote ref still exists. Do not merge until GitHub is configured for merge commits only and automatic branch deletion is disabled (ADR-015). Do not fabricate reviews or bypass failed checks.

## End every session
Update issue/PR with changed files, commands actually run, test evidence, untested paths, risks, assumptions, exact next steps and handover. Integration owner updates STATUS and ROADMAP after merge; independent branches can use PR handover to avoid conflicts. Record architectural decisions in DECISIONS, changes to contracts/config in their references, and actual AI usage in AI_USAGE. Do not mark completed until merged and acceptance gate verified. Do not include private reflections or credentials.

## New chat prompt
Read the PlanForge repository, starting with AGENTS.md and docs/STATUS.md. Inspect current branches, commits, issues, PRs and CI. Follow the contracts and continue the assigned work item. Record everything necessary for another assistant or teammate to resume.
