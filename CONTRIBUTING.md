# Contributing to PlanForge

## Workflow

Read the [main README](README.md), [technical guides](docs/README.md) and [backend guide](planforge/README.md) before changing contracts. Coordinate ownership and scope in GitHub issues. Inspect current status, branch, remote main, open PRs and CI before editing. Preserve existing changes and never read private credentials or unrelated data.

~~~bash
git switch main
git pull --ff-only origin main
git switch -c feat/descriptive-name
# Edit scoped files and run relevant tests
git add <specific-files>
git commit -m "feat: describe the change"
git push -u origin feat/descriptive-name
gh pr create --base main --fill
~~~

Use descriptive branch names rather than internal milestone numbers. PRs state actual changes, relevant tests and results, limitations, AI assistance and handover. Review is welcome but not mandatory. All relevant checks must pass. Integrate with a standard merge commit, retain source and verify exact parents/ancestry/tree and main CI. Do not direct-push main, force-push, squash or rebase. Never delete branches automatically. Explicit historical cleanup is separately controlled; see [branch history](docs/BRANCH_HISTORY.md).

## Dependency policy

Python 3.12, uv only. pyproject.toml and uv.lock are the authoritative Python dependency manifests. Use uv add/remove for intentional changes and commit manifest and lock together; never hand edit the lock. The frontend uses package.json/package-lock.json and npm ci. Do not silently upgrade existing dependencies. Docker pins image digests. Shared schemas and config must be changed intentionally with tests and regenerated contracts.

## Verification

~~~bash
uv sync --locked
uv lock --check
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
uv run --locked --offline python -m scripts.audit_repository
uv run --locked --offline python -m scripts.export_web_openapi --check
(cd frontend && npm ci && npm run verify:api && npm test && npm run typecheck && npm run build && npm run verify:production)
~~~

Live checks are separate and require valid provider access; do not fake traces or report planned metrics as measured. See [tests](tests/README.md), [security](docs/SECURITY.md) and [evaluation](docs/EVALUATION.md).

## Documentation and release

Use plain-language component guides and current product names. Record actual decisions and reasons in the relevant component guide rather than duplicating development logs. Keep private data, keys, raw journals, personal reflections and unreviewed sample archives out of the repository. The exact two pinned demo distribution files in data/ are the only archive exception; verify their hashes and privacy/rights review before tracking them. The historical [development evidence](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs) includes the original AI assistance record needed for accurate course disclosure. Preserve that evidence and record further AI use in PR descriptions; removing the old active log does not remove the requirement for an accurate declaration. Students write their own reflection without AI.


For ongoing public repository maintenance and any future sample asset publication, follow the [public release checklist](docs/PUBLIC_RELEASE.md). A clean tracked tree and passing CI do not establish that all Git history, issues, PRs or Actions logs are suitable for publication. Do not add a license without the authors' approval.

## README writing conventions

Use one H1 title, a short plain-language introduction and a linked contents list. Number main sections and nested subsections (1, 1.1, 1.1.1); separate main sections with horizontal rules. Explain the component's purpose before its internals. Use technology tables with design reasons, diagrams for architecture and concrete examples for usage. Keep exact tool names, input/output contracts, commands, measurements and safety limits accurate. Prefer short paragraphs, define unfamiliar terms, and link detailed reference material instead of repeating it. Preserve stable anchor aliases when changing existing headings; check relative links and section links before committing.
