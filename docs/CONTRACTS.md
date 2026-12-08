# Shared module contracts v0.1

Proposed interfaces, not claims that modules exist. Change only with documented ADR, integration-owner coordination and validation. Python package planforge/; Python 3.12 and uv-managed locked dependencies. Only config reads environment. JSON-compatible data, UTF-8, no credentials. Pure utilities independent of framework imports.

| Stream | Module | Contract |
|---|---|---|
| A | planforge/config.py | Settings.from_env(mapping), Settings.require_key(), load_settings() |
| A | planforge/provider.py | create_client(settings: Settings) -> native framework client, selected by api_mode; no automatic fallback |
| A | planforge/validation.py | validate_plan(tasks, capacity_hours) -> dict; calculate_effort(tasks) -> float |
| A | planforge/orchestration.py | async run_plan(request: str, project_id: str or None, allow_save: bool, settings: Settings) -> dict |
| B | planforge/rag.py | search_knowledge(query: str, top_k: int = 3) -> list[dict]; initialize once from settings |
| C | planforge/memory.py | ProjectRepository(db_path); create/get/list/save with optimistic revision; parameterized SQL |
| C | planforge/mcp_server.py | actual stdio MCP server, only project tools below |
| A/B | app.py, planforge/cli.py | call shared run_plan; no duplicate agent logic |

## Canonical payloads
- Requirement: {id, description, priority}; priority must/should/could.
- Task: {id: str, title: str, estimated_hours: finite number > 0, priority: must/should/could, depends_on: list[str], requirement_ids: list[str], acceptance_criteria: list[str]}. Unique IDs, dependencies exist and acyclic. Deferred requirements explicit.
- Architecture: {pattern, components: list, stack: list, rationale, tradeoffs: list, source_ids: list[str]}.
- Plan result: {status: complete/incomplete/infeasible/error, project_id, requirements, assumptions, architecture, tasks, deferred_requirements, decisions, validation, markdown, trace}. Noncomplete status explains missing coverage, reason and next action.
- Validation: {valid: bool, total_hours: number/null, capacity_hours: number/null, errors: list[str]}. The current utility checks effort, task IDs and dependency structure only; core schema/coverage checks belong to P01-02. Valid means structural/capacity checks, not guaranteed estimation accuracy. Requirement coverage is a separate core check.
- Retrieved chunk: {id, text, source, score}; score 0–1, source attributable document reference; empty for no relevant result, no invented source. Query max 1000 chars, top_k 1–10.
- Project record: {id, name, revision, requirements, architecture, tasks, decisions, updated_at}; ID ASCII letters/digits/hyphen/underscore 1–64 chars, no paths; revision increments on successful save. No raw secrets or unrelated chat.
- Trace: {agent, event, tool_name, status, duration_ms}; optional sanitized metadata. No chain-of-thought, secrets or raw sensitive content. Record only observed calls; UI must not fake progress.

## MCP signatures
list_projects() -> summaries; get_project(project_id) -> record or structured not_found; create_project(project_id,name) -> record or conflict; save_project_plan(project_id,expected_revision,plan) -> new revision or conflict. Decisions included in record. Write authorization comes from trusted application scope, not untrusted model text. Only selected project writable. Reject invalid payload, duplicate IDs and invalid plan. No delete, shell, arbitrary SQL or network tools. Never log to stdout in stdio server.

## Errors
Controlled sanitized failures for invalid input, missing data, conflicts, timeout and provider failure. Never return headers or raw secret-bearing exceptions. No fallback pretending LLM was used. UI and CLI share result contract. Offline tests mock no live success; live tests explicit.
