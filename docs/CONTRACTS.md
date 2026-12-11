# Application contracts

The actual Python TypedDict/schema validators and generated [OpenAPI](openapi.json) define the executable shapes. This guide explains the responsibilities and why strict boundaries exist.

## 1. Request and candidate

A request contains natural-language text and trusted positive finite effort capacity, with explicit mode options. Missing information must result in clarification or an explicit incomplete result; the model cannot assign its own capacity. Candidate records contain requirements (ID, description, must/should/could priority), assumptions, architecture, tasks, optional deferrals and decisions.

Architecture contains pattern, component IDs/responsibilities/requirement mappings, stack, rationale, tradeoffs, source IDs and two to three distinct alternative patterns with advantages/disadvantages and rejection reasons. Tasks have IDs, titles, finite positive estimated hours, priority, dependencies, requirement IDs and acceptance criteria. Every required feature must be covered, and every scheduled requirement maps to architecture and tasks. No unknown or duplicate IDs/references, no cycles, no mandatory deferral. JSON must be strict, bounded and finite. Refer to schemas.py for exact limits and typed structures.

## 2. Native tools and publication

The Supervisor invokes native specialist tools with a single bounded task string. The Architect produces actual Architecture JSON. Planner calls check_candidate with typed requirements, assumptions, tasks and decisions; application attaches trusted architecture and capacity and derives optional deferrals. The application owns the exact validated publication and reference. Supervisor selects the latest published candidate only through native gates. Unknown or forged references do not establish acceptance. Narrow compatibility recovery requires unique actual current-invocation evidence, not trust in an arbitrary supplied reference.

Read-only advisory tools check draft coverage, schedule and current run state; they never publish acceptance. Native Architect retrieval grants only exact observed source membership. Selected-project reads are scoped through native MCP. Critic mode independently reviews the exact current candidate; revision and re-review are bounded, and older approval cannot bless a new candidate.

## 3. PlanResult

The application assigns complete/incomplete/infeasible/error, project identity, validation, trace, rendered Markdown, reason and next action. Complete requires an actual matching valid publication and native agent participation; Critic mode also requires exact approval. Infeasible requires demonstrated constraint conflict, incomplete means missing/invalid evidence or needed clarification, error is controlled execution failure. Failed results may have empty collections; that does not prove there were no intermediate artifacts. Output formats represent the same trusted result, not independently generated documents. Validation includes valid, total_hours, capacity_hours and errors; status and native evidence are separate.

## 4. Run and journal

An immutable effective settings snapshot is associated with each managed run. Admission, queued/running/cancelling and terminal state are application-owned. Run IDs and linked session attempts distinguish explicit retry and recovery. No replay of model/tool execution from a journal. Journal events carry ordered sequence, elapsed duration, kind, actor, status and redacted payload as applicable. Artifact references are safe stored aliases, not internal authorization tokens. Capture state, usage coverage and logical/transport counts remain distinct. Missing usage is null, not zero.

## 5. Project repository

A project has a stable ID and immutable revisions starting at 0. A trusted host grants exact create or accepted plan save, checks expected base revision and receives actual operation result. Native selected-project model tools list_projects and get_project are read-only and scoped. Save creates a new revision, never overwrites an old one. Additive continuation preserves earlier requirement records, decisions, pattern and existing stack entries. Historical reads or diagnostic artifacts cannot authorize a save. See [data](DATA.md).

## 6. Cross-layer invariants

Only config reads environment. Model content is untrusted. Application alone assigns status and authority. Native tool provenance and accepted artifact identity cannot be inferred from display text. Browser receives safe typed projections; REST and SSE exact identities matter. A lost write response is uncertain, not proof of failure. No generic arbitrary file, shell or external write tool. Contract changes require coordinated tests and intentional schema/type regeneration; never silently change acceptance semantics.
