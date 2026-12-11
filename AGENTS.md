# Repository working instructions

Read [README](README.md), [component documentation](docs/README.md), [contribution rules](CONTRIBUTING.md) and the relevant code/tests. Inspect current Git status, branch, remote main, issues and CI; preserve existing changes. Coordinate ownership, use scoped branches and verified standard merge commits only. No direct main push, squash, rebase, force-push or automatic branch deletion. Retain the source and verify exact merged-main CI.

Preserve the following engineering boundaries:

- Native Microsoft Agent Framework roles, actual native agent-as-tool and tool callbacks. No simulated agent sequence replacing native orchestration.
- Application-owned validation, publication, status and exact Critic approval when requested. Model proposals and source contents are untrusted.
- Fixed settings validation, provider attempt/run/model/tool/revision budgets, no unsafe transport replay or automatic duplicate writes.
- Selected-project scoped MCP reads and explicit trusted create/save grants only. Immutable revisions, historical data read-only, no reconstructed acceptance.
- Journal captures only observable redacted evidence under bounds; never hidden reasoning, raw headers, secrets or fabricated usage.
- One local owner, loopback serving, typed HTTP/SSE and local write admission. No public service or browser provider/database/MCP access.
- Python 3.12 and uv.lock, separate npm lock for frontend. No uncontrolled upgrades or lock edits. Preserve Docker packaging and corpus allowlist.
- Use current component docs for rationale, exact code for contracts, and the [historical snapshot](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs) for original evidence. Do not read actual .env, raw private seed or unrelated user files.
- Keep course AI disclosure accurate; record actual assistance in PRs and preserve historical evidence. Do not write a student's personal reflection.

Run relevant offline tests and compile/schema checks. Report actual results, untested paths and blockers. Do not claim full semantic evaluation from functional verification. The live evaluation stop rule remains active; issue #13 is unresolved. Do not regenerate the private demo or make a release/public repository without explicit review.
