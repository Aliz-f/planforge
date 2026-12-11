# Tests — functional verification and evaluation

The tests check the application's behavior without depending on live university model access. Native SDK integration fixtures use controlled local provider responses and real application tools. Temporary SQLite workspaces isolate data; the fixtures are not successful live model results.

[Home](../README.md) · [Evaluation](../docs/EVALUATION.md) · [Frontend tests](../frontend/README.md)

**Contents**

- [1. Testing technology](#section-1)
  - [1.1. Test layers and their limits](#section-1-1)
- [2. Test file map](#section-2)
- [3. Functional tests versus semantic evaluation](#section-3)
- [4. Run tests locally](#section-4)
- [5. Add a regression test](#section-5)
  - [5.1. Examples of useful failure tests](#section-5-1)
- [6. CI and release checks](#section-6)

---

<a name="section-1"></a>

## 1. Testing technology

| Technology | Purpose | Why |
|---|---|---|
| Python unittest | Unit and integration tests | Offline deterministic assertions using the application environment |
| Native SDK + controlled gateway | Actual agent and tool dispatch | Exercise integration without provider nondeterminism |
| Temporary SQLite stores | Test project and journal behavior | Avoid changing real workspace data |
| Node test runner / TypeScript checks | Frontend logic and types | Reproduce locked client behavior |
| Real HTTP and Chromium | Browser-to-backend integration | Test actual local security and streaming |
| Docker Compose | Runtime packaging, lifecycle and recovery | Verify the deployed shape |

<a name="section-1-1"></a>
<a name="5-evidence-layers"></a>
<a name="evidence-layers"></a>

### 1.1. Test layers and their limits

~~~mermaid
flowchart TD
    U["Pure unit tests: schemas, graphs, scope"] --> I["Native SDK + controlled gateway integration"]
    I --> H["Real local HTTP / SSE and browser"]
    H --> D["Docker lifecycle and persistence"]
    D --> E["Functional verification"]
    L["Actual provider observations"] --> S["Semantic evaluation"]
    R["Independent human references"] --> S
    E -. "Does not prove" .-> S
~~~

| Test type | Establishes | Does not establish |
|---|---|---|
| Deterministic validation | Known input/output invariants | Original natural-language completeness |
| Native SDK fixtures | Real dispatch, ownership, failure and receipt handling | Real model quality |
| SQLite/MCP tests | Immutable revisions, exact grant, conflict and restart behavior | Semantic fidelity of all revisions |
| HTTP/Chromium | Actual local client/server boundary, safe views and command reconciliation | Public hosting security |
| Container checks | Reproducible runtime, nonroot, volume and lifecycle behavior | Live provider availability |
| Retrieval benchmark | Fixed document-anchor metrics and negatives | Exhaustive relevance or claim entailment |

---

<a name="section-2"></a>
<a name="1-coverage-areas"></a>
<a name="coverage-areas"></a>

## 2. Test file map

| Area | Representative tests |
|---|---|
| Settings and contracts | test_config.py, test_schemas.py, test_repository_consistency.py |
| Native orchestration and publication | test_agents.py, test_orchestration.py, test_candidate_publication.py |
| Planning and review | test_validation.py, test_planning_analysis.py, test_planning_tools.py, test_critic.py, test_revision_quality.py, test_risks.py |
| Retrieval and imports | test_rag.py, test_rag_integration.py, test_corpus_import.py, test_retrieval_boundaries.py |
| Lifecycle and failure | test_provider_transport.py, test_run_manager.py, test_auto_recovery.py, test_clarification.py |
| Journal and inspection | test_journal.py, test_journal_capture.py, test_inspection.py, test_storage_safety.py, test_data_contracts.py |
| Projects and scoped MCP | test_memory.py, test_mcp_stdio.py, test_project_read.py, test_project_save.py, test_project_workspace.py |
| Local HTTP/UI security | test_http_admission.py, test_web_api.py, test_web_frontend.py, test_frontend_boundary.py |
| Docker/demo | test_container_launcher.py, test_docker_start.py, test_prepare_demo_seed.py, test_demo_bootstrap.py, test_verify_demo_seed.py, test_demo_readback.py |
| Safety and maintenance | test_safety.py, test_branch_cleanup.py, test_owner_acceptance.py |

The frontend also has its own JavaScript tests and actual Chromium checks in frontend/tests. Docker checks build and inspect the pinned runtime and exercise actual native SDK/MCP/save, persistence, lifecycle and recovery against an isolated test gateway.

---

<a name="section-3"></a>
<a name="3-why-separate-functional-and-semantic-testing"></a>
<a name="why-separate-functional-and-semantic-testing"></a>

## 3. Functional tests versus semantic evaluation

Functional tests check predictable behavior: valid data shapes, deadlines, graph calculations, exact tool receipts and duplicate-command protection (idempotency). They do not show whether a model understood every requirement, whether a source supports a claim or whether an estimate is realistic.

Those questions require actual provider observations and independent human review. Keep failed runs and missing usage visible. The original implementation baseline passed 533 Python tests; the verified software release baseline passed 545 Python tests and 67 frontend tests, including the clean source ZIP installation check. See [evaluation](../docs/EVALUATION.md) for the actual workflow results and limitations.

---

<a name="section-4"></a>
<a name="2-run-locally"></a>
<a name="run-locally"></a>

## 4. Run tests locally

~~~bash
uv sync --locked
uv lock --check
uv run --locked --offline python -m unittest discover -s tests -v
# One focused file
uv run --locked --offline python -m unittest discover -s tests -p test_http_admission.py -v
uv run --locked --offline python -m scripts.audit_repository
~~~

For frontend validation, see [frontend guide](../frontend/README.md). No credentials, campus connection or live project database is needed for ordinary unit tests.

---

<a name="section-5"></a>
<a name="4-add-a-test"></a>
<a name="add-a-test"></a>

## 5. Add a regression test

Use a small deterministic fixture, an isolated temporary workspace and explicit expected results. Include negative or boundary cases where relevant. Avoid live provider requests in CI, real credentials and destructive operations. Preserve exact acceptance conditions and record the actual CI result rather than predicting it.

<a name="section-5-1"></a>
<a name="6-regression-design-example"></a>
<a name="regression-design-example"></a>

### 5.1. Examples of useful failure tests

A useful boundary test sends a fragmented JSON body with duplicate mixed-case Host or CSRF fields and asserts that application dispatch never occurs. A candidate test submits an unknown requirement ID, a cyclic graph or a forged reference and checks explicit rejection. A save test repeats a lost-response intent and checks actual current revision rather than asserting only HTTP status. These tests are valuable because they exercise failure paths as well as successful calls.

---

<a name="section-6"></a>
<a name="7-ci-and-public-release"></a>
<a name="ci-and-public-release"></a>

## 6. CI and release checks

Host demo preparation tests use synthetic tiny archives and injected download/ACL functions; no real release asset or private DB is fetched by CI. The four workflows cover locked offline Python, frontend/Chromium, Docker and dependency advisories. Require exact final PR and merged-main results. A passing dependency audit is time-specific; it is not a complete security audit. For a public release, repeat a clean source checkout and actual sample download/bootstrap if an asset is approved; do not use private local DBs in ordinary CI. See [evaluation](../docs/EVALUATION.md) and [public release](../docs/PUBLIC_RELEASE.md).
