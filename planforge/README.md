# Backend

The Python package contains the real application. Both the CLI and the web API call the same planning, persistence and execution services. There is no separate mock implementation in production.

## 1. Directory map

| Modules | Responsibility |
|---|---|
| config.py | Load validated immutable settings; no secrets in representations |
| provider.py, provider_transport.py | Native framework client, absolute deadlines, classified retry |
| agents.py, orchestration.py, runtime.py | Native agents, tool registration, middleware, candidate gates |
| schemas.py, validation.py | Strict proposal shapes, requirement coverage, graph and effort checks |
| planning_analysis.py, planning_tools.py, risks.py | Critical path, optional scope fitting, advisory diagnostics |
| clarification.py, critic.py, revision_quality.py | Bounded questions, exact candidate review, estimate revision checks |
| rag.py, rag_native.py | Local index and native retrieval evidence |
| run_manager.py, workspace.py, observed.py | Single owner, execution sessions, cancellation and recovery |
| journal.py, journal_capture.py, journal_store.py, inspection.py | Redacted observations, SQLite journal, projections |
| memory.py, mcp_contract.py, mcp_client.py, mcp_server.py | Immutable project snapshots and scoped native MCP |
| project_read.py, project_actions.py | Selected-project read capability and trusted save/create |
| demo_seed.py, demo_bootstrap.py, demo_samples.py, demo_evidence.py | Private verified demo lifecycle |
| rendering.py, safety.py, cli.py, api/ | Output, secret handling and user entry points |

## 2. Planning flow

The manager admits an explicit request and capacity. The native Supervisor extracts requirements and can delegate to specialists, rather than executing a scripted chain of provider calls. The Architect selects a design and explains alternatives. Its tools retrieve local knowledge and check draft coverage. The Planner receives requirements and the successful architecture, proposes tasks with estimates and tests, and calls the actual check_candidate tool. Python attaches trusted context, derives optional deferrals, validates the graph and publishes an exact invocation-bound candidate.

A candidate must pass both deterministic checks and native evidence gates. An unknown, forged or stale reference does not establish acceptance. If Critic mode is enabled, approval must refer to the same latest candidate; revisions require new validation and review. Failure returns an explicit status and safe next action without promoting partial artifacts to accepted results.

~~~mermaid
flowchart TD
    A["Native planner proposal"] --> B["Decode and validate"]
    B --> C["Fit optional scope if appropriate"]
    C --> D{"Valid?"}
    D -->|No| E["Bounded repair or incomplete"]
    D -->|Yes| F["Publish exact candidate"]
    F --> G{"Critic requested?"}
    G -->|No| H["Supervisor selects; final gates"]
    G -->|Yes| I["Review exact candidate"]
    I -->|Revise| E
    I -->|Approve| H
    H --> J["Application-owned PlanResult"]
~~~

### Native agent specification and tool contracts

The [complete eight-column agent specification](../README.md#complete-agent-specification) describes every role, inputs, success/stop conditions, tools, external knowledge, memory and guardrails. The [per-agent tool tables](../README.md#tools-used-by-each-agent) are the canonical model-facing inventory, including input and output contracts, availability and authority limits.

| Runtime role | Registered tools | Direct external knowledge or memory |
|---|---|---|
| RequirementsEngineer | consult_architect, consult_planner, get_run_status; consult_critic when enabled; list_projects and get_project for selected projects | Scoped latest project read via native MCP; no direct RAG |
| SoftwareArchitect | check_architecture_coverage, search_knowledge | Local RAG only; receives bounded selected-project context when applicable |
| ProjectPlanner | check_candidate, analyze_task_schedule | No direct RAG/MCP; application supplies exact design and baseline |
| PlanCritic | None | Application supplies exact candidate, cited chunks and review context; no independent storage or retrieval |

See the actual wiring in [agents.py](agents.py), ownership and review injection in [runtime.py](runtime.py), [planning_tools.py](planning_tools.py), [rag_native.py](rag_native.py), and scoped read wrappers in [project_read.py](project_read.py). The Critic is an agent-as-tool exposed to the Supervisor, not a tool-calling agent itself. Host-only create_project and save_project_plan are deliberately separate from model permissions. All four use fixed role prompts, a shared provider and bounded execution middleware; there are no separate skill plugins. The application's Python modules perform deterministic validation rather than relying on prompts for enforcement.

### Effort and dependencies

Capacity is trusted user input, not a number invented by the model. Task estimates are finite positive hours. The validator rejects cycles and unknown references, verifies mandatory coverage and total effort. Critical path computes the longest dependency chain under ideal parallel execution. Risk screening is advisory. Optional work may be deferred only when protected work and prerequisites remain intact. A revision's reduced estimate needs fresh task-specific justification under the Critic-driven revision rule; this does not prove that the rationale is realistic.

### Why use separate tools?

Native tool receipts demonstrate actual behavior. Read-only schedule/coverage/status tools help the agents repair proposals without granting publication authority. Deterministic calculations are more reliable in Python than asking the model to perform arithmetic. A semantic review is still useful for requirements the structural checker cannot infer.

## 3. Provider and managed execution

Settings select the native Chat Completions client. The SDK and HTTP transport have bounded retry policy; no ambient proxy credentials, redirect or uncontrolled retries. A run has a total deadline, per-attempt limit, model-turn cap, native tool budget and specialist revision cap. Eligible buffered pre-header failures may retry; started responses are not replayed. A cooperative cancel or process restart does not reconstruct a model execution. Explicit linked recovery uses a fresh bounded attempt. Default recovery is disabled.

The RunManager owns one active operation and a bounded queue under a stable workspace lease. Do not launch two managers against one journal. CLI and HTTP admission share this boundary. A status read or journal replay never launches a new plan.

## 4. Local retrieval

The index parses reviewed Markdown into stable chunks, creates sparse normalized TF-IDF postings and returns deterministic ranked matches. Runtime indexing does not fetch remote URLs. The Architect's native search invocation records exact sources; the final candidate can cite only observed IDs. Files and tool output are untrusted data. Optional imports use a separate operator script, not a model tool. See [knowledge base](../knowledge_base/README.md).

## 5. Data and observability

The project repository stores immutable accepted snapshots. The scoped MCP process exposes only selected read functions to the model; trusted host actions grant exact creation/save rights after validation and human consent. A stale base revision conflicts. Historical readback never restores a save receipt.

The journal captures actual observable model messages, agent spans, native tool events, artifacts, validation and provider usage after redaction. Metadata capture omits payloads. Metrics distinguish actual missing usage from zero; overlapping nested spans cannot be summed as total duration. Journal completeness describes capture, not plan validity. See [data and recovery](../docs/DATA.md) and [security](../docs/SECURITY.md).

## 6. Sample project support

The sample definitions in [demo_samples.py](demo_samples.py) describe five projects: Empty project, Task manager, Library catalog, Inventory tracker and Support desk. Bootstrap verifies the pinned original manifest and initializes a separate demo workspace; it does not generate plans on startup. See [sample inventory and setup](../docs/DEMO_SAMPLES.md). Normal Docker startup works without the sample files.

## 7. Run and develop

From the repository root, synchronize dependencies with uv sync --locked. Run CLI with uv run --locked python -m planforge.cli --help or API with uv run --locked python -m planforge.api. The compiled UI uses --serve-ui. No API key is needed for offline tests.

~~~bash
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
~~~

Shared proposal shapes, settings and API schema are contracts, not arbitrary JSON passed between modules. Preserve native acceptance, journal and write ownership when refactoring. See [contracts](../docs/CONTRACTS.md) and [API](api/README.md).

---

## 8. Backend data flow and module boundaries

~~~mermaid
flowchart LR
    U["CLI / HTTP request"] --> W["Workspace"]
    W --> R["RunManager"]
    R --> O["Observed execution"]
    O --> A["Native agents + runtime gates"]
    A --> V["Schemas + graph validation"]
    A --> K["Native local retrieval"]
    O --> J[("JournalStore")]
    W --> P["Project actions / scoped MCP"]
    P --> D[("ProjectRepository")]
    V --> E["Rendered result"]
~~~

| Boundary | Read first | Why it is separate |
|---|---|---|
| Request ownership | workspace.py, run_manager.py | One manager and bounded admission across interfaces |
| Native roles | agents.py, runtime.py, orchestration.py | Keep actual provider behavior and tool receipts separate from deterministic checks |
| Proposal correctness | schemas.py, validation.py | Pure checks without model calls or storage |
| Effort/scope | planning_analysis.py, planning_tools.py | Reproducible graph arithmetic and bounded advice |
| Observability | observed.py, journal_capture.py, journal_store.py | Capture actual outcomes and usage without granting acceptance |
| Project authority | project_actions.py, mcp_contract.py, memory.py | Exact consent and immutable transactions |
| Provider | provider.py, provider_transport.py | Separate logical turns from HTTP attempts and classify failure |

### Example: dependency analysis

For illustrative tasks T1=3h, T2=5h depending on T1, and T3=4h independent, total effort is 12h. The ideal unlimited-resource critical path is T1→T2=8h, not 12h. With 15h capacity the remaining effort is 3h; the calendar duration for one developer is not the critical path. Validation rejects unknown IDs, cycles and nonpositive estimates. It also checks coverage and total effort; a feasible schedule alone does not accept a plan.

### Example: failure without fabricated output

If the provider starts an HTTP response but fails to complete within the attempt deadline, the transport stops without replay. The observed runtime reports the classified failure and safe next action; final requirements/tasks may be empty even if intermediate events exist. Inspect the journal, not a guessed missing trace. A completed journal can describe a failed plan. This is intentionally different from a normal finished candidate.

### Detailed role reference

[Agent reference](../docs/AGENT_REFERENCE.md) explains every template field, role-specific input/output contracts, illustrative typed calls, review gates, memory and tool permissions. [Public release checklist](../docs/PUBLIC_RELEASE.md) explains distribution without changing the backend's local-only design.

