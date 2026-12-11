# PlanForge

**Turn a software idea into an actionable development plan.**

PlanForge is a local AI engineering workspace for planning software projects before implementation. Describe the software you want to build, the features that matter and the amount of engineering effort you have. A team of AI agents produces requirements, architecture alternatives, a dependency-aware roadmap, estimates, risks and a validation report. You can inspect how the agents worked, review the plan, save a version and continue the project later.

![PlanForge project dashboard — Figma design](docs/images/dashboard-projects.png)

*Original [Figma design](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-51). All interface illustrations in this guide are exported design frames with synthetic example data, not screenshots of measured live runs.*

## Contents

- [What PlanForge does](#what-planforge-does)
- [Quick start](#quick-start)
- [Configure your environment](#configure-your-environment)
- [Using the application](#using-the-application)
- [Command-line usage](#command-line-usage)
- [Architecture and design choices](#architecture-and-design-choices)
- [Knowledge and project memory](#knowledge-and-project-memory)
- [Testing and measured results](#testing-and-measured-results)
- [Development guide](#development-guide)
- [Documentation map](#documentation-map)

## What PlanForge does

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

PlanForge creates **plans, not implemented applications**. It does not execute generated code, install infrastructure, deploy projects or write files on behalf of an agent. The application validates structure and feasibility against the supplied estimates; neither validation nor Critic approval proves that estimates are accurate or the proposed software is secure.

## Quick start

### Option A — Docker (recommended for using the web app)

Requirements: Docker Engine 28 or later, Docker Compose v2 with --wait support, a trusted local Linux/POSIX environment. The first build needs access to pinned base images and dependencies.

~~~bash
git clone https://github.com/Aliz-f/planforge.git
cd planforge
test -f .env || cp .env.example .env
bash start.sh
~~~

If the repository is private, use your authorized GitHub access. Open the address printed by the launcher (normally http://127.0.0.1:8501). The launcher builds the image, starts the service in the background and waits for readiness. To reuse an already built image, use bash start.sh --no-build. The application is intentionally available only on your machine.

You can create empty projects and inspect existing saved data without a model key. To generate a real plan, configure Lehmus and connect to the University of Oulu network/VPN. The initial Docker workspace is empty; historical sample databases are not bundled.

~~~bash
# Stop the application but keep its data
docker compose -p planforge -f compose.yml stop
# Remove containers/network but keep the named data volume
docker compose -p planforge -f compose.yml down
~~~

Do not use down --volumes on a workspace you want to keep. See [deployment and storage](docs/DEPLOYMENT.md).

### Option B — Run directly on your computer

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Node.js 22 (22.16.0 and npm 10.9.2 are the pinned build environment). Python must be 3.12. Run from the repository root:

~~~bash
uv python install 3.12
uv sync --locked
test -f .env || cp .env.example .env
(cd frontend && npm ci && npm run build && npm run verify:production)
uv run --locked python -m planforge.api --serve-ui
~~~

Open http://127.0.0.1:8501 or the configured port. FastAPI serves the compiled React application and API on the same origin. Stop the service before using a managed CLI command against the same journal. The native workspace and Docker volume are separate; switching launch mode does not move your data.

## Configure your environment

### Set up Lehmus

Edit your own ignored .env file, never the tracked .env.example. For live planning use a valid course API key and a supported model on the university network/VPN:

~~~dotenv
LEHMUS_API_KEY=
LEHMUS_BASE_URL=https://api.lehmus-ai.oulu.fi/v1
LEHMUS_MODEL=jwwqblcgkizlhxjjbkcp
LEHMUS_API_MODE=chat_completions
~~~

The empty key above is a placeholder. Enter your own key privately. The default model is the provisional replacement that passed native text, function and nested-agent smoke checks. Availability can change; a passing smoke test is not a guarantee of successful full planning. Managed execution uses Chat Completions, not Responses. Set an alternative model only after checking compatibility. There is no automatic model fallback.

### Main settings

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

## Using the application

### 1. Dashboard: projects and runs

A **project** is a named persistent container for accepted plans, not a code repository or deployed application. Create one with a unique ID and a readable name. Its initial revision is 0, with no accepted plan. The Projects view shows saved projects and the latest accepted revision. Runs shows diagnostic execution history, including unsuccessful runs. Opening a record does not execute the agents.

### 2. Create a new plan

![New plan form — Figma design](docs/images/new-plan.png)

Choose Standalone to explore an idea without a persistent project, or Existing project to plan a new revision. Write your goal, mandatory features, optional features, constraints and effort in hours. For example:

> Plan a local task manager for one developer. It must support login, secure password hashing, per-user CRUD, SQLite persistence, negative authorization tests and a README. Notifications are optional. Keep the architecture simple.

Enter 40 hours as the available effort. This is a total engineering effort budget, not the desired model response time. Enable independent review if you want the Critic; choose clarification for eligible standalone requests; select detailed or metadata-only evidence capture within the operator policy. Selected-project continuation does not support interactive clarification or automatic whole-workflow recovery.

Click Generate plan once. Admission means the request was accepted into the execution lifecycle, not that a complete plan already exists.

### 3. Inspect the agents at work

![Execution Studio overview — Figma design](docs/images/execution-overview.png)

Execution Studio is the diagnostic workspace. Overview shows observed agent spans and metrics. Event stream displays ordered events; Messages shows captured visible messages; Tools includes real native tool invocations and knowledge evidence; Changes shows rejected and accepted artifacts and review feedback; Metrics reports measured duration, counts and reported tokens; Export produces terminal diagnostic records.

![Tools and retrieved sources — Figma design](docs/images/execution-tools.png)

During a run, the interface may offer cancellation or clarification controls. Cancellation is cooperative; the provider may still finish an upstream request. A retry is a new bounded attempt, not a replay of earlier side effects. Missing evidence is displayed as unavailable rather than replaced with synthetic data. Historical runs are read-only.

### 4. Review the project roadmap

![Roadmap — Figma design](docs/images/roadmap.png)

A completed candidate can be inspected in Project Roadmap. Review the task dependency graph, effort estimates, requirements, architecture and alternatives, risks and any Critic findings. The critical path is an ideal schedule assuming unlimited parallel resources; it is not a delivery date. A plan that cannot be accepted may instead finish as incomplete, infeasible or error. Do not treat an unvalidated or partially generated candidate as an accepted roadmap.

### 5. Save an accepted plan

![Explicit save and export — Figma design](docs/images/save-plan.png)

Saving is intentionally separate from generation. For an eligible live plan associated with a selected project, review the exact candidate, give explicit consent and click Save revision. The application verifies the current base revision and the exact native accepted candidate before granting a scoped write through MCP. An operation can be committed, rejected, cancelled, failed or uncertain. Check the actual outcome; do not click again blindly after a lost response.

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

### 6. Continue a project

![Revision comparison — Figma design](docs/images/revision-comparison.png)

From Projects, choose Continue latest revision and describe the new mandatory or optional work. The Supervisor reads the actual current accepted snapshot using read-only MCP. Existing requirement records, decisions, selected architecture pattern and stack entries are protected; the continuation is additive. Compare revisions to review changed tasks, criteria and estimates. Immutable history proves what was saved, not that every semantic change is appropriate.

### 7. Settings, history and exports

![Settings and help — Figma design](docs/images/settings.png)

Settings displays safe effective configuration and journal controls. Credentials and private paths are never exposed to the browser. Review and explicitly confirm journal deletion/purge; project revisions are a separate store. Export usable plans separately from diagnostic journals. Treat all exports as private, even after redaction. See [frontend guide](frontend/README.md) for screen-by-screen details.

## Command-line usage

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

For export, choose a new path; existing files are not overwritten:

~~~bash
mkdir -p outputs
uv run --locked python -m planforge.cli --sample --format json --output outputs/plan.json
uv run --locked --offline python -m planforge.cli --journal-show RUN_ID --output outputs/run.json
~~~

Create a project and explicitly save a reviewed accepted result:

~~~bash
uv run --locked --offline python -m planforge.cli --project-create example --project-name "Example project"
uv run --locked python -m planforge.cli --project example --sample --critic --save
uv run --locked --offline python -m planforge.cli --project-show example --revision 1
~~~

Use an unused ID. Type SAVE only after reviewing the live result. The sample flag makes a real provider call; it is not a prerecorded answer. Exit codes: 0 complete, 2 incomplete/infeasible or invalid usage, 1 execution/export error, 130 interrupted. More examples: [examples](examples/README.md).

## Architecture and design choices

### A modular monolith with native AI agents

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

### Agent responsibilities

| Agent | Responsibilities | Native tools |
|---|---|---|
| RequirementsEngineer | Extract requirements, coordinate specialists, decide next action | consult_architect, consult_planner, get_run_status; optional consult_critic; selected-project list_projects/get_project |
| SoftwareArchitect | Design components, compare alternatives, ground recommendations | check_architecture_coverage, search_knowledge |
| ProjectPlanner | Plan effort, tasks, dependencies and acceptance criteria | check_candidate, analyze_task_schedule |
| PlanCritic | Independent semantic review of exact validated candidate | No direct tools |

Three default agents and seven registered native tools; with Critic, four agents and eight tools. Selected-project mode adds two read-only Supervisor tools. See [prompt guide](prompts/README.md).

## Knowledge and project memory

The 15 bundled Markdown documents are a small, attributed technical reference corpus. The Architect searches it locally; only observed native retrieval can authorize a candidate citation. Optional expanded local knowledge is imported explicitly using a pinned manifest of 733 upstream documents. It is not downloaded by agents or included in the Docker image.

~~~bash
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 5
# Optional explicit network import, followed by verification
uv run --locked --offline python -m scripts.import_knowledge
uv run --locked --offline python -m scripts.import_knowledge --check
~~~

The explicit importer requires public HTTPS access, not Lehmus. Read [source inventory and licenses](knowledge_sources/README.md) before importing or sharing anything. The database is not the knowledge corpus: project memory stores accepted versions, and the execution journal records diagnostic activity. See [project and execution data](docs/DATA.md).

## Testing and measured results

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

These measurements have different denominators, configurations and dates. The expanded corpus result is historical; the bundled benchmark was reproduced locally and in CI. The recent timeout experiments do not establish the model's semantic quality. Independent human scoring and a matched Critic comparison remain unmeasured. Read [evaluation evidence and limitations](docs/EVALUATION.md) for exact run links, latency, MRR and scope.

## Development guide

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

Before contributing:

~~~bash
uv lock --check
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
uv run --locked --offline python -m scripts.export_web_openapi --check
(cd frontend && npm ci && npm run verify:api && npm test && npm run typecheck && npm run build && npm run verify:production)
~~~

Use GitHub pull requests, locked dependencies and standard merge commits. No direct pushes to main or history rewriting. See [contribution workflow](CONTRIBUTING.md) and [testing guide](tests/README.md). Live tests are separate from synthetic-provider tests.

## Documentation map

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
