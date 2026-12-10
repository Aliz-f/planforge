# WEB.5D — local security, accessibility and regression review (#116)

Baseline 9c7a49751e018175e8ee6c79e7d4d52a3d4aa1b9: both exact CI 48610433092/48610433185 passed (53 frontend, 483 Python; actual compiled and Vite browser, native loopback MCP, 21 screenshots). Actual Lehmus remains WEB.5E.

| Area | Reviewed boundary / action | New candidate evidence required |
|---|---|---|
| Local HTTP | Exact Host/Origin, CSRF, JSON and body limits, no CORS, one loopback owner. Reject duplicate Sec-Fetch-Site; deny framing and cross-origin resource embedding. | Python/real HTTP regression |
| Static serving | Trusted bounded startup bytes; no request filesystem reads, preview or source maps; explicit routes, safe JS revision ceiling. | Exact route tests, unchanged OpenAPI |
| Browser CSP | UI-only same-origin scripts and connections; inline style needed for chart geometry; script attributes/workers/frames explicitly blocked; API strict. | Normal Chromium without violations; deliberate local script/frame blocks |
| Untrusted records | React text rendering, no inference of hidden dialogue; reviewed project, captured tool payload and retrieved source paths. | Temporary project/RAG markup displayed as text, no injected element or execution |
| Persistence | Explicit command consent, exact run and receipt, immutable history, no automatic ambiguous replay; maintain prior regression. | Compiled native loopback save, restart, additive revision, original snapshot equality |
| Accessibility | Skip navigation, desktop route focus, mobile modal focus/trap/Escape, accurate sidebar active semantics, keyboard outline. | Actual keyboard assertions; no claim of complete WCAG conformance |
| Reflow | 17 actual routes at 320/390/768/1024 plus desktop capture and mobile cases; local overflow on tables/charts allowed, no page clipping. | Browser measurements in screenshot metadata |
| Dependency advisories | Locked npm graph incl. dev/build packages via npm audit; Python locked requirements via isolated pip-audit tool; no automatic upgrade. | Actual advisory outputs; review all reported entries, high/critical npm and all Python findings gate |
| Core/CLI | Existing full Python regression includes CLI, RAG, MCP, native orchestration and security suites. | Exact full suite, contract and locks unchanged |

Limitations: scoped manual review and deterministic tests, not exhaustive source audit or pentest. Local Git access unavailable (DNS); no independent Daybreak scan requested or run. No external provider tests, actual operator data, public deployment or credentials. Advisory services can be incomplete/unavailable; failure is not a clean result. Python export evaluated on Linux/Python 3.12; other platform-specific packages require separate review. Full assistive-technology and real-device acceptance are separate from headless checks. No dependency or storage changes; keep Streamlit until owner accepts real-provider replacement.

Candidate evidence pending. Record actual exact-head results and any failures in PR #117 and issue #116 before proceeding to WEB.5E.
## First advisory evidence and remediation

Exact head d85560d529c8813c8af27e47625880ce2bd93a4a, advisory run 48612281585: [npm report](https://github.com/Aliz-f/planforge/actions/runs/48612281585/artifacts/16436986951) reported zero advisories across 145 dependencies, including build tools. [Python report](https://github.com/Aliz-f/planforge/actions/runs/48612281585/artifacts/16435892981) evaluated 220 entries, found PYSEC-2026-2270 / CVE-2026-28684 / GHSA-mf9w-mj56-hr94 in python-dotenv 1.2.1; report lists 1.2.2 as fixed. The reported issue is symlink-following when set_key/unset_key rewrite .env on cross-device fallback. Inspected config.py uses load_dotenv only, not those write APIs; no claim that the whole graph is immune. Do not waive. Generate exact scoped update using pinned uv in isolated read-only Actions, verify generated files and version delta, commit both manifest and lock, remove temporary resolver workflow, rerun advisory and full regression. No private env read.
