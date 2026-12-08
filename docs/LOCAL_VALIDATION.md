# Local validation and approvals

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

Edit .env locally (never share key) and connect to university network/VPN.

    uv run --locked python -m scripts.smoke_test

Expected three PASS lines: text generation, native function call and result, native agent-as-tool delegation. Report sanitized output, Python and uv versions; if fail, do not approve compatibility. Check VPN, config, model and framework install. Do not print env or raw provider headers. The smoke probe is not the final multi-agent app.

## Review and merge
Use GitHub PR page or gh pr checks <number> and gh pr view <number>. A teammate reviews diff and contracts, then gh pr review <number> --approve (not author). Owner merges only after CI passes and review: gh pr merge <number> --squash --delete-branch. Provider gate can remain open if foundation reviewed; no core live claim until smoke passes. Switch main and pull --ff-only after merge.

## Later phases
Use uv commands and the committed lockfile for every validation. Every PR lists exact offline commands and expected output, plus any live command requiring VPN. Integration PR must include sample run, actual traces, limits, and negative cases. Docker validation must include fresh build, localhost port, restart and persistence checks. Do not fabricate verification.
