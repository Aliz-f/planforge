# Local validation and merging

## Phase 00 (first PR)
From existing clean clone or clone repository first:

    gh repo clone Aliz-f/planforge
    cd planforge
    git fetch origin
    git switch --track origin/docs/p00-foundation

If already checked out, use git switch docs/p00-foundation and git pull --ff-only. Do not overwrite local edits.

    uv --version
    uv python install 3.12
    uv lock --check
    uv sync --locked
    uv run --locked python --version
    uv run --locked python -m unittest discover -s tests -v
    uv run --locked python -m compileall -q planforge scripts
    test -f .env || cp .env.example .env
    git check-ignore .env

Edit .env locally (never share key), set LEHMUS_API_MODE=chat_completions (validated default, see ADR-013), and connect to university network/VPN. The diagnostic comparison already passed all native stages for Chat Completions on 2026-12-08; use the normal smoke below to verify the selected configuration.

    uv run --locked python -m scripts.smoke_test

If native function calling fails after text succeeds, run this single comparison (synthetic requests, no secrets or raw response text printed):

    uv run --locked python -m scripts.smoke_test --diagnose

It probes tool selection and delivery of a locally generated token using raw requests, then checks the native framework's text, local function and nested agent-as-tool callbacks on each API. Raw Responses replay is diagnostic only and may differ from the SDK's conversation protocol. Look for SUMMARY and Validated native modes. A raw-only pass does not satisfy the course gate. If one native mode passes, set LEHMUS_API_MODE to that value in .env and run the normal smoke test again. Do not select a mode or model based only on text success. Report only the sanitized diagnostic output (never .env or curl authorization headers).

Expected three PASS lines: text generation, native function call and result, native agent-as-tool delegation. Report sanitized output, Python and uv versions; if fail, do not approve compatibility. Check VPN, config, model and framework install. Do not print env or raw provider headers. The smoke probe is not the final multi-agent app.

## Validate and merge
Use GitHub PR page or gh pr checks <number> and gh pr view <number>. Inspect the diff, confirm relevant acceptance evidence and successful CI. No teammate review or formal PR approval is required. The author or authorized integration owner may merge only with standard merge commits and retained branches (ADR-015). First verify repository settings in CONTRIBUTING.md; do not merge until merge commits are enabled, squash/rebase disabled and automatic branch deletion disabled. For PR #2:

    gh pr checks 2
    head=$(gh pr view 2 --json headRefOid --jq .headRefOid)
    gh pr merge 2 --merge --match-head-commit "$head"
    git fetch origin
    git merge-base --is-ancestor "$head" origin/main
    git ls-remote --exit-code --heads origin refs/heads/docs/p00-foundation

Both checks must succeed. Retain local and remote branches; never delete or rewrite the accepted branch. See CONTRIBUTING.md for general commands. Provider feasibility passed in diagnostics; production core live claim still requires its own live acceptance tests. Switch main and pull --ff-only after merge.

## Later phases
Use uv commands and the committed lockfile for every validation. Every PR lists exact offline commands and expected output, plus any live command requiring VPN. Integration PR must include sample run, actual traces, limits, and negative cases. Docker validation must include fresh build, localhost port, restart and persistence checks. Do not fabricate verification.
