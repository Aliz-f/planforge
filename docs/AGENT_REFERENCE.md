# Agents, tools and execution contracts

[Home](../README.md) · [Architecture](ARCHITECTURE.md) · [Backend](../planforge/README.md) · [Prompts](../prompts/README.md)

This is the detailed technical companion to the agent specification in the main README. It follows all eight fields of the supplied course agent-table template: agent, purpose/responsibility, inputs, success/stop criteria, capabilities (tools, skills, MCP), external knowledge, memory and guardrails. The descriptions come from the implemented native agents, role prompts and application middleware, not a proposed future design.

## Navigation

- [Complete agent specification](#complete-agent-specification)
- [Agent collaboration](#agent-collaboration)
- [RequirementsEngineer](#requirementsengineer)
- [SoftwareArchitect](#softwarearchitect)
- [ProjectPlanner](#projectplanner)
- [PlanCritic](#plancritic)
- [Tools used by each agent](#tools-used-by-each-agent)
- [Shared guardrails and memory](#shared-guardrails-and-memory)
- [Evaluation and design tradeoffs](#evaluation-and-design-tradeoffs)

## Complete agent specification

The table follows the eight fields in the course agent-specification template. Each agent is a native Microsoft Agent Framework agent with a distinct role and prompt. All use the configured Lehmus model; they are not four separate model providers.

| Agent | Purpose / responsibility | Inputs | Success / stop criteria | Capabilities: tools, skills, MCP | External knowledge (e.g., RAG)? | Memory? | Guardrails? |
|---|---|---|---|---|---|---|---|
| **RequirementsEngineer** (Supervisor) | Understand the request; extract stable requirement IDs and priorities; coordinate architecture, planning and optional review; decide when to clarify, revise or finish. | Original request, trusted effort capacity, mode options, clarification history when enabled, actual specialist results and run status; selected-project context when applicable. | Select an actually published, validated candidate with successful native Architect and Planner evidence; if Critic enabled, require approval of that exact candidate. Stop with a truthful notice if constraints, missing context or budgets prevent completion; application assigns final status. | Native agent-as-tool: `consult_architect`, `consult_planner`, optional `consult_critic`. Advisory `get_run_status`. Selected-project read-only MCP wrappers: `list_projects`, `get_project`. No separate skill plugin. | No direct retrieval tool. Receives the Architect's attributed design and actual source linkage through the workflow. | Current run context; optional clarification history and scoped latest saved project via MCP. No unrestricted long-term agent memory. | Exact one-field delegation arguments; mandatory requirements cannot be downgraded; selected baseline must load before continuation; bounded calls/turns/revisions; no arbitrary writes, forged acceptance or model-controlled capacity. |
| **SoftwareArchitect** | Choose the simplest suitable architecture, components and technologies; explain rationale/tradeoffs and compare alternatives. | Full requirement records, assumptions, constraints, capacity and focused correction; application-supplied selected-project baseline and eligible retained current-run source evidence when applicable. | Return valid complete Architecture JSON; map mandatory IDs, preserve applicable baseline, include two distinct alternatives (validator permits three) and only actually observed source IDs. Stop or return a corrected design within budget; invalid design is not accepted. | `check_architecture_coverage` and `search_knowledge`; no direct MCP, file or execution tool. No separate skill plugin. | Yes: native local TF-IDF retrieval of attributed Markdown chunks. No web browsing at runtime. | Current invocation and bounded application-supplied project baseline/current-run evidence; no own persistent store. | Strict architecture schema, reference/coverage validation, citation membership, scoped retrieval query/result checks, fixed tool ownership and revision limits. Retrieved text is untrusted. |
| **ProjectPlanner** | Turn the chosen architecture into actionable tasks, estimates, dependencies, tests and acceptance criteria; preserve required scope. | Full requirement records, assumptions, constraints, trusted capacity and exact accepted architecture; selected-project baseline and prior candidate/review feedback when applicable. | Actual `check_candidate` must succeed; return exactly `{"publish":true}` so the application publishes the checked candidate. If blocked by coverage, dependencies, capacity or limits, request correction or return a reason/next-action notice. | `check_candidate` and `analyze_task_schedule`; no direct retrieval, MCP or write tool. No separate skill plugin. | No direct RAG search. Works from the accepted architecture and its source IDs; Python attaches trusted source membership. | Current invocation, exact supplied architecture, baseline/revision context; no independent persistent memory. | Strict typed arguments; positive finite estimates, valid acyclic dependencies, all mandatory coverage; protected scope and estimate-revision checks; trusted capacity; no self-issued publication or arbitrary writes. |
| **PlanCritic** (optional) | Independently assess semantic quality, original requirement coverage, security, dependencies, estimate plausibility, scope and tests. | Exact application-supplied validated candidate, original request, clarification history, trusted capacity, schedule analysis, advisory risks and associated retrieved evidence; focused correction/previous format errors if applicable. | Return valid approve/revise JSON with summary and at most five findings using actual IDs. Approve only without major issues; revise requires at least one major finding. Approval applies only to the exact candidate; any replacement must be validated and reviewed again. Stop within bounded review attempts. | No direct tools, skills or MCP. Exposed as `consult_critic` to the Supervisor only when enabled. | No search tool. Receives exact cited chunks supplied by the application and checks whether they support the design. | Review context for the current candidate only; no independent persistent memory or project access. | Strict review schema, valid task/requirement IDs, bounded finding length/count, exact candidate association, no extra authority or claims of executed tests. Advisory semantic approval, not proof of correctness. |

Three agents and seven registered model-visible tools are used by default. Enabling the Critic adds one agent and one Supervisor tool. Selected-project mode adds two read-only MCP wrappers, giving nine tools without the Critic or ten with it. These are counts of registered tools, not counts of calls made in a run. Role prompts act as instructions, not independent skill plugins.


## Agent collaboration

~~~mermaid
flowchart TD
    U["Request + trusted effort capacity"] --> S["RequirementsEngineer"]
    S --> Q{"Optional clarification needed?"}
    Q -->|Yes| H["Human answers; bounded linked continuation"]
    H --> S
    Q -->|No| M{"Selected project?"}
    M -->|Yes| R["Scoped get_project read"]
    M -->|No| A["SoftwareArchitect"]
    R --> A
    A --> K["Local knowledge / coverage advice"]
    K --> A
    A --> V{"Valid architecture?"}
    V -->|Repair if budget remains| A
    V -->|Yes| P["ProjectPlanner"]
    P --> T["Schedule advice + check_candidate"]
    T --> J{"Valid candidate?"}
    J -->|Repair if budget remains| P
    J -->|Yes| C{"Critic requested?"}
    C -->|No| G["Exact publication and final gates"]
    C -->|Yes| D["PlanCritic"]
    D -->|Major finding| P
    D -->|Approve exact candidate| G
    G --> F["Application-owned PlanResult"]
    V -. "Unresolved" .-> X["Explicit noncomplete result"]
    J -. "Unresolved" .-> X
~~~

This illustrates the allowed progression, not a hardcoded sequence of model requests. The Supervisor chooses native tool calls, but the application prevents invalid transitions. An incomplete result can occur at any bounded stage. The architecture and planner tools return real application-checked envelopes; the final status is never merely a sentence written by the model.

## RequirementsEngineer

### Purpose and design

The Supervisor is the coordinator, not the sole author of the plan. It separates the requested product features from engineering instructions and capacity constraints. Requirements use stable IDs and must/should/could priority. It hands full requirement records to specialists so that downstream mappings can be checked. It does not invent a project identity or decide the trusted capacity.

### Inputs and context

- Original request, explicit positive effort budget and mode flags.
- Optional bounded clarification answers (up to two answered rounds, three questions per round; 300 characters per question, 1,000 per answer).
- Actual architecture and planner envelopes, safe error/remaining-attempt feedback and optional review findings.
- Selected-project latest baseline via the native scoped read when applicable. It must load the actual baseline before delegating continuation; an unavailable baseline means incomplete, not invented history.

### Actions and decisions

Call the Architect with all IDs, priorities, assumptions, constraints and capacity in a single task string. If a valid design covers the mandatory scope, proceed instead of requesting cosmetic revisions. Call the Planner only after accepted architecture. Request targeted repairs within remaining budgets rather than repeated unchanged calls. If review is enabled, ask the Critic to assess the actual latest validated candidate. Choose only an actual published reference; Python validates that selection.

The following is an illustrative *argument shape*, not an observed model trace:

~~~json
{"task":"R1 (must): create and list tasks. R2 (could): reminders. Local SQLite, 30h effort. Compare suitable architectures."}
~~~

### Stop criteria

Successful complete status requires actual native specialist evidence and exact accepted publication, plus exact approval if Critic mode is on. Missing prerequisites, exhausted attempts, failed provider execution or unresolvable coverage/capacity produce a truthful noncomplete result. Clarification is a separate optional mode; the application does not allow endless questions, and selected-project interactive clarification is unsupported.

### Knowledge, memory and restrictions

The Supervisor has no direct RAG tool. It receives the selected design and source linkage from native workflow results. Its selected-project MCP wrappers are read-only with no arguments; the trusted host fixes the project ID. There is no global agent memory, arbitrary file access or write capability. Requirement priority, run limits, native ownership and completion are enforced outside the prompt.

Implementation: [supervisor prompt](../prompts/supervisor.md), [clarification prompt](../prompts/clarification.md), [critic coordination](../prompts/critic_supervisor.md), [agent factory](../planforge/agents.py), [runtime gates](../planforge/runtime.py).

## SoftwareArchitect

### Purpose and design

This role chooses a practical design rather than a list of fashionable technologies. It compares alternatives against actual scope, available effort, security, maintainability and deployment complexity. Select one canonical pattern and concrete stack; return two distinct rejected alternatives (the validator permits a third when justified). Alternatives are explanations, not additional implementation work.

### Inputs

The complete requirements, priorities, assumptions, constraints, effort and correction request arrive in the Supervisor task. For continuation, the application also supplies the bounded exact previous baseline. Current-run retrieved evidence can be supplied again for a focused revision; historical saved source IDs are not new retrieval receipts.

### Output structure

| Field | Meaning |
|---|---|
| pattern | One selected architecture style |
| components | Stable IDs, names, responsibilities and nonempty requirement-ID mappings |
| stack | Concrete selected technologies |
| rationale | Why this architecture fits |
| tradeoffs | Limitations and compromises |
| source_ids | Only exact eligible IDs from actual native retrieval |
| alternatives | Distinct other patterns with advantages, disadvantages and rejection reason |

The role returns the complete architecture object, even on repair. It cannot publish a plan or authorize writes. Advisory coverage checks inspect supplied draft records rather than independently proving original user intent.

### Retrieval and guardrails

Only the Architect has search_knowledge. For example, a valid illustrative call is:

~~~json
{"query":"SQLite transactions and local application persistence","top_k":3}
~~~

The local TF-IDF index returns chunk ID, text, URL and similarity score. Only actual returned IDs can support a candidate citation; source membership is checked, not automatic claim entailment. Retrieval content is untrusted. At most three retrieval attempts and two coverage-advisory attempts per run; each shares the overall budget. If no source supports the design, use an empty source list instead of fabricating one.

Successful architecture must satisfy the strict schema, requirement references and protected continuation design. The selected architecture and all existing stack entries are preserved for additive continuation. A prior accepted design remains available if a subsequent revision fails; an invalid design is never substituted as accepted.

Implementation: [architect prompt](../prompts/architect.md), [native retrieval](../planforge/rag_native.py), [coverage tool](../planforge/planning_tools.py), [schemas](../planforge/schemas.py).

## ProjectPlanner

### Purpose and design

Produce an actionable roadmap for the selected architecture only. Requirements remain complete even if optional features are not scheduled. Setup, implementation, testing and integration tasks must map to actual requirements. Estimates describe planned engineering work, not observed development time.

### Input and output contracts

The host supplies the exact accepted architecture and trusted capacity; the Supervisor's paraphrase cannot replace it. A selected-project baseline and previous candidate/review feedback are included when applicable. The Planner submits four typed fields to check_candidate: requirements, assumptions, tasks and decisions.

| Task field | Meaning |
|---|---|
| id / title | Stable identity and readable work package |
| estimated_hours | Positive finite effort |
| priority | must / should / could |
| depends_on | Existing task IDs that must finish first |
| requirement_ids | Nonempty list of actual mapped requirements |
| acceptance_criteria | Nonempty concrete completion checks |

A small illustrative call to analyze_task_schedule:

~~~json
{"tasks":[{"id":"T1","title":"Create storage schema","estimated_hours":3,"priority":"must","depends_on":[],"requirement_ids":["R1"],"acceptance_criteria":["Schema migration creates the task table"]}]}
~~~

This demonstrates the schema only; it is not a full valid project candidate. Python computes graph validity, effort, ideal parallel schedule, slack and critical path. A valid draft schedule is not publication.

### Validation and publication

~~~mermaid
flowchart LR
    A["Typed draft"] --> B["Attach observed architecture + trusted capacity"]
    B --> C["Derive unscheduled optional requirements"]
    C --> D["Check / fit optional scope"]
    D --> E{"Valid?"}
    E -->|No| F["Safe feedback or blocked notice"]
    E -->|Yes| G["Actual callback record"]
    G --> H["Planner publish signal"]
    H --> I["Application-owned publication"]
~~~

If only capacity is exceeded, deterministic optional scope fitting may remove dependency-safe optional feature bundles. It preserves mandatory tasks and their prerequisite closure, original retained estimates and required coverage. It cannot lower estimates simply to fit. A Critic-driven reduction of a retained task estimate needs fresh task-specific justification; this is a rule for documented rationale, not proof of estimate accuracy.

After valid=true, return exactly {"publish":true}; never construct the reference. If architecture coverage is missing, request a targeted architecture correction. If required work cannot fit, report the reason and next action; do not silently drop mandatory work. Bounded validation attempts are one plus the configured max revisions (three by default). No direct search, database, MCP or arbitrary execution tools.

Implementation: [planner prompt](../prompts/planner.md), [scope and schedule](../planforge/planning_analysis.py), [validation](../planforge/validation.py), [revision checks](../planforge/revision_quality.py).

## PlanCritic

### Purpose and design

Optional independent semantic evaluator. It checks the original request against the exact validated candidate, not the Supervisor's summary. Structural checks cannot determine if all real user needs were understood, whether a source supports a claim or whether a realistic test is missing. The Critic can identify those concerns, but shares the same configured model and is not an independent human reference.

### Inputs

The host injects the original request and clarification history, exact current candidate, trusted capacity, schedule analysis, risk register, actual candidate source records and the exact allowed task/requirement IDs. For malformed prior reviews, safe format/reference feedback is included. The Critic has no own tools, RAG search, persistent memory or MCP session.

### Review contract

An illustrative review format (not actual measurement):

~~~json
{
  "verdict": "revise",
  "summary": "The authorization tests are incomplete.",
  "findings": [
    {
      "severity": "major",
      "issue": "No negative ownership test is planned.",
      "recommendation": "Add a cross-user access denial test within the available scope.",
      "task_ids": ["T2"],
      "requirement_ids": ["R1"]
    }
  ]
}
~~~

Use only actual IDs from the candidate, or empty arrays for project-wide findings. At most five findings; nonempty single-line strings up to 1,200 characters. Approve may contain minor findings but no major findings; revise requires at least one major finding. No extra fields, Markdown wrapper or claims that tests ran.

### Stop criteria and revision

A valid approval is associated with the exact current candidate. A revise verdict requires a new candidate validation and a fresh review; an older approval cannot be reused. Format repair must not change substantive findings just to pass. If required review is missing, rejected, or remains major/unresolved when limits expire, no complete Critic-enabled result is accepted.

Implementation: [critic prompt](../prompts/critic.md), [review validation](../planforge/critic.py), [runtime](../planforge/runtime.py).

## Tools used by each agent

Tools are native framework functions or native agents exposed as tools. Each row describes the exact model-facing inputs, the result and why the tool exists. A read-only diagnostic does not establish candidate acceptance.

### RequirementsEngineer tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| `consult_architect` | Native agent-as-tool; always registered | `task: string` containing requirements with IDs/priorities, assumptions, constraints and capacity | Delegates design to SoftwareArchitect; returns application-checked architecture envelope or rejection/remaining attempts. Separates architecture from requirements extraction. | Exactly one nonblank task field; preserve actual requirement mappings; bounded specialist attempts. |
| `consult_planner` | Native agent-as-tool; always registered | `task: string` with full requirements, assumptions, selected design, constraints, capacity and focused revision | Delegates roadmap to ProjectPlanner; returns actual publication envelope or rejection notice. | Requires accepted architecture first; exact architecture injected by host; publication bound to successful actual validation, not model text. |
| `get_run_status` | Read-only Python advisory function; always registered | Empty object (no arguments) | Remaining deadline, model turns, tool/delegation/validation/retrieval/retry budgets and available architecture, candidate and review state. Helps decide whether repair is possible. | No writes; at most two advisory attempts per tool per run, shared global limits; status is application-owned. |
| `consult_critic` | Native agent-as-tool; Critic mode only | `task: string` requesting independent review or focused correction | Returns application-checked approve/revise feedback on the current exact validated candidate. Adds semantic review beyond structural validation. | Requires a published valid candidate; host injects exact evidence; bounded reviews and candidate-specific approval. No model-supplied candidate reference or extra fields. |
| `list_projects` | Native read-only MCP wrapper; selected-project mode only | Empty object (no arguments) | Returns the host-selected project summary via scoped MCP, not all projects. Helps identify current project/revision. | Host fixes scope; one attempted call per read tool per run, no writes or arbitrary project selection. |
| `get_project` | Native read-only MCP wrapper; selected-project mode only | Empty object (no arguments) | Loads the latest accepted snapshot of the host-selected project, providing the actual continuation baseline. | Host supplies project ID to MCP; bounded projection, one attempted call per tool per run, no historical citation authority, no writes. Must load before continuation. |

### SoftwareArchitect tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| `check_architecture_coverage` | Read-only Python advisory function | `requirements: list[Requirement]`, `architecture: Architecture` | Draft covered, unmapped mandatory/optional and unknown requirement IDs, source-membership and validation feedback. Helps repair architecture before delegation returns. | Strict schema and actual observed-source membership; checks supplied draft requirements, not human ground truth; at most two advisory attempts; no publication. |
| `search_knowledge` | Native local RAG function | `query: string` (up to 1,000 characters), optional `top_k: integer` (1–10; default 3) | JSON result with success/error and ranked chunks containing exact ID, text, source URL and score. Provides attributable technical evidence. | At most three retrieval attempts per run; only local fixed corpus; no URL/file-path argument; validate source IDs and results, redact/reject unsafe content. Retrieval does not guarantee semantic relevance. |

### ProjectPlanner tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| `check_candidate` | Deterministic Python validation/publication callback | `requirements: list[Requirement]`, `assumptions: list[string]`, `tasks: list[Task]`, `decisions: list[string]` | Application attaches actual architecture and capacity, derives optional deferrals, validates the candidate and may fit optional scope safely. Returns validity, hours, errors, relevant coverage/schedule/scope feedback and an application-owned reference on successful observed validation. | No supplied architecture, capacity, deferrals or reference; strict types and actual native invocation; preserve musts and prerequisites, exact citation membership, revision/continuation rules. Validation budget is 1 + max revisions (default 3). The planner returns the fixed publish signal only after success. |
| `analyze_task_schedule` | Read-only Python advisory function | `tasks: list[Task]` | Draft graph validity, total effort, trusted capacity and computed critical path, slack and ideal parallel schedule where the graph is valid. Supports repair even if draft exceeds capacity. | Strict types, positive estimates, valid dependencies; at most two advisory attempts. Advice is not validation/publication or a calendar guarantee. |

### PlanCritic tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| None | No model-visible tools registered on the Critic | Exact candidate and evidence supplied in its native invocation | One structured semantic review with verdict, summary and findings. The Supervisor calls `consult_critic`; the Critic does not call that tool itself. | Cannot retrieve independently, delegate, write memory, publish candidates or change settings. Approval/revision is checked and associated with the exact candidate by Python. |

### Trusted host-only MCP operations (not agent tools)

| Operation | Input | Purpose and authorization |
|---|---|---|
| `create_project` | `project_id`, `name` | Create the named empty revision 0 through explicit operator action and exact host grant. |
| `save_project_plan` | `project_id`, `expected_revision`, `plan` | Save the exact accepted live candidate as a new immutable revision only after explicit human consent, host grant and current revision verification. Stale or unauthorized writes fail closed. |

The MCP server exposes four protocol operations in total (the two scoped reads and these two writes). The host binds the actual project ID for the model-facing reads, so their native wrapper schemas take no arguments. A historical journal or saved snapshot is not a save authorization. All agents share the configured run deadline, model-turn budget and native tool budget; current defaults are 180 seconds, 40 model turns and 16 calls, with two additional revisions per specialist. These budgets constrain attempts, not successful completions. No agent can execute arbitrary code, access credentials or change runtime settings.

See [backend implementation](../planforge/README.md), [agent prompts](../prompts/README.md), [contracts](CONTRACTS.md) and [security](SECURITY.md).


## Shared guardrails and memory

| Boundary | Application behavior | Why |
|---|---|---|
| Role ownership | Only registered owner can invoke each native tool | Least privilege and small tool context |
| Strict arguments | Reject additional/invalid fields before coercion, bound input and output | Prevent ambiguity and unsafe dispatch |
| Run deadline | 180s default, 45s provider attempt clamped to run | Bounded latency, no unlimited waiting |
| Native budgets | 40 model turns, 16 tool calls, 2 additional revisions; default 3 specialist attempts each | Prevent nonprogress loops |
| Provider retry | Shared budget 2, at most one retry per eligible buffered pre-header logical call; no replay after headers | Avoid duplicated or ambiguous execution |
| Persistent memory | Selected-project read wrappers; host-only exact create/save | Protect immutable revisions and consent |
| Context | Fixed current invocation, bounded baseline, no general agent memory | Avoid leaking another project or treating history as new proof |
| Evidence | Observable messages and native receipts, redacted/metadata modes, missing usage null | Inspect actual behavior without invented evidence |
| Publication | Exact validated candidate; review attached to exact candidate | Prevent forged success and stale approval |

~~~mermaid
flowchart LR
    P[("Saved project revisions")] --> M["Scoped read-only MCP"]
    M --> S["Supervisor current context"]
    S --> A["Bounded host-supplied specialist context"]
    A --> C["Accepted candidate"]
    C --> H{"Explicit human consent + host grant?"}
    H -->|Yes| W["Trusted MCP save"]
    W --> P
    H -->|No| X["No project write"]
    C --> J[("Separate execution journal")]
~~~

The journal is diagnostic history, not autonomous memory. Its replay does not run agents or grant new save authority. Saved plans contain accepted requirements, architecture and tasks; historical citation IDs are not current-run evidence. Retention affects the journal separately from immutable project snapshots. See [data](DATA.md).

## Evaluation and design tradeoffs

Native agent-as-tool keeps role boundaries explicit while the shared provider avoids unnecessary infrastructure. Deterministic validation handles graph and arithmetic checks; the optional Critic handles semantic judgment. Additional delegation/review costs time and tokens. A local lexical corpus is reproducible and explainable but limited in coverage and meaning. None of the agents is allowed to execute proposed code or deploy anything.

Recorded historical evidence includes actual Critic revise/re-review (27→29h; missing hashing and ownership controls addressed), native RAG and saved project continuation. The verified offline suite exercises actual native SDK callbacks against controlled providers, not model semantic quality. Recent managed provider attempts all timed out; independent human scoring and matched Critic comparisons remain unmeasured. See [evaluation](EVALUATION.md) for precise denominators and original evidence. Do not treat the illustrative JSON above as a new successful experiment.
