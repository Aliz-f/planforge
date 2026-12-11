# Test suite

The suite verifies behavior without relying on an available university model. Native SDK integration tests inject controlled loopback provider responses; they exercise actual agents and native tools, not fake successful production results. Temporary SQLite stores isolate runs and operations.

## 1. Coverage areas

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
| Docker/demo | test_container_launcher.py, test_docker_start.py, test_demo_bootstrap.py, test_verify_demo_seed.py, test_demo_readback.py |
| Safety and maintenance | test_safety.py, test_branch_cleanup.py, test_owner_acceptance.py |

The frontend also has its own JavaScript tests and actual Chromium checks in frontend/tests. Docker checks build and inspect the pinned runtime and exercise actual native SDK/MCP/save, persistence, lifecycle and recovery against an isolated test gateway.

## 2. Run locally

~~~bash
uv sync --locked
uv lock --check
uv run --locked --offline python -m unittest discover -s tests -v
# One focused file
uv run --locked --offline python -m unittest discover -s tests -p test_http_admission.py -v
uv run --locked --offline python -m scripts.audit_repository
~~~

For frontend validation, see [frontend guide](../frontend/README.md). No credentials, campus connection or live project database is needed for ordinary unit tests.

## 3. Why separate functional and semantic testing?

Deterministic regression tests can check data schemas, boundaries, deadlines, exact evidence, idempotency and known graph calculations. They cannot establish that an LLM has understood every real requirement, that a source entails a claim or that effort is realistic. Actual live runs and independent human review are separate evidence. Never turn a failed live result into a passing fixture or hide missing token usage. The verified implementation baseline passed 533 Python tests and 67 frontend tests; see [evaluation](../docs/EVALUATION.md) for exact workflow results.

## 4. Add a test

Use a small deterministic fixture, an isolated temporary workspace and explicit expected results. Include negative or boundary cases where relevant. Avoid live provider requests in CI, real credentials and destructive operations. Preserve exact acceptance conditions and record the actual CI result rather than predicting it.
