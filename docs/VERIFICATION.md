# Verification log

2026-12-08: previous local foundation package had 13 passing offline tests on Python 3.13.5 and compile check. Repository foundation commit ea4069baee771dad2e994228329208edae2d9867 was verified by GitHub Actions run [48037574073](https://github.com/Aliz-f/planforge/actions/runs/48037574073) on Python 3.12. All 13 tests passed (actual job log: Ran 13 tests in 0.005s, OK); compileall step succeeded. Live smoke remains pending. These results predate the uv migration; do not treat them as evidence of locked installation.

| Check | Evidence/state |
|---|---|
| Offline tests | PASS, 13/13 on initial foundation commit |
| Syntax | PASS, compileall on initial foundation commit |
| CI Python 3.12 | PASS, run 48037574073 |
| uv lock and locked sync | Pending migration CI |
| Framework install | Pending locked sync / import check |
| Real Lehmus text, function, nested delegation | Pending; campus/VPN |
| Core/RAG/MCP/UI/Docker | Not implemented |

For each PR record date, branch/commit, command, actual exit code/output summary, environment, known limitations and reviewer. Redact credentials and sensitive payload. No invented measurements. Validation currently structural/capacity only, not semantic requirement coverage. Future controls not enforced until integration.

## uv migration (2026-12-08)
Requested by user; see ADR-011. Re-run the tests using uv on the final lockfile. Local execution environment has uv 0.10.0 but cannot resolve pypi.org; use GitHub Actions for network-dependent resolution. Live compatibility still requires the university network. Historical test commands and results are retained as evidence, not current setup instructions.
