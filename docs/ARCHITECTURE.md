# Architecture and design rationale

## 1. Scope

PlanForge helps one local operator turn a request into an engineering plan. It produces structured requirements, architecture alternatives, tasks, risks, estimated effort and evidence. It does not implement the proposed software or operate cloud resources. A design choice is a recommendation, not a deployment action.

## 2. Overall structure

~~~mermaid
flowchart TD
    C["CLI"] --> W["Workspace / RunManager"]
    B["Browser"] --> H["FastAPI + compiled React"]
    H --> W
    W --> A["Native planning runtime"]
    A --> L["Lehmus provider"]
    A --> R["Read-only knowledge index"]
    A --> V["Deterministic candidate checks"]
    W --> J[("Redacted execution database")]
    W --> M["Scoped MCP process"]
    M --> D[("Immutable project database")]
~~~

### Why a modular monolith?

One Python process owns managed operations and the same workspace boundary serves both CLI and HTTP. This avoids separate planning servers, message brokers, external database services and distributed state. The logical components are isolated through functions, typed structures and native middleware. A separate MCP subprocess provides a narrow protocol/authority boundary. We do not need independent deployment or horizontal scaling for the target local workload. A public multi-user service would require a different authentication and concurrency design.

## 3. Agent collaboration

~~~mermaid
flowchart LR
    U["Request + trusted capacity"] --> S["RequirementsEngineer"]
    S <-->|consult_architect| A["SoftwareArchitect"]
    A --> K["Knowledge search"]
    S <-->|consult_planner| P["ProjectPlanner"]
    P --> V["Validation / schedule"]
    S <-->|optional consult_critic| C["PlanCritic"]
    V --> F["Accepted candidate gate"]
    C --> F
    S --> F
    F --> O["Result or explicit failure"]
~~~

The RequirementsEngineer is a native Supervisor, not a fixed sequence of functions. It decides when to delegate, ask questions, revise or finish. Each specialist is a real framework Agent with its own local prompt and native tool list. All share the selected model endpoint. A full complete plan requires actual Architect and Planner participation and successful native validation, not just a plausible final answer.

The optional Critic is an evaluator–optimizer pattern: it receives the exact application-owned validated candidate and returns approve/revise feedback. A revision must be newly validated and reviewed. This adds cost and latency, so it is opt-in. The application enforces exact review association; the Critic is not a human judge or a proof of implementation correctness.

### Agent specifications and tool design

Read the [detailed agent reference](AGENT_REFERENCE.md) for every template field, each role's responsibilities, exact tool contracts, invocation examples and shared guardrails.

The [complete agent table](../README.md#complete-agent-specification) follows the eight fields of the course template. The [individual native tool tables](../README.md#tools-used-by-each-agent) explain each tool's exact model-facing input, purpose, output and guardrails. We deliberately expose only necessary capabilities to each role: the Architect alone can retrieve; the Planner alone can validate/publish through the application; the Supervisor coordinates and optionally reads the selected project; the Critic independently reviews with no direct tools. Project creation and saving are trusted host-only MCP operations. This separation limits both unsafe actions and unnecessary tool context.

### Trusted validation instead of trusting model text

Model outputs are untrusted proposals. Python validates required keys, types, finite estimates, IDs, dependency graph, coverage, capacity, citations and native publication evidence. The application sets status and renders final output. It does not accept a model-supplied success flag or fabricated trace. Optional scope fitting preserves mandatory work and necessary prerequisite closure. A capacity-fit result depends on estimates, not actual implementation cost.

## 4. Knowledge retrieval

The Architect can search local technical Markdown. Stable document/section identifiers, exact source URLs and per-run observed retrieval receipts prevent invented source membership. Sparse TF-IDF builds an immutable local index and ranks matching chunks by normalized lexical similarity. It is cheap and explainable and needs no embedding provider. It misses synonyms and out-of-corpus topics; source membership is different from claim entailment. The bundled corpus is deliberately small; optional imported documents are licensed and pinned, with separate setup and provenance checks.

## 5. Persistence and lifecycle

One active operation and a bounded queue are enforced by the manager and a stable POSIX workspace lease. This avoids concurrent writers, stale acceptance and duplicate planning across CLI and browser. Absolute provider deadlines and run limits apply through native middleware. Transport retry is bounded and limited to eligible pre-header failures; after a response starts, no replay. Explicit recovery starts a new linked attempt. Cancellation is cooperative; restart marks interrupted work rather than resuming it.

Project and diagnostic stores are separate SQLite databases because their ownership and retention differ. An accepted project revision is immutable and is written only through a trusted host-authorized native MCP operation. The execution journal may retain or omit observable payloads under configured quotas. Neither a journal artifact nor a historical Critic verdict authorizes a new write. See [data guide](DATA.md).

## 6. Presentation

React provides the dashboard, execution inspector and project roadmap. TypeScript consumes a generated contract from FastAPI's committed OpenAPI schema. The same-origin compiled application needs no separate runtime frontend service. During development, Vite provides a narrowly scoped local proxy. SSE reads ordered evidence; the browser never invokes the provider or MCP directly. Stable submission IDs and explicit consent separate command admission from completion. No persistent browser token or untrusted HTML rendering.

## 7. Technology and tradeoffs

| Choice | Reason | Limitation |
|---|---|---|
| Microsoft Agent Framework | Native agent-as-tool, middleware, observable calls | Provider compatibility and nondeterminism remain |
| Python | Simple typed validation, ecosystem, direct local testing | Local single-owner rather than distributed worker scaling |
| SQLite | Easy setup, transactional snapshots, no external database | Local filesystem and single-owner assumptions |
| TF-IDF | Fast, sparse, no external embeddings | Limited semantic matching and source coverage |
| React + FastAPI | Rich graph/evidence UI with typed local API | Two locked build toolchains |
| MCP stdio | Scope reads/writes and exclude provider credentials from subprocess | Not an OS sandbox |
| Multi-stage Docker | Small runtime, nonroot, reproducibility | Docker local network/volume management required |

Detailed historical ADRs and original design revisions remain in the [immutable engineering archive](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs). Current contracts and safety decisions are documented in [Contracts](CONTRACTS.md), [Security](SECURITY.md) and [Data](DATA.md).
