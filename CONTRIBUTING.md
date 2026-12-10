# Team workflow

Three developers: A (Alireza, core/integration/01.7), B (proposed RAG/UI), C (proposed journal storage coordination/memory/MCP/Docker). As confirmed 2026-12-09, Alireza implements all unclaimed work unless a teammate joins and ownership is explicitly delegated. Confirm B/C handles and roles privately; do not put student IDs in the repo. Coordinate work through issues and shared contracts. Peer review is welcome but entirely optional.

## GitHub Flow
Main is the permanent integration branch. Use one scoped branch per work item and retain each source branch until its validated integration and ancestry are verified. Explicit owner-authorized pruning of fully integrated historical remote refs is permitted under ADR-047; preserve commit and PR evidence. Do not continue work on a merged branch; create a fresh branch from current main. Branch from up-to-date main, e.g. feat/p01-native-agents, feat/p02-rag, feat/p03-memory-mcp, fix/p01-timeout, docs/p07-report-guide. Add issue numbers when known. Coordinate changes to shared contracts and requirements first.

    git switch main
    git pull --ff-only origin main
    git switch -c feat/p02-rag
    # edit only scoped files, run tests
    git add <specific-files>
    git commit -m "feat(rag): add indexed knowledge retrieval"
    git push -u origin feat/p02-rag
    gh pr create --base main --fill

Conventional Commit prefixes: feat, fix, docs, test, refactor, chore, ci. PR states scope, issue, acceptance criteria, test outcomes, AI use, changes to config/contracts, risks, handover. Draft PRs for unfinished work. CI must pass and relevant acceptance tests must be documented. Address known blocking defects; the author or authorized integration owner may merge the validated PR with a standard merge commit without waiting for teammate review or approval. Keep the source branch through verification. Squash merging and rebase merging are prohibited. No rebases, commit force pushes, history rewrites, resets of published branch tips, or cherry-pick substitutes for integration. Only explicitly verified historical-ref deletion is allowed (ADR-047). Merge origin/main into the feature branch when synchronization or conflict resolution is needed, then rerun CI. Never fake approval or bypass a failed check.

Owner invites teammates in Settings > Collaborators. No mandatory reviewers, required approving-review count, code-owner approval, or review-request gate. If main protection is added later, use PR/CI requirements only (zero required approvals); do not require a separate reviewer. The initial README is the bootstrap exception.

## History-preserving merge and repository settings

GitHub settings must allow merge commits, disable squash and rebase merging, and disable automatic branch deletion. The repository owner may apply the settings once:

    gh repo edit Aliz-f/planforge --enable-merge-commit=true --enable-squash-merge=false --enable-rebase-merge=false --delete-branch-on-merge=false

Verify before merging:

    gh api repos/Aliz-f/planforge --jq '{allow_merge_commit,allow_squash_merge,allow_rebase_merge,delete_branch_on_merge}'

Expected: true, false, false, false respectively. If not, stop and correct settings; do not bypass by using a different merge method.

For a validated PR, replace 2 with the actual PR number:

    gh pr checks 2
    branch=$(gh pr view 2 --json headRefName --jq .headRefName)
    head=$(gh pr view 2 --json headRefOid --jq .headRefOid)
    gh pr merge 2 --merge --match-head-commit "$head"
    git fetch origin
    git merge-base --is-ancestor "$head" origin/main
    git ls-remote --exit-code --heads origin "refs/heads/$branch"
    git switch main
    git pull --ff-only origin main

Both verification commands must return success. Record the PR, exact accepted source SHA, merge SHA and ancestry verification before any cleanup. Do not use --delete-branch at merge time. A separately authorized cleanup may delete a remote ref only after checking its current tip, merge ancestry and open work; no local branch deletion is automated. See [BRANCH_HISTORY](docs/BRANCH_HISTORY.md). New work always branches from latest main.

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
- Verify CI and relevant acceptance evidence, merge with a standard merge commit without mandatory peer approval, confirm exact branch ancestry in main and record the source ref, then update status. Distinguish proposed evaluation targets from measured results.

## Expanded roadmap coordination
Phases 01.7 #51–54 and 02 #6/#7/#85 accepted; pre-Phase 03 audit #88 and Phase 03 #8–10 accepted. Resolve #97 pre-UI audit before starting #11; use accepted separate project/journal stores and scoped MCP contracts. B can curate sources and design UI independently only with explicit coordination. UI consumes shared run manager and journal, not duplicate agent logic. Plan docs are approved targets, not proof of implementation. Every feature PR verifies redaction, bounds, observable evidence and affected UI/storage contracts; do not copy previous assignment code.

## Current frontend migration
Owner approved Figma redesign (#104, ADR-061). Start each WEB stage from passing current main; preserve rejected #103 source without merging. Python remains uv-only; JS uses npm ci and committed generated package-lock.json once WEB.2 starts. See PHASE_04_WEB.md and WEB_API.md for stage gates. No legacy deletion or claim of UI acceptance until replacement functional parity and owner evidence; CLI and native backend remain stable.

The historical pre-WEB.2 audit #108/#109 is accepted. Before Phase 05, verify final WEB.5 owner acceptance, legacy retirement and exact PR/main CI; see [pre-Docker audit](docs/PRE_DOCKER_AUDIT.md). See [audit](docs/PRE_WEB2_AUDIT.md). Preserve original history and native save authority.
