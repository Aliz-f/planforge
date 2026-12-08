# Team workflow

Three developers: A (Alireza, core/integration), B (proposed RAG/UI), C (proposed memory/MCP/Docker). Confirm B/C handles and roles privately; do not put student IDs in the repo. Coordinate work through issues and shared contracts. Peer review is welcome but entirely optional.

## GitHub Flow
Only permanent branch is main. One issue and one short-lived branch per work item. Branch from up-to-date main, e.g. feat/p01-native-agents, feat/p02-rag, feat/p03-memory-mcp, fix/p01-timeout, docs/p07-report-guide. Add issue numbers when known. Coordinate changes to shared contracts and requirements first.

    git switch main
    git pull --ff-only origin main
    git switch -c feat/p02-rag
    # edit only scoped files, run tests
    git add <specific-files>
    git commit -m "feat(rag): add indexed knowledge retrieval"
    git push -u origin feat/p02-rag
    gh pr create --base main --fill

Conventional Commit prefixes: feat, fix, docs, test, refactor, chore, ci. PR states scope, issue, acceptance criteria, test outcomes, AI use, changes to config/contracts, risks, handover. Draft PRs for unfinished work. CI must pass and relevant acceptance tests must be documented. Address known blocking defects; the author or authorized integration owner may squash merge and delete the branch without waiting for any teammate review or approval. No force pushes to main. Rebase only your own unshared feature branch; use --force-with-lease only on that branch after coordination. Never fake approval or bypass a failed check.

Owner invites teammates in Settings > Collaborators. No mandatory reviewers, required approving-review count, code-owner approval, or review-request gate. If main protection is added later, use PR/CI requirements only (zero required approvals); do not require a separate reviewer. The initial README is the bootstrap exception.

## Dependency and test workflow

Use uv (not manual virtualenv activation or pip). From repo root:
    
    uv python install 3.12
    uv sync --locked
    uv lock --check
    uv run --locked python -m unittest discover -s tests -v
    uv run --locked python -m compileall -q planforge scripts

Use uv add for new runtime dependencies and uv add --dev for development-only dependencies. Commit pyproject.toml and uv.lock together. Coordinate dependency edits to avoid conflicting locks. No broad upgrades without a documented decision and validation. See docs/DEVELOPMENT.md.

## Definition of done
- Meets issue acceptance criteria, uv lock check and offline tests pass, actual live evidence when relevant.
- Document changed contracts, config and decisions; no secrets, unsafe tools or unbounded loops.
- Trace real observed calls, no fabricated results. Integrated milestone runs from clean checkout.
- Verify CI and relevant acceptance evidence, squash merge without mandatory peer approval, then update status. Distinguish proposed evaluation targets from measured results.
