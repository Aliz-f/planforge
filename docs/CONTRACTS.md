# Shared module contracts v0.2

Framework-independent JSON-compatible interfaces. Coordinate breaking changes and document ADRs. Only config reads environment. Pure schema/validation utilities independent of framework imports.

| Stream | Module | Contract |
|---|---|---|
| A | planforge/config.py | Settings.from_env(mapping), Settings.require_key(), load_settings() |
| A | planforge/provider.py | create_client(settings: Settings) -> native framework client, selected by api_mode |
| A | planforge/validation.py | validate_plan(tasks, capacity_hours) -> dict; calculate_effort(tasks) -> float |
| A | planforge/schemas.py | TypedDict contracts; decode_candidate(text) -> dict; validate_candidate(candidate, capacity_hours, *, known_source_ids=frozenset()) -> ValidationResult |
| A | planforge/agents.py | build_agents(settings, *, capacity_hours, client=None, middleware=(), validation_observer=None) -> AgentBundle; evaluate_candidate_json(candidate_json, capacity_hours) -> JSON string |
| A | planforge/orchestration.py | async run_plan(request: str, project_id: str or None, allow_save: bool, settings: Settings, *, capacity_hours: float or None = None) -> PlanResult |
| A | planforge/runtime.py | RunState and native ObserveAgents, BoundTools, BoundModelTurns middleware (internal per-run infrastructure) |
| B | planforge/rag.py (planned) | search_knowledge(query: str, top_k: int = 3) -> list[dict]; initialize once from settings |
| C | planforge/memory.py (planned) | ProjectRepository(db_path); create/get/list/save with optimistic revision; parameterized SQL |
| C | planforge/mcp_server.py (planned) | actual stdio MCP server, only project tools below |
| A/B | app.py, planforge/cli.py (planned) | call shared run_plan; no duplicate agent logic |

## Input and trusted capacity
Free-text request plus explicit positive finite capacity hours supplied by the user via trusted CLI/UI parameter. If capacity is absent, invalid or contradicts the request, return incomplete/ask clarification rather than silently choose or accept an LLM-generated capacity. Existing positional arguments preserved; capacity is a new optional keyword. Phase 01 only plans new projects; project_id must be None and allow_save false, otherwise return controlled unsupported-feature result; Phase 03 implements scoped persistence.

## Candidate payload (model-proposed, exact keys)
- requirements: list of {id, description, priority}; priority must/should/could.
- assumptions: list[str].
- architecture: {pattern: str, components: list of {id, name, responsibility, requirement_ids: list[str]}, stack: list[str], rationale: str, tradeoffs: list[str], source_ids: list[str]}.
- tasks: list of {id, title, estimated_hours: finite number > 0, priority, depends_on: list[str], requirement_ids: list[str], acceptance_criteria: list[str]}.
- deferred_requirements: list of {requirement_id, reason}; a complete plan may defer should/could only, never must. No requirement both scheduled and deferred. Every requirement is scheduled or deferred; every scheduled requirement maps to architecture and tasks. No unknown or duplicate IDs/references in each list.
- decisions: list[str].

The candidate contains no status, validation, trace, markdown or project ID. Those are trusted application fields, never accepted from model JSON. IDs are ASCII letters/digits/hyphen/underscore 1–64; each list <=128 items; text fields nonblank <=4000 chars; decoded candidate JSON <=100000 chars, exact object, no duplicate keys or nonfinite constants. These are fixed schema compatibility/safety bounds, not mutable runtime settings. Requirement, task, component, stack, task acceptance and mapping lists nonempty where applicable. Sources must be from actual observed retrieval (Phase 01 empty source IDs); supplied source membership is a trusted application set, not candidate claims. Coverage is structural relative to extracted requirements, not proof the extraction is semantically complete.

## Native agent handoffs (Phase 01.2)
- Factory creates fresh RequirementsEngineer, SoftwareArchitect and ProjectPlanner native Agent instances per run. Uses provider factory unless a trusted client is injected by tests/runtime. Prompts are fixed local Markdown files; no user-controlled prompt path.
- Supervisor delegates a text task via native consult_architect or consult_planner (SDK-generated task argument). Include relevant requirements, constraints, assumptions, trusted capacity and architecture for planner. Architect returns Architecture JSON. Planner returns {tasks, deferred_requirements, decisions}. Supervisor returns full PlanCandidate JSON; if no candidate can be proposed, return PlanNotice {reason: str, next_action: str}. Notice is untrusted; runtime assigns incomplete/error or demonstrably infeasible, never a model status. Strings must be nonempty and bounded like other schema text.
- Planner's only tool check_candidate(candidate_json: str) -> JSON string of ValidationResult. It validates the full candidate using captured trusted capacity; no caller-supplied capacity, no retrieval sources accepted yet. Malformed JSON produces fixed safe error, not raw payload. The supervisor may revise with the specialist; runtime must independently check final candidate and observed native activity, not trust the planner's JSON.
- AgentBundle exposes native agents and registered tools; optional trusted middleware sequence attached to all three agents by the runtime. validation_observer is an application-only callback receiving candidate JSON and validation-result JSON immediately after actual check_candidate execution. Never use it to store raw input/output; runtime stores only in-memory canonical fingerprints. Factory does not run LLM calls or enforce those limits by itself. Phase 02/03 add tools through coordinated extensions, not new competing orchestration.

## Trusted PlanResult
{status: complete/incomplete/infeasible/error, project_id: str/null, requirements, assumptions, architecture: Architecture/null, tasks, deferred_requirements, decisions, validation, markdown: str, trace, reason: str, next_action: str}. For failure, missing data may be empty lists/null; reason/next_action explain missing information or limitation. Complete requires valid candidate AND actual native supervisor/architect/planner participation, successful native specialist outputs matching the final architecture and tasks/deferrals/decisions, and the same full candidate checked successfully by the actual planner callback. Canonical JSON fingerprints ignore whitespace and object key ordering, not changes to values. Native middleware counts admitted tool calls (including delegates and nested validation), caps each specialist at 1 + max_revisions, and stops further model turns after denial. Whole run uses async timeout; upstream cancellation is not guaranteed. Invalid/missing input, persistence requests and model notices yield incomplete, not fabricated infeasibility. Production core accepts only validated chat_completions; Responses remains diagnostic. Phase 01.3 markdown field intentionally empty until deterministic renderer in P01-04. The runtime verifies these separately from schemas. Infeasible means demonstrated constraints conflict (not merely malformed JSON or a failed attempt); incomplete is insufficient/invalid evidence or clarification needed; error is controlled execution failure. Do not equate complete with guaranteed implementation quality. Markdown to be rendered from accepted application result in 01.4; trace observed only. Validation {valid: bool, total_hours: number/null, capacity_hours: number/null, errors: list[str]} includes shape, coverage, source membership, capacity and dependency structure; low-level validate_plan remains arithmetic/DAG only. Runtime must not let valid=true alone promote a result to complete.

## Later integration contracts
- Retrieved chunk: {id, text, source, score}; score 0–1, source attributable, empty for no relevant result, no invented source; query max 1000 chars, top_k 1–10.
- Project record (Phase 03 target): {id, name, revision, requirements, assumptions, architecture, tasks, deferred_requirements, decisions, capacity_hours, updated_at}; ID ASCII letters/digits/hyphen/underscore 1–64. Newly created record revision 0, empty lists and null architecture/capacity; after successful validated save, revision increments and all plan fields persist. Store capacity from application validation, not model input; do not persist trace or raw prompts by default. Phase 03 coordinates storage serialization with this contract.
- Trace: {agent, event: agent_start/agent_end/tool_start/tool_end/limit, tool_name: str/null, status: started/ok/error/blocked, duration_ms: nonnegative integer}; use trusted fixed agent/tool names and observed timing, no reasoning, secrets, prompts or raw tool inputs/outputs.

## MCP signatures
list_projects() -> summaries; get_project(project_id) -> record or structured not_found; create_project(project_id,name) -> record or conflict; save_project_plan(project_id,expected_revision,plan) -> new revision or conflict. Decisions included in record. Write authorization comes from trusted application scope, not untrusted model text. Only selected project writable. Reject invalid payload, duplicate IDs and invalid plan; validate a complete accepted candidate with its trusted capacity and observed source IDs before invoking scoped save. MCP server rechecks shape/coverage/capacity; retrieval provenance and native participation are verified by the trusted caller at integration boundary, not asserted by model text. No delete, shell, arbitrary SQL or network tools. Never log to stdout in stdio server.

## Errors
Controlled sanitized failures for invalid input, missing data, conflicts, timeout and provider failure. Never return headers or raw secret-bearing exceptions. No fallback pretending LLM was used. UI and CLI share result contract. Offline tests mock no live success; live tests explicit.
