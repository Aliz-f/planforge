# Team workflow

Three developers: A (Alireza, core/integration/01.7), B (proposed RAG/UI), C (proposed journal storage coordination/memory/MCP/Docker). Confirm B/C handles and roles privately; do not put student IDs in the repo. Coordinate work through issues and shared contracts. Peer review is welcome but entirely optional.

## GitHub Flow
Main is the permanent integration branch. Use one scoped branch per work item and retain every completed branch as a historical snapshot, locally and remotely. Do not continue work on a merged branch; create a fresh branch from current main. Branch from up-to-date main, e.g. feat/p01-native-agents, feat/p02-rag, feat/p03-memory-mcp, fix/p01-timeout, docs/p07-report-guide. Add issue numbers when known. Coordinate changes to shared contracts and requirements first.

    git switch main
    git pull --ff-only origin main
    git switch -c feat/p02-rag
    # edit only scoped files, run tests
    git add <specific-files>
    git commit -m "feat(rag): add indexed knowledge retrieval"
    git push -u origin feat/p02-rag
    gh pr create --base main --fill

Conventional Commit prefixes: feat, fix, docs, test, refactor, chore, ci. PR states scope, issue, acceptance criteria, test outcomes, AI use, changes to config/contracts, risks, handover. Draft PRs for unfinished work. CI must pass and relevant acceptance tests must be documented. Address known blocking defects; the author or authorized integration owner may merge the validated PR with a standard merge commit without waiting for teammate review or approval. Keep the source branch. Squash merging and rebase merging are prohibited. No rebases, force pushes, history rewrites, resets of published branch tips, branch deletions, or cherry-pick substitutes for integration. Merge origin/main into the feature branch when synchronization or conflict resolution is needed, then rerun CI. Never fake approval or bypass a failed check.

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

Both verification commands must return success; the exact accepted branch head (and all ancestors) must be reachable from main, and the remote branch must still exist. Preserve the local branch as well. If a branch was not previously checked out locally, its remote ref is sufficient; do not create unnecessary local branches. Never use --delete-branch. Record the PR, accepted source SHA, merge SHA, and ancestry verification in the handover. New work always branches from latest main.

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
- Verify CI and relevant acceptance evidence, merge with a standard merge commit without mandatory peer approval, confirm exact branch ancestry in main and retained branch, then update status. Distinguish proposed evaluation targets from measured results.

## Expanded roadmap coordination
Phase 01.7 #51–54 precedes integrated RAG. A owns core hooks and controls; coordinate journal schema with C before separate project storage; B can curate sources and design UI independently only with explicit coordination. UI consumes shared run manager and journal, not duplicate agent logic. Plan docs are approved targets, not proof of implementation. Every feature PR verifies redaction, bounds, observable evidence and affected UI/storage contracts; do not copy previous assignment code.
