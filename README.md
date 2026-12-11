# PlanForge

**AI-assisted software planning, from the first idea to a saved project roadmap.**

PlanForge is a local workspace for planning software before implementation. Describe what you want to build and how much development time you have. A team of AI agents proposes requirements, architecture, tasks, dependencies, estimates and risks. Review the plan, inspect the actual execution and save an accepted version to continue later.

![PlanForge project dashboard — Figma design](docs/images/dashboard-projects.png)

*Original [Figma design](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-51). Screenshots in this guide are design exports with synthetic data, not measured live application output.*

**Start here:** [Normal Docker](#run-without-samples--normal-workspace) · [Docker with samples](#run-with-samples--demo-workspace) · [Agent reference](docs/AGENT_REFERENCE.md) · [Component guides](docs/README.md)

**Contents**

- [1. What PlanForge does](#section-1)
  - [1.1. Key concepts](#section-1-1)
- [2. Quick start](#section-2)
  - [2.1. Docker installation](#section-2-1)
    - [2.1.1. Run without samples — normal workspace](#section-2-1-1)
    - [2.1.2. Run with samples — demo workspace](#section-2-1-2)
    - [2.1.3. Stop the normal workspace](#section-2-1-3)
  - [2.2. Native installation](#section-2-2)
- [3. Configuration](#section-3)
  - [3.1. Provider credentials and model](#section-3-1)
  - [3.2. Main environment variables](#section-3-2)
- [4. Using the application](#section-4)
  - [4.1. Dashboard: projects and runs](#section-4-1)
  - [4.2. Create a new plan](#section-4-2)
  - [4.3. Inspect the agents at work](#section-4-3)
  - [4.4. Review the project roadmap](#section-4-4)
  - [4.5. Save an accepted plan](#section-4-5)
  - [4.6. Continue a project](#section-4-6)
  - [4.7. Settings, history and exports](#section-4-7)
- [5. Command-line usage](#section-5)
  - [5.1. Generate and inspect](#section-5-1)
  - [5.2. Export plans and journals](#section-5-2)
  - [5.3. Create and save a project](#section-5-3)
- [6. Architecture and design choices](#section-6)
  - [6.1. System architecture and technology stack](#section-6-1)
  - [6.2. Complete agent specification](#section-6-2)
  - [6.3. Tools used by each agent](#section-6-3)
    - [6.3.1. RequirementsEngineer tools](#section-6-3-1)
    - [6.3.2. SoftwareArchitect tools](#section-6-3-2)
    - [6.3.3. ProjectPlanner tools](#section-6-3-3)
    - [6.3.4. PlanCritic tools](#section-6-3-4)
    - [6.3.5. Trusted host-only MCP operations (not agent tools)](#section-6-3-5)
- [7. Knowledge and project memory](#section-7)
  - [7.1. How the three data sources differ](#section-7-1)
- [8. Testing and measured results](#section-8)
  - [8.1. What these numbers mean](#section-8-1)
- [9. Development guide](#section-9)
  - [9.1. Start the development servers](#section-9-1)
  - [9.2. Run checks before contributing](#section-9-2)
- [10. Documentation map](#section-10)
- [11. Public source and release](#section-11)

---

<a name="section-1"></a>
<a name="what-planforge-does"></a>

## 1. What PlanForge does

| Capability | What it means for you |
|---|---|
| Requirements engineering | Extract mandatory, desirable and optional features from your request; state assumptions and ask bounded clarification questions when enabled. |
| Architecture design | Propose a suitable pattern, components and technology stack, compare alternatives and explain tradeoffs. |
| Grounded recommendations | Search a local technical knowledge base and attach the sources actually retrieved by the Architect. |
| Development planning | Build tasks, dependencies, acceptance criteria and effort estimates; calculate critical path and remaining capacity. |
| Scope control | Try to fit optional work into the available effort without removing mandatory work or necessary prerequisites. |
| Independent review | Optionally ask a separate Critic agent to review the exact validated candidate and request corrections. |
| Execution inspection | View actual agent activity, messages, tools, review changes, retrieval evidence and observed metrics. |
| Persistent projects | Explicitly save accepted plans as immutable revisions and continue from the latest saved version. |
| Export | Download plans as Markdown, JSON or task CSV, and separately export diagnostic execution records. |

**What PlanForge does not do:** it does not build the proposed application, run generated code, install infrastructure or deploy projects. It checks the structure of a plan and whether the estimated hours fit the available effort. That does not prove that the estimates are realistic or that the proposed software is secure.

<a name="section-1-1"></a>

### 1.1. Key concepts

| Term | Simple explanation |
|---|---|
| Agent | A model with a specific role, instructions and tools |
| Candidate | A proposed plan that still needs application checks |
| Capacity | The total hours available for development |
| Revision | A saved, immutable version of an accepted plan |
| RAG | Retrieval-Augmented Generation: find relevant local technical text before making a recommendation |
| MCP | Model Context Protocol: a standard interface for controlled access to project data |
| Journal | A separate record of what actually happened during a run |

---

<a name="section-2"></a>
<a name="quick-start"></a>

## 2. Quick start

<a name="section-2-1"></a>
<a name="option-a--docker-recommended-for-using-the-web-app"></a>

### 2.1. Docker installation

Requirements: Docker Engine 28 or later, Docker Compose v2 with --wait support, a trusted local Linux/POSIX environment. The first build needs access to pinned base images and dependencies.

~~~bash
git clone https://github.com/Aliz-f/planforge.git
cd planforge
test -f .env || cp .env.example .env
~~~

Choose normal or demo mode below. After startup, open the printed address (usually http://127.0.0.1:8501). The launcher builds the image, starts the container and waits until the application is ready. Use `bash start.sh --no-build` to reuse an existing image. The service is available only on your own machine. Until the source is published, cloning requires authorized repository access.

You can create empty projects and inspect existing saved data without a model key. To generate a real plan, configure Lehmus and connect to the University of Oulu network/VPN.

<a name="section-2-1-1"></a>
<a name="run-without-samples--normal-workspace"></a>

#### 2.1.1. Run without samples — normal workspace

~~~bash
bash start.sh
~~~

A fresh normal volume starts empty, ready for your own projects. A later launch reopens the existing normal volume rather than resetting it. No sample seed is required. This is the recommended mode for everyday use and for a fresh clone.

<a name="section-2-1-2"></a>
<a name="run-with-samples--demo-workspace"></a>

#### 2.1.2. Run with samples — demo workspace

PlanForge also supports a separate Docker demo with five previously generated real sample projects and their history. To use it, you need an authorized local copy of the exact reviewed seed (`manifest.json`, `project.sqlite3`, `execution.sqlite3`). It is **not included in Git or the Docker image** and has not been cleared for redistribution. Do not expect demo mode to work with only a fresh clone. A future reviewed sample asset can be distributed through [GitHub Releases](https://github.com/Aliz-f/planforge/releases); no approved sample download exists yet. See [release and sample packaging instructions](docs/PUBLIC_RELEASE.md). Follow the [demo seed setup](docs/DEMO_SAMPLES.md#owner-local-docker-demo) to verify and prepare the private read-only mount.

~~~bash
# Stop the normal mode if it uses the same port
docker compose -p planforge -f compose.yml stop
# Use the actual absolute path of your verified, readable seed copy
export PLANFORGE_DEMO_SEED=/absolute/path/to/verified-seed-copy
LEHMUS_API_KEY= bash start.sh --demo
~~~

The launcher uses `planforge-demo`, a separate Compose project and data volume. On the first launch it checks the seed and copies the approved records into the new volume. Later launches reuse that volume. Keep the seed mount configured even after initialization.

The empty API-key override allows browsing without a model call. To create a new plan, configure a valid key and omit the override. Both modes use the same local port by default, so stop the other mode first or configure different ports.

<a name="section-2-1-2-1"></a>
<a name="what-is-included-in-the-sample-workspace"></a>

##### 2.1.2.1. Sample project inventory

| Sample project | Stable project ID | Saved revisions | What the sample demonstrates |
|---|---|---:|---|
| Empty project | `demo-01-empty` | 0 | A newly created project with no accepted plan; start planning from an empty baseline. |
| Task manager | `demo-02-tasks` | 1–2 | Flask/SQLite task creation and listing; continue with mandatory keyword search and tests. |
| Library catalog | `demo-03-library` | 1–3 | Flask/SQLite book catalog; add title search, then lending and return status. |
| Inventory tracker | `demo-04-inventory` | 1–4 | Flask/SQLite item registration/listing; add stock adjustments with validation, in-app low-stock alerts and CSV export. |
| Support desk | `demo-05-support` | 1–5 | Flask/SQLite support tickets; add priority/status, assignment, search/filtering and an open/resolved summary. |

Every project also has its original empty revision 0. Together the reviewed seed contains **5 projects, 19 immutable snapshots (5 empty + 14 accepted plans), 10 additive revision transitions and 35 execution/operation journals**. The final historical generation batch had 14 accepted Critic-approved plans out of 16 planning attempts (one incomplete and one provider timeout). The samples include actual recorded native agent/tool activity, validation, review, saved revisions and source evidence where present. They are planning records, not five implemented Flask applications. Historical records are inspectable and exportable without a model key; a new continuation or plan requires live provider access.

Use Projects to inspect current or prior revisions and compare the changes; use Runs and Execution Studio to read actual recorded activity and metrics. The historical records cannot be saved again merely by opening them. Sample startup does not regenerate plans or call the provider.

| Mode | Command | Compose project | Data |
|---|---|---|---|
| Without samples | `bash start.sh` | `planforge` | Fresh empty normal volume, or your existing projects |
| With samples | `bash start.sh --demo` | `planforge-demo` | Existing reviewed seed required; separate demo volume |

Both support `--no-build` to reuse an existing image. Stop the demo using `docker compose -p planforge-demo -f compose.yml -f compose.demo.yml stop`. Keep `PLANFORGE_DEMO_SEED` configured for Compose commands. Neither mode should delete the other's data; never use `down --volumes` for routine shutdown.

<a name="section-2-1-3"></a>
<a name="stop-the-normal-workspace"></a>

#### 2.1.3. Stop the normal workspace

~~~bash
# Stop the application but keep its data
docker compose -p planforge -f compose.yml stop
# Remove containers/network but keep the named data volume
docker compose -p planforge -f compose.yml down
~~~

Do not use down --volumes on a workspace you want to keep. See [deployment and storage](docs/DEPLOYMENT.md).

<a name="section-2-2"></a>
<a name="option-b--run-directly-on-your-computer"></a>

### 2.2. Native installation

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Node.js 22 (22.16.0 and npm 10.9.2 are the pinned build environment). Python must be 3.12. Run from the repository root:

~~~bash
uv python install 3.12
uv sync --locked
test -f .env || cp .env.example .env
(cd frontend && npm ci && npm run build && npm run verify:production)
uv run --locked python -m planforge.api --serve-ui
~~~

Open http://127.0.0.1:8501 or the configured port. FastAPI serves the compiled React application and API on the same origin. Stop the service before using a managed CLI command against the same journal. The native workspace and Docker volume are separate; switching launch mode does not move your data.

---

<a name="section-3"></a>
<a name="configure-your-environment"></a>

## 3. Configuration

<a name="section-3-1"></a>
<a name="set-up-lehmus"></a>

### 3.1. Provider credentials and model

Edit your own ignored .env file, never the tracked .env.example. For live planning use a valid course API key and a supported model on the university network/VPN:

~~~dotenv
LEHMUS_API_KEY=
LEHMUS_BASE_URL=https://api.lehmus-ai.oulu.fi/v1
LEHMUS_MODEL=jwwqblcgkizlhxjjbkcp
LEHMUS_API_MODE=chat_completions
~~~

The empty key above is a placeholder. Enter your own key privately. The default model is the provisional replacement that passed native text, function and nested-agent smoke checks. Availability can change; a passing smoke test is not a guarantee of successful full planning. Managed execution uses Chat Completions, not Responses. Set an alternative model only after checking compatibility. There is no automatic model fallback.

<a name="section-3-2"></a>
<a name="main-settings"></a>

### 3.2. Main environment variables

| Setting | Default | Why it matters |
|---|---|---|
| PLANFORGE_RUN_TIMEOUT_SECONDS | 180 | Overall execution deadline |
| PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS | 45 | Deadline for each provider attempt |
| PLANFORGE_MAX_PROVIDER_RETRIES | 2 | Shared bounded transport retry budget |
| PLANFORGE_MAX_TOOL_CALLS | 16 | Limits native calls, including delegations |
| PLANFORGE_MAX_MODEL_TURNS | 40 | Limits model turns across agents |
| PLANFORGE_MAX_REVISIONS | 2 | Bounds specialist corrections and validation |
| PLANFORGE_RAG_TOP_K | 3 | Default number of retrieved chunks |
| PLANFORGE_JOURNAL_MODE | detailed | Observable evidence; metadata mode omits payloads |
| PLANFORGE_UI_PORT | 8501 | Local browser/API port |
| PLANFORGE_AUTO_RETRY_RUN | false | No automatic workflow recovery by default |

Shell variables take precedence over .env; application settings have validated ranges. Restart the service after changing settings. Docker fixes the corpus and database paths inside its own workspace; it does not read arbitrary host paths. See [all settings and their ranges](docs/CONFIGURATION.md). Never paste your key, rendered Compose environment, or unreviewed logs into a public issue.

---

<a name="section-4"></a>
<a name="using-the-application"></a>

## 4. Using the application

<a name="section-4-1"></a>
<a name="1-dashboard-projects-and-runs"></a>
<a name="dashboard-projects-and-runs"></a>

### 4.1. Dashboard: projects and runs

A **project** is a named place to store your plans, not an actual code repository or running application. Create a project using a unique ID and a readable name. It starts at revision 0 (no accepted plan).

| View | What you find there |
|---|---|
| Projects | Saved projects and their latest accepted plans |
| Runs | Recorded executions, including failures |

Opening a historical record does not call an AI model.

<a name="section-4-2"></a>
<a name="2-create-a-new-plan"></a>
<a name="create-a-new-plan"></a>

### 4.2. Create a new plan

![New plan form — Figma design](docs/images/new-plan.png)

Choose Standalone to explore an idea without a persistent project, or Existing project to plan a new revision. Write your goal, mandatory features, optional features, constraints and effort in hours. For example:

> Plan a local task manager for one developer. It must support login, secure password hashing, per-user CRUD, SQLite persistence, negative authorization tests and a README. Notifications are optional. Keep the architecture simple.

Enter 40 hours as the available effort. This is the estimated time a developer can spend building the proposed software, not the time the model has to answer.

| Option | Meaning |
|---|---|
| Critic | Ask a separate agent to review the validated plan |
| Clarification | Let the Supervisor ask focused questions in eligible standalone runs |
| Detailed journal | Record visible messages, tools and artifacts, after redaction |
| Metadata journal | Record activity while omitting detailed payloads |

The operator's capture policy still applies. Selected-project continuation does not support interactive clarification or automatic recovery of the whole workflow.

Click Generate plan once. Admission means the request was accepted into the execution lifecycle, not that a complete plan already exists.

<a name="section-4-3"></a>
<a name="3-inspect-the-agents-at-work"></a>
<a name="inspect-the-agents-at-work"></a>

### 4.3. Inspect the agents at work

![Execution Studio overview — Figma design](docs/images/execution-overview.png)

Execution Studio shows what happened during planning. It displays recorded activity, not an invented explanation of the model's hidden reasoning.

| Tab | What to inspect |
|---|---|
| Overview | Run status, agent activity and recorded metrics |
| Event stream | Events in actual order |
| Messages | Captured visible model and tool messages |
| Tools | Real native tool calls, results and retrieved sources |
| Changes | Candidate revisions, rejected proposals and review feedback |
| Metrics | Recorded duration, counts and reported tokens |
| Export | Diagnostic records from finished runs |

![Tools and retrieved sources — Figma design](docs/images/execution-tools.png)

During a run, the interface may offer cancellation or clarification controls. Cancellation is cooperative; the provider may still finish an upstream request. A retry is a new bounded attempt, not a replay of earlier side effects. Missing evidence is displayed as unavailable rather than replaced with synthetic data. Historical runs are read-only.

<a name="section-4-4"></a>
<a name="4-review-the-project-roadmap"></a>
<a name="review-the-project-roadmap"></a>

### 4.4. Review the project roadmap

![Roadmap — Figma design](docs/images/roadmap.png)

A completed candidate can be inspected in Project Roadmap. Review the task dependency graph, effort estimates, requirements, architecture and alternatives, risks and any Critic findings. The critical path is an ideal schedule assuming unlimited parallel resources; it is not a delivery date. A plan that cannot be accepted may instead finish as incomplete, infeasible or error. Do not treat an unvalidated or partially generated candidate as an accepted roadmap.

<a name="section-4-5"></a>
<a name="5-save-an-accepted-plan"></a>
<a name="save-an-accepted-plan"></a>

### 4.5. Save an accepted plan

![Explicit save and export — Figma design](docs/images/save-plan.png)

Generating a plan does not automatically save it. For an eligible live plan linked to a selected project:

1. Review the accepted plan, estimates and any review findings.
2. Give explicit consent and click **Save revision**.
3. Check the recorded operation outcome.

The server checks that the current project revision has not changed and that this is the exact validated candidate. Only then does it authorize the MCP write. A save can be committed, rejected, cancelled, failed or uncertain. If the connection drops, check the actual revision before trying again.

~~~mermaid
flowchart LR
    A["Project revision 0"] --> B["Generate and review"]
    B --> C{"Valid live candidate + consent?"}
    C -->|No| D["No saved revision"]
    C -->|Yes| E["Save revision 1"]
    E --> F["Continue from revision 1"]
    F --> G["Review and save revision 2"]
    E -. "Revision 1 remains unchanged" .-> G
~~~

The new immutable revision contains the accepted requirements, architecture, tasks, assumptions, decisions and relevant source/run linkage. Earlier revisions are not overwritten. Standalone plans can be exported; choose a project before generating if you intend to persist a revision. Historical exports and reopening a run never grant save authority.

<a name="section-4-6"></a>
<a name="6-continue-a-project"></a>
<a name="continue-a-project"></a>

### 4.6. Continue a project

![Revision comparison — Figma design](docs/images/revision-comparison.png)

From Projects, choose **Continue latest revision** and describe the new mandatory or optional work. The Supervisor loads the actual latest accepted plan through a read-only MCP tool.

Continuation adds work to the existing plan. Earlier requirement records, decisions, architecture pattern and existing technologies are protected. Compare revisions to inspect changed tasks, estimates and acceptance criteria. The saved history tells you what changed; it does not prove that every change is a good decision.

<a name="section-4-7"></a>
<a name="7-settings-history-and-exports"></a>
<a name="settings-history-and-exports"></a>

### 4.7. Settings, history and exports

![Settings and help — Figma design](docs/images/settings.png)

Settings displays safe effective configuration and journal controls. Credentials and private paths are never exposed to the browser. Review and explicitly confirm journal deletion/purge; project revisions are a separate store. Export usable plans separately from diagnostic journals. Treat all exports as private, even after redaction. See [frontend guide](frontend/README.md) for screen-by-screen details.

---

<a name="section-5"></a>
<a name="command-line-usage"></a>

## 5. Command-line usage

Use the same backend without opening the browser. Run from the repository root with the locked Python environment.

<a name="section-5-1"></a>

### 5.1. Generate and inspect

The CLI shares the same runtime as the web app. Use a synced Python environment; real requests need a key and working provider connection. Stop any other manager using the same journal.

~~~bash
# Real native planning request
uv run --locked python -m planforge.cli --sample
uv run --locked python -m planforge.cli --request "Plan a local task manager with login and CRUD" --capacity-hours 40 --critic
# Opt-in clarification, for standalone use
uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60
# Inspect history without model calls
uv run --locked --offline python -m planforge.cli --journal-list
~~~

<a name="section-5-2"></a>

### 5.2. Export plans and journals

For export, choose a new path; existing files are not overwritten:

~~~bash
mkdir -p outputs
uv run --locked python -m planforge.cli --sample --format json --output outputs/plan.json
uv run --locked --offline python -m planforge.cli --journal-show RUN_ID --output outputs/run.json
~~~

<a name="section-5-3"></a>

### 5.3. Create and save a project

Create a project and explicitly save a reviewed accepted result:

~~~bash
uv run --locked --offline python -m planforge.cli --project-create example --project-name "Example project"
uv run --locked python -m planforge.cli --project example --sample --critic --save
uv run --locked --offline python -m planforge.cli --project-show example --revision 1
~~~

Use an unused ID. Type SAVE only after reviewing the live result. The sample flag makes a real provider call; it is not a prerecorded answer. Exit codes: 0 complete, 2 incomplete/infeasible or invalid usage, 1 execution/export error, 130 interrupted. More examples: [examples](examples/README.md).

---

<a name="section-6"></a>
<a name="architecture-and-design-choices"></a>

## 6. Architecture and design choices

<a name="section-6-1"></a>
<a name="a-modular-monolith-with-native-ai-agents"></a>

### 6.1. System architecture and technology stack

~~~mermaid
flowchart TB
    UI["React browser"] --> API["FastAPI / typed REST and SSE"]
    CLI["Python CLI"] --> W["Shared workspace"]
    API --> W
    W --> RM["Single RunManager"]
    RM --> S["RequirementsEngineer"]
    S <-->|native agent-as-tool| A["SoftwareArchitect"]
    S <-->|native agent-as-tool| P["ProjectPlanner"]
    S <-->|optional review| C["PlanCritic"]
    A --> R["Local TF-IDF knowledge"]
    P --> V["Deterministic validation"]
    S -. model calls .-> L["Lehmus Chat Completions"]
    A -. model calls .-> L
    P -. model calls .-> L
    C -. model calls .-> L
    RM --> J[("Execution journal")]
    RM --> M["Scoped MCP subprocess"]
    M --> D[("Project revisions")]
~~~

We chose a modular monolith because the application is a trusted local, single-user workspace. Keeping one application owner avoids distributed locks, service discovery and unnecessary network hops. Modules still separate planning, retrieval, storage, observability and presentation, so each part can be tested independently. The MCP subprocess is an intentional trust boundary, not a separately deployed microservice.

The Supervisor can delegate to actual Microsoft Agent Framework agents rather than a fixed sequence of raw LLM calls. The Architect, Planner and optional Critic have different roles and instructions but use the same configured model. The application, not the LLM, owns validation and the final outcome.

| Technology | Reason |
|---|---|
| Python 3.12, Microsoft Agent Framework 1.26.0 | Native role-specific agents, function calling, agent-as-tool and middleware |
| FastAPI / Uvicorn | Typed local HTTP boundary; generated OpenAPI and streaming evidence |
| React 19, TypeScript, Vite | Structured interactive dashboard, typed client and reproducible build |
| SQLite | Local durable persistence without an external database service; separate project and journal stores |
| Sparse TF-IDF | Fast explainable offline retrieval without an embedding service or vector database |
| MCP stdio | Explicit scoped project operations through a native tool protocol |
| Docker Compose | Repeatable isolated local deployment with persistent volumes |
| uv.lock / package-lock.json | Reproducible locked Python and frontend dependencies |

See [architecture and design rationale](docs/ARCHITECTURE.md) and [backend guide](planforge/README.md).

<a name="section-6-2"></a>
<a name="complete-agent-specification"></a>

### 6.2. Complete agent specification

For individual role walkthroughs, full input/output shapes, diagrams and worked examples, see the [detailed agent reference](docs/AGENT_REFERENCE.md).

The table follows the eight fields in the course agent-specification template. Each agent is a native Microsoft Agent Framework agent with a distinct role and prompt. All use the configured Lehmus model; they are not four separate model providers.

| Agent | Purpose / responsibility | Inputs | Success / stop criteria | Capabilities: tools, skills, MCP | External knowledge (e.g., RAG)? | Memory? | Guardrails? |
|---|---|---|---|---|---|---|---|
| **RequirementsEngineer** (Supervisor) | Understand the request; extract stable requirement IDs and priorities; coordinate architecture, planning and optional review; decide when to clarify, revise or finish. | Original request, trusted effort capacity, mode options, clarification history when enabled, actual specialist results and run status; selected-project context when applicable. | Select an actually published, validated candidate with successful native Architect and Planner evidence; if Critic enabled, require approval of that exact candidate. Stop with a truthful notice if constraints, missing context or budgets prevent completion; application assigns final status. | Native agent-as-tool: `consult_architect`, `consult_planner`, optional `consult_critic`. Advisory `get_run_status`. Selected-project read-only MCP wrappers: `list_projects`, `get_project`. No separate skill plugin. | No direct retrieval tool. Receives the Architect's attributed design and actual source linkage through the workflow. | Current run context; optional clarification history and scoped latest saved project via MCP. No unrestricted long-term agent memory. | Exact one-field delegation arguments; mandatory requirements cannot be downgraded; selected baseline must load before continuation; bounded calls/turns/revisions; no arbitrary writes, forged acceptance or model-controlled capacity. |
| **SoftwareArchitect** | Choose the simplest suitable architecture, components and technologies; explain rationale/tradeoffs and compare alternatives. | Full requirement records, assumptions, constraints, capacity and focused correction; application-supplied selected-project baseline and eligible retained current-run source evidence when applicable. | Return valid complete Architecture JSON; map mandatory IDs, preserve applicable baseline, include two distinct alternatives (validator permits three) and only actually observed source IDs. Stop or return a corrected design within budget; invalid design is not accepted. | `check_architecture_coverage` and `search_knowledge`; no direct MCP, file or execution tool. No separate skill plugin. | Yes: native local TF-IDF retrieval of attributed Markdown chunks. No web browsing at runtime. | Current invocation and bounded application-supplied project baseline/current-run evidence; no own persistent store. | Strict architecture schema, reference/coverage validation, citation membership, scoped retrieval query/result checks, fixed tool ownership and revision limits. Retrieved text is untrusted. |
| **ProjectPlanner** | Turn the chosen architecture into actionable tasks, estimates, dependencies, tests and acceptance criteria; preserve required scope. | Full requirement records, assumptions, constraints, trusted capacity and exact accepted architecture; selected-project baseline and prior candidate/review feedback when applicable. | Actual `check_candidate` must succeed; return exactly `{"publish":true}` so the application publishes the checked candidate. If blocked by coverage, dependencies, capacity or limits, request correction or return a reason/next-action notice. | `check_candidate` and `analyze_task_schedule`; no direct retrieval, MCP or write tool. No separate skill plugin. | No direct RAG search. Works from the accepted architecture and its source IDs; Python attaches trusted whether cited IDs were actually retrieved. | Current invocation, exact supplied architecture, baseline/revision context; no independent persistent memory. | Strict typed arguments; positive finite estimates, valid acyclic dependencies, all mandatory coverage; protected scope and estimate-revision checks; trusted capacity; no self-issued publication or arbitrary writes. |
| **PlanCritic** (optional) | Independently assess quality of the proposed plan, original requirement coverage, security, dependencies, estimate plausibility, scope and tests. | Exact application-supplied validated candidate, original request, clarification history, trusted capacity, schedule analysis, advisory risks and associated retrieved evidence; focused correction/previous format errors if applicable. | Return valid approve/revise JSON with summary and at most five findings using actual IDs. Approve only without major issues; revise requires at least one major finding. Approval applies only to the exact candidate; any replacement must be validated and reviewed again. Stop within bounded review attempts. | No direct tools, skills or MCP. Exposed as `consult_critic` to the Supervisor only when enabled. | No search tool. Receives exact cited chunks supplied by the application and checks whether they support the design. | Review context for the current candidate only; no independent persistent memory or project access. | Strict review schema, valid task/requirement IDs, bounded finding length/count, exact candidate association, no extra authority or claims of executed tests. Advisory semantic approval, not proof of correctness. |

Three agents and seven registered model-visible tools are used by default. Enabling the Critic adds one agent and one Supervisor tool. Selected-project mode adds two read-only MCP wrappers, giving nine tools without the Critic or ten with it. These are counts of registered tools, not counts of calls made in a run. Role prompts act as instructions, not independent skill plugins.

<a name="section-6-3"></a>
<a name="tools-used-by-each-agent"></a>

### 6.3. Tools used by each agent

Tools are native framework functions or native agents exposed as tools. Each row describes the exact model-facing inputs, the result and why the tool exists. A read-only diagnostic does not establish candidate acceptance.

<a name="section-6-3-1"></a>
<a name="requirementsengineer-tools"></a>

#### 6.3.1. RequirementsEngineer tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| `consult_architect` | Native agent-as-tool; always registered | `task: string` containing requirements with IDs/priorities, assumptions, constraints and capacity | Delegates design to SoftwareArchitect; returns application-checked architecture envelope or rejection/remaining attempts. Separates architecture from requirements extraction. | Exactly one nonblank task field; preserve actual requirement mappings; bounded specialist attempts. |
| `consult_planner` | Native agent-as-tool; always registered | `task: string` with full requirements, assumptions, selected design, constraints, capacity and focused revision | Delegates roadmap to ProjectPlanner; returns actual publication envelope or rejection notice. | Requires accepted architecture first; exact architecture injected by host; publication bound to successful actual validation, not model text. |
| `get_run_status` | Read-only Python advisory function; always registered | Empty object (no arguments) | Remaining deadline, model turns, tool/delegation/validation/retrieval/retry budgets and available architecture, candidate and review state. Helps decide whether repair is possible. | No writes; at most two advisory attempts per tool per run, shared global limits; status is application-controlled. |
| `consult_critic` | Native agent-as-tool; Critic mode only | `task: string` requesting independent review or focused correction | Returns application-checked approve/revise feedback on the current exact validated candidate. Adds semantic review beyond structural validation. | Requires a published valid candidate; host injects exact evidence; bounded reviews and candidate-specific approval. No model-supplied candidate reference or extra fields. |
| `list_projects` | Native read-only MCP wrapper; selected-project mode only | Empty object (no arguments) | Returns the host-selected project summary via scoped MCP, not all projects. Helps identify current project/revision. | Host fixes scope; one attempted call per read tool per run, no writes or arbitrary project selection. |
| `get_project` | Native read-only MCP wrapper; selected-project mode only | Empty object (no arguments) | Loads the latest accepted snapshot of the host-selected project, providing the actual continuation baseline. | Host supplies project ID to MCP; bounded projection, one attempted call per tool per run, no historical citation authority, no writes. Must load before continuation. |

<a name="section-6-3-2"></a>
<a name="softwarearchitect-tools"></a>

#### 6.3.2. SoftwareArchitect tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| `check_architecture_coverage` | Read-only Python advisory function | `requirements: list[Requirement]`, `architecture: Architecture` | Draft covered, unmapped mandatory/optional and unknown requirement IDs, source-membership and validation feedback. Helps repair architecture before delegation returns. | Strict schema and actual observed-whether cited IDs were actually retrieved; checks supplied draft requirements, not human ground truth; at most two advisory attempts; no publication. |
| `search_knowledge` | Native local RAG function | `query: string` (up to 1,000 characters), optional `top_k: integer` (1–10; default 3) | JSON result with success/error and ranked chunks containing exact ID, text, source URL and score. Provides attributable technical evidence. | At most three retrieval attempts per run; only local fixed corpus; no URL/file-path argument; validate source IDs and results, redact/reject unsafe content. Retrieval does not guarantee semantic relevance. |

<a name="section-6-3-3"></a>
<a name="projectplanner-tools"></a>

#### 6.3.3. ProjectPlanner tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| `check_candidate` | Deterministic Python validation/publication callback | `requirements: list[Requirement]`, `assumptions: list[string]`, `tasks: list[Task]`, `decisions: list[string]` | Application attaches actual architecture and capacity, derives optional deferrals, validates the candidate and may fit optional scope safely. Returns validity, hours, errors, relevant coverage/schedule/scope feedback and an application-controlled reference on successful observed validation. | No supplied architecture, capacity, deferrals or reference; strict types and actual native invocation; preserve musts and prerequisites, exact citation membership, revision/continuation rules. Validation budget is 1 + max revisions (default 3). The planner returns the fixed publish signal only after success. |
| `analyze_task_schedule` | Read-only Python advisory function | `tasks: list[Task]` | Draft graph validity, total effort, trusted capacity and computed critical path, slack and ideal parallel schedule where the graph is valid. Supports repair even if draft exceeds capacity. | Strict types, positive estimates, valid dependencies; at most two advisory attempts. Advice is not validation/publication or a calendar guarantee. |

<a name="section-6-3-4"></a>
<a name="plancritic-tools"></a>

#### 6.3.4. PlanCritic tools

| Tool | Type / availability | Input | Output and purpose | Guardrail |
|---|---|---|---|---|
| None | No model-visible tools registered on the Critic | Exact candidate and evidence supplied in its native invocation | One structured semantic review with verdict, summary and findings. The Supervisor calls `consult_critic`; the Critic does not call that tool itself. | Cannot retrieve independently, delegate, write memory, publish candidates or change settings. Approval/revision is checked and associated with the exact candidate by Python. |

<a name="section-6-3-5"></a>
<a name="trusted-host-only-mcp-operations-not-agent-tools"></a>

#### 6.3.5. Trusted host-only MCP operations (not agent tools)

| Operation | Input | Purpose and authorization |
|---|---|---|
| `create_project` | `project_id`, `name` | Create the named empty revision 0 through explicit operator action and exact host grant. |
| `save_project_plan` | `project_id`, `expected_revision`, `plan` | Save the exact accepted live candidate as a new immutable revision only after explicit human consent, host grant and current revision verification. Stale or unauthorized writes fail closed. |

The MCP server exposes four protocol operations in total (the two scoped reads and these two writes). The host binds the actual project ID for the model-facing reads, so their native wrapper schemas take no arguments. A historical journal or saved snapshot is not a save authorization. All agents share the configured run deadline, model-turn budget and native tool budget; current defaults are 180 seconds, 40 model turns and 16 calls, with two additional revisions per specialist. These budgets constrain attempts, not successful completions. No agent can execute arbitrary code, access credentials or change runtime settings.

See [backend implementation](planforge/README.md), [agent prompts](prompts/README.md), [contracts](docs/CONTRACTS.md) and [security](docs/SECURITY.md).

---

<a name="section-7"></a>
<a name="knowledge-and-project-memory"></a>

## 7. Knowledge and project memory

The 15 bundled Markdown documents are a small, attributed technical reference corpus. The Architect searches it locally; only observed native retrieval can authorize a candidate citation. Optional expanded local knowledge is imported explicitly using a pinned manifest of 733 upstream documents. It is not downloaded by agents or included in the Docker image.

~~~bash
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 5
# Optional explicit network import, followed by verification
uv run --locked --offline python -m scripts.import_knowledge
uv run --locked --offline python -m scripts.import_knowledge --check
~~~

The explicit importer requires public HTTPS access, not Lehmus. Read [source inventory and licenses](knowledge_sources/README.md) before importing or sharing anything. The database is not the knowledge corpus: project memory stores accepted versions, and the execution journal records diagnostic activity. See [project and execution data](docs/DATA.md).

<a name="section-7-1"></a>

### 7.1. How the three data sources differ

| Data source | Contents | Who uses it |
|---|---|---|
| Local knowledge corpus | Technical Markdown summaries and optional imported docs | Architect, through the retrieval tool |
| Project database | Accepted plans and immutable revisions | Scoped MCP project reads and approved saves |
| Execution journal | Observed messages, tools, errors, artifacts and usage | Local diagnostics and history views |

Each serves a different purpose. A journal is not an accepted plan, and a technical reference is not persistent user memory.

---

<a name="section-8"></a>
<a name="testing-and-measured-results"></a>

## 8. Testing and measured results

| Measurement | Observed result |
|---|---:|
| Python regression suite | 533 passed |
| Frontend unit tests | 67 passed |
| Exact implementation PR and main CI | Four workflows passed on each |
| Bundled retrieval corpus | 15 documents / 45 chunks |
| Overall bundled anchor Hit@3 and Hit@5 | 15/40 (37.5%) |
| Bundled queries with labelled reference present | 15/17 hits (88.24%) |
| Historical expanded anchor Hit@5 | 36/40 (90%) |
| Bundled negative probes with hits | 0/4 |
| Historical demo accepted planning attempts | 14/16 |
| Historical immutable project snapshots | 19 |
| Recent managed replacement-model attempts | 0/4 accepted; provider timeouts |

These measurements have different denominators, configurations and dates. The expanded corpus result is historical; the bundled benchmark was reproduced locally and in CI. The recent timeout experiments do not establish the model's quality of the proposed plan. Independent human scoring and a matched Critic comparison remain unmeasured. Read [evaluation evidence and limitations](docs/EVALUATION.md) for exact run links, latency, MRR and scope.

<a name="section-8-1"></a>

### 8.1. What these numbers mean

Functional regression tests check application behavior. Retrieval hit rates measure matching labelled documents. Historical demo acceptance describes one recorded batch, not a guarantee of future reliability. Independent semantic review is still needed. Read the [detailed evaluation](docs/EVALUATION.md) before comparing different datasets or provider runs.

---

<a name="section-9"></a>
<a name="development-guide"></a>

## 9. Development guide

Both interfaces use the same Python backend.

<a name="section-9-1"></a>

### 9.1. Start the development servers

The web and CLI share one backend. For development, run the API in one terminal and the local Vite server in another:

~~~bash
uv sync --locked
uv run --locked python -m planforge.api
# In another terminal
cd frontend
npm ci
npm run dev
~~~

Open http://127.0.0.1:5173. Do not run Vite as a public server. If the API port changes, set the same PLANFORGE_UI_PORT in the Vite shell. The design-only preview at /preview.html is synthetic and excluded from production.

<a name="section-9-2"></a>

### 9.2. Run checks before contributing

Before contributing:

~~~bash
uv lock --check
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
uv run --locked --offline python -m scripts.export_web_openapi --check
(cd frontend && npm ci && npm run verify:api && npm test && npm run typecheck && npm run build && npm run verify:production)
~~~

Use GitHub pull requests, locked dependencies and standard merge commits. No direct pushes to main or history rewriting. See [contribution workflow](CONTRIBUTING.md) and [testing guide](tests/README.md). Live tests are separate from synthetic-provider tests.

---

<a name="section-10"></a>
<a name="documentation-map"></a>

## 10. Documentation map

| Part | Guide |
|---|---|
| Backend: agents, validation, lifecycle, RAG and storage | [planforge](planforge/README.md) |
| HTTP interface and security | [planforge/api](planforge/api/README.md), [API reference](docs/WEB_API.md) |
| User interface and frontend internals | [frontend](frontend/README.md) |
| Agent instructions | [prompts](prompts/README.md) |
| Local technical summaries | [knowledge_base](knowledge_base/README.md) |
| Source manifest, import and licensing | [knowledge_sources](knowledge_sources/README.md) |
| Utilities and maintenance | [scripts](scripts/README.md) |
| Test organization | [tests](tests/README.md) |
| CLI and sample inputs | [examples](examples/README.md) |
| Requirements, architecture, config, contracts, data, deployment, security and evaluation | [docs](docs/README.md) |

Local-only scope: PlanForge is not a public multi-user service, production authentication system or autonomous implementation agent. Keep credentials, raw journals, imported documents and private demo databases out of distributed source archives. See [security](docs/SECURITY.md).

---

<a name="section-11"></a>
<a name="public-source-and-release"></a>

## 11. Public source and release

The project is designed for public source distribution and local execution. Public visibility does not grant remote service access or a project license. A license and the complete Git/GitHub history, third-party notices, Figma assets and demo seed require owner review before publication. No public visibility change or demo release is claimed here. See [public release checklist](docs/PUBLIC_RELEASE.md) for the exact packaging, draft release and reader workflows. The original private demo is not a tracked database or a Docker image layer.
