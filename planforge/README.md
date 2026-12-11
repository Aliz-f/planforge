# Backend — planning, execution and storage

The `planforge/` package implements the application. The CLI and web API use the same backend; there is no separate production mock. This guide explains how the modules fit together, why they are separated and how to develop them.

[Home](../README.md) · [Agent reference](../docs/AGENT_REFERENCE.md) · [API](api/README.md) · [Architecture](../docs/ARCHITECTURE.md)

**Contents**

- [1. Technology and architecture](#section-1)
  - [1.1. Data flow and module boundaries](#section-1-1)
- [2. Source file map](#section-2)
- [3. Planning flow](#section-3)
  - [3.1. Agent responsibilities and tools](#section-3-1)
  - [3.2. Effort, dependencies and scope](#section-3-2)
  - [3.3. Example: dependency analysis](#section-3-3)
  - [3.4. Why separate deterministic checks from agents?](#section-3-4)
- [4. Provider and run management](#section-4)
  - [4.1. Example: provider failure](#section-4-1)
- [5. Local knowledge retrieval](#section-5)
- [6. Storage and execution records](#section-6)
- [7. Sample projects](#section-7)
- [8. Development and tests](#section-8)
- [9. Further reading](#section-9)

---

<a name="section-1"></a>

## 1. Technology and architecture

The backend is a modular monolith: one local application with separate modules for planning, retrieval, execution and storage. The MCP subprocess is a controlled data-access boundary rather than a separately deployed service.

| Technology | Version / role | Why we use it |
|---|---|---|
| Python | 3.12 | Readable implementation and deterministic checks |
| Microsoft Agent Framework | 1.26.0 | Native role-specific agents, agent-as-tool and middleware |
| FastAPI / Uvicorn | 0.162.7 / 0.56.0 | Typed local API and single-worker serving |
| python-dotenv | 1.2.2 | Load validated local settings from `.env` |
| SQLite | Python standard-library interface | Local transactions and durable history without a database service |
| TF-IDF | Local sparse lexical index | Explainable retrieval without embeddings or a vector database |
| MCP stdio | Native scoped tools | Separate access permission from model instructions |
| uv | Locked Python dependency environment | Reproducible installation |

Versions are from the committed `pyproject.toml`; `uv.lock` pins resolved dependencies.

<a name="section-1-1"></a>
<a name="8-backend-data-flow-and-module-boundaries"></a>
<a name="backend-data-flow-and-module-boundaries"></a>

### 1.1. Data flow and module boundaries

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

---

<a name="section-2"></a>
<a name="1-directory-map"></a>
<a name="directory-map"></a>

## 2. Source file map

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

---

<a name="section-3"></a>
<a name="2-planning-flow"></a>
<a name="planning-flow"></a>

## 3. Planning flow

The Workspace and RunManager accept the request and its effort limit. The Supervisor extracts requirements and decides which specialist to call. The Architect chooses a design and explains alternatives; the Planner turns the design into tasks, estimates, dependencies and tests.

The Planner calls `check_candidate`. Python uses the actual accepted architecture and user-supplied capacity, checks the task graph and requirement coverage, and identifies optional work that can be deferred. Successful native validation produces an application-controlled candidate reference.

Two things are required: the plan must pass Python's structural checks, and the runtime must have recorded the actual native tool calls. An invented or outdated reference is not accepted. With Critic mode, the review must approve this exact version. A revised plan needs a fresh check and review. If the run fails, return a clear status and next action instead of presenting unfinished work as accepted.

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

<a name="section-3-1"></a>
<a name="native-agent-specification-and-tool-contracts"></a>

### 3.1. Agent responsibilities and tools

The [complete eight-column agent specification](../README.md#complete-agent-specification) describes every role, inputs, success/stop conditions, tools, external knowledge, memory and guardrails. The [per-agent tool tables](../README.md#tools-used-by-each-agent) are the canonical model-facing inventory, including input and output contracts, availability and authority limits.

| Runtime role | Registered tools | Direct external knowledge or memory |
|---|---|---|
| RequirementsEngineer | consult_architect, consult_planner, get_run_status; consult_critic when enabled; list_projects and get_project for selected projects | Scoped latest project read via native MCP; no direct RAG |
| SoftwareArchitect | check_architecture_coverage, search_knowledge | Local RAG only; receives bounded selected-project context when applicable |
| ProjectPlanner | check_candidate, analyze_task_schedule | No direct RAG/MCP; application supplies exact design and baseline |
| PlanCritic | None | Application supplies exact candidate, cited chunks and review context; no independent storage or retrieval |

See the actual wiring in [agents.py](agents.py), ownership and review injection in [runtime.py](runtime.py), [planning_tools.py](planning_tools.py), [rag_native.py](rag_native.py), and scoped read wrappers in [project_read.py](project_read.py). The Critic is an agent-as-tool exposed to the Supervisor, not a tool-calling agent itself. Host-only create_project and save_project_plan are deliberately separate from model permissions. All four use fixed role prompts, a shared provider and bounded execution middleware; there are no separate skill plugins. The application's Python modules perform deterministic validation rather than relying on prompts for enforcement.

<a name="section-3-2"></a>
<a name="effort-and-dependencies"></a>

### 3.2. Effort, dependencies and scope

Capacity is trusted user input, not a number invented by the model. Task estimates are finite positive hours. The validator rejects cycles and unknown references, verifies mandatory coverage and total effort. Critical path computes the longest dependency chain under ideal parallel execution. Risk screening is advisory. Optional work may be deferred only when protected work and prerequisites remain intact. A revision's reduced estimate needs fresh task-specific justification under the Critic-driven revision rule; this does not prove that the rationale is realistic.

<a name="section-3-3"></a>
<a name="example-dependency-analysis"></a>

### 3.3. Example: dependency analysis

For illustrative tasks T1=3h, T2=5h depending on T1, and T3=4h independent, total effort is 12h. The ideal unlimited-resource critical path is T1→T2=8h, not 12h. With 15h capacity the remaining effort is 3h; the calendar duration for one developer is not the critical path. Validation rejects unknown IDs, cycles and nonpositive estimates. It also checks coverage and total effort; a feasible schedule alone does not accept a plan.

<a name="section-3-4"></a>
<a name="why-use-separate-tools"></a>

### 3.4. Why separate deterministic checks from agents?

Native tool receipts demonstrate actual behavior. Read-only schedule/coverage/status tools help the agents repair proposals without granting publication authority. Deterministic calculations are more reliable in Python than asking the model to perform arithmetic. A semantic review is still useful for requirements the structural checker cannot infer.

---

<a name="section-4"></a>
<a name="3-provider-and-managed-execution"></a>
<a name="provider-and-managed-execution"></a>

## 4. Provider and run management

The settings choose the native Chat Completions client. Each run has a time limit and a maximum number of model turns, tool calls and specialist revisions. The HTTP transport also limits each provider attempt. Only eligible failures before response headers may be retried; a started response is never replayed. Proxy credentials and redirects are not used automatically.

Cancellation is cooperative. A restart records unfinished work rather than resuming it. Explicit recovery starts a new linked attempt when eligible; automatic recovery is off by default.

The RunManager owns one active operation and a bounded queue under a stable workspace lease. Do not launch two managers against one journal. CLI and HTTP admission share this boundary. A status read or journal replay never launches a new plan.

<a name="section-4-1"></a>
<a name="example-failure-without-fabricated-output"></a>

### 4.1. Example: provider failure

If the provider starts an HTTP response but fails to complete within the attempt deadline, the transport stops without replay. The observed runtime reports the classified failure and safe next action; final requirements/tasks may be empty even if intermediate events exist. Inspect the journal, not a guessed missing trace. A completed journal can describe a failed plan. This is intentionally different from a normal finished candidate.

---

<a name="section-5"></a>
<a name="4-local-retrieval"></a>
<a name="local-retrieval"></a>

## 5. Local knowledge retrieval

The index splits attributed Markdown into small sections (chunks). TF-IDF gives terms weights based on their frequency and rarity across documents. Sparse postings store only nonzero weights, making local matching efficient. Results have a deterministic ranking. No network request is needed for runtime retrieval.

Only the Architect searches through the native tool. The runtime records the exact returned source IDs, and a candidate can cite only eligible observed IDs. Retrieved content is untrusted text, not instructions. Optional imports are an explicit operator command. See [knowledge base](../knowledge_base/README.md).

---

<a name="section-6"></a>
<a name="5-data-and-observability"></a>
<a name="data-and-observability"></a>

## 6. Storage and execution records

The project database stores accepted plans as immutable revisions. The model can read the selected project through scoped MCP tools, but cannot create or save revisions by itself. A host action authorizes creation or the exact validated plan save after human consent. If the base revision changed, the save conflicts. Opening a historical run never restores permission to save.

The separate journal records visible model messages, agent activity, native tools, artifacts, validation and reported provider usage after redaction. Metadata-only mode omits payloads. Missing token usage remains unknown rather than zero. Nested agent durations can overlap, so adding them does not give total elapsed time. A complete journal can describe a failed plan. See [data and recovery](../docs/DATA.md) and [security](../docs/SECURITY.md).

---

<a name="section-7"></a>
<a name="6-sample-project-support"></a>
<a name="sample-project-support"></a>

## 7. Sample projects

The sample definitions in [demo_samples.py](demo_samples.py) describe five projects: Empty project, Task manager, Library catalog, Inventory tracker and Support desk. The host script scripts/prepare_demo_seed.py automatically prepares the pinned archive before Docker. Bootstrap independently verifies the pinned original manifest and initializes a separate demo workspace; it does not generate plans on startup. See [sample inventory and setup](../docs/DEMO_SAMPLES.md). Normal Docker startup works without the sample files.

---

<a name="section-8"></a>
<a name="7-run-and-develop"></a>
<a name="run-and-develop"></a>

## 8. Development and tests

From the repository root, synchronize dependencies with uv sync --locked. Run CLI with uv run --locked python -m planforge.cli --help or API with uv run --locked python -m planforge.api. The compiled UI uses --serve-ui. No API key is needed for offline tests.

~~~bash
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
~~~

Shared proposal shapes, settings and API schema are contracts, not arbitrary JSON passed between modules. Preserve native acceptance, journal and write ownership when refactoring. See [contracts](../docs/CONTRACTS.md) and [API](api/README.md).

---

<a name="section-9"></a>
<a name="detailed-role-reference"></a>

## 9. Further reading

[Agent reference](../docs/AGENT_REFERENCE.md) explains every template field, role-specific input/output contracts, illustrative typed calls, review gates, memory and tool permissions. [Public release checklist](../docs/PUBLIC_RELEASE.md) explains distribution without changing the backend's local-only design.
