# Frontend — the planning workspace

The React frontend is the browser interface for PlanForge. It lets users create requests, inspect agent activity, review roadmaps and manage saved versions. It uses the shared FastAPI backend rather than calling models or databases directly.

[Home](../README.md) · [Original Figma design](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y/PlanForge?node-id=28-50) · [API](../planforge/api/README.md)

> All screenshots are original Figma design exports with synthetic examples. Actual runtime records and API contracts define behavior.

**Contents**

- [1. Technology stack](#section-1)
  - [1.1. Why this frontend architecture?](#section-1-1)
- [2. Source folder map](#section-2)
- [3. Data flow and state ownership](#section-3)
- [4. User guide — screens and workflow](#section-4)
  - [4.1. Dashboard and project library](#section-4-1)
  - [4.2. Explore the existing sample projects](#section-4-2)
  - [4.3. New plan](#section-4-3)
  - [4.4. Execution Studio](#section-4-4)
  - [4.5. Project Roadmap](#section-4-5)
  - [4.6. Settings](#section-4-6)
  - [4.7. Visual walkthrough: choosing what to inspect](#section-4-7)
- [5. Local development](#section-5)
- [6. Build, test and verify API contracts](#section-6)
- [7. Troubleshooting](#section-7)

---

<a name="section-1"></a>

## 1. Technology stack

Versions come from `package.json` and the npm lock file.

| Technology | Version | Purpose and reason |
|---|---|---|
| React / React DOM | 19.2.4 | Reusable interactive screens and components |
| TypeScript | 5.9.3 | Typed UI state and API contracts |
| React Router | 7.18.7 | Route-specific project, revision and run identities |
| Vite | 8.1.7 | Local development server and static production build |
| Tailwind CSS | 4.2.2 | Consistent styling with shared CSS |
| XYFlow | 13.1.0 | Interactive dependency graphs |
| Recharts | 3.11.3 | Display recorded metrics |
| Lucide React | 1.89.0 | Consistent interface icons |
| Node / npm | 22.16.0 / 10.9.2 build environment | Reproducible locked frontend build |

<a name="section-1-1"></a>
<a name="3-why-these-choices"></a>
<a name="why-these-choices"></a>

### 1.1. Why this frontend architecture?

React supports interactive views and reusable components. TypeScript and generated OpenAPI types keep request/response shapes aligned with Python. XYFlow draws dependency graphs; Recharts renders observed metrics; Tailwind and shared CSS provide consistent styling. Vite supports fast local development and produces static production assets. Locked npm dependencies reproduce the approved build; no second Python dependency manifest.

In production, FastAPI serves both the compiled frontend and API on the same origin (the same address and port). This removes the need for a separate frontend service or public CORS setup. The development proxy allows only the known local API routes.

The anti-CSRF capability and pending request identity stay in browser memory, not persistent browser storage. Reloading can lose the pending context. Check the actual server records before submitting another command.

---

<a name="section-2"></a>
<a name="2-code-organization"></a>
<a name="code-organization"></a>

## 2. Source folder map

| Folder | Responsibility |
|---|---|
| src/app | Shared layout, exact route identity and navigation |
| src/api | Generated types, typed transport, validation, evidence accumulator and view adapters |
| src/features/workspace | Dashboard, project library, planning, history, comparisons and settings |
| src/features/execution | Execution Studio and live controls, messages and actual evidence |
| src/features/roadmap | Accepted plan views, dependency graph, export, revision comparison and save |
| src/components | Reusable presentation components and formatting |
| src/preview | Isolated design-only preview with synthetic fixtures |
| dev | Local Vite proxy |
| tests | Unit, HTTP and Chromium integration coverage |

Production routes never substitute synthetic projects or runs. Preview fixtures remain in a separate dev-only entry at /preview.html and are checked to be absent from production bundles. The frontend is a presentation layer: no native provider calls, arbitrary MCP requests, project database access or model authorization.

---

<a name="section-3"></a>
<a name="6-ui-state-and-data-ownership"></a>
<a name="ui-state-and-data-ownership"></a>

## 3. Data flow and state ownership

~~~mermaid
flowchart TD
    L["Route and exact identity"] --> Q["Typed API client"]
    Q --> H["HTTP reads / SSE"]
    H --> A["Evidence accumulator"]
    A --> V["View adapters"]
    V --> S["Execution Studio / roadmap"]
    U["Explicit user command"] --> I["Intent coordinator"]
    I --> Q
    Q --> R["Reconcile actual outcome"]
    R --> S
~~~

The URL identifies the exact run, project or revision to display. The typed API client loads that record and view adapters convert it into readable UI data. The command coordinator tracks requests separately from their final results. The backend remains the source of truth: the browser never substitutes a mock record for missing evidence or maintains a second project database.

| Screen question | Read or command | Correct user action |
|---|---|---|
| Where is my latest project? | Project library / exact latest read | Open its roadmap or choose continuation |
| Is the model finished? | Run state + ordered events | Wait for terminal state; cancel only intentionally |
| Can I save? | Server-projected live receipt/eligibility | Review and approve once |
| Did a save succeed after disconnect? | Exact project revision and operation journal | Reconcile before another command |
| Why are tokens missing? | Actual usage coverage | Treat unknown as unavailable, not zero |
| Is this Figma/preview data real? | Design/preview labels | Use recorded journals for evidence |

---

<a name="section-4"></a>
<a name="1-main-areas"></a>
<a name="main-areas"></a>

## 4. User guide — screens and workflow

<a name="section-4-1"></a>
<a name="dashboard-and-project-library"></a>

### 4.1. Dashboard and project library

![Project library](../docs/images/dashboard-projects.png)

The Dashboard has two main views: Projects (your saved plans) and Runs (recorded executions). Use New plan to start planning. A new project begins at revision 0, with no accepted plan.

Open the latest revision to see its roadmap, continue planning or inspect related runs. Run filters apply to the loaded page; project filtering is done by the server. A single page is not the whole history. Comparing runs and comparing saved project versions are different actions.

<a name="section-4-2"></a>
<a name="explore-the-existing-sample-projects"></a>

### 4.2. Explore the existing sample projects

Normal Docker mode starts empty on a fresh volume; the optional demo mode prepares the pinned sample archive automatically from cache, local file or published release and opens the separate historical workspace. The five projects are Empty project, Task manager, Library catalog, Inventory tracker and Support desk, with 0/2/3/4/5 accepted revisions. Use Projects to open a roadmap or compare revisions, and Runs to inspect actual stored execution, tool and review records. Historical browsing needs no provider key, but generating a new plan does. The seed contains real historical planning records, not the synthetic Figma illustrations or preview fixtures. See [sample inventory and Docker launch instructions](../docs/DEMO_SAMPLES.md).

<a name="section-4-3"></a>
<a name="new-plan"></a>

### 4.3. New plan

![Planning form](../docs/images/new-plan.png)

Choose standalone or selected project, enter goal and constraints, and give a positive engineering capacity. Optional Critic review and eligible clarification are explicit. Evidence capture can be detailed or metadata-only within the operator policy. The action admits one run; it does not imply completion or save. The command coordinator prevents duplicate writes during navigation and keeps uncertain command state for reconciliation.

<a name="section-4-4"></a>
<a name="execution-studio"></a>

### 4.4. Execution Studio

![Execution overview](../docs/images/execution-overview.png)

| View | What it shows |
|---|---|
| Overview | Recorded run status, agent spans, evidence counts |
| Live controls | Current eligible cancellation, answer or explicit retry actions |
| Event stream | Ordered observable events with actual cursor |
| Messages | Captured visible model and tool messages; no hidden reasoning |
| Tools | Native tool calls, results and retrieved knowledge |
| Changes | Candidate revisions, rejected artifacts and exact Critic feedback |
| Metrics | Recorded timing, model/tool counts and reported token coverage |
| Export | Explicit terminal diagnostic JSON, JSONL or summary |

![Knowledge and tools](../docs/images/execution-tools.png)

The client collects recorded events for one exact run. It checks that sequence numbers are continuous and artifact references are valid. If the connection drops, it reconnects from the last processed event and ignores duplicates. If streaming is unavailable, it uses bounded polling. Missing evidence remains unavailable; a failed connection never triggers an automatic repeat of a write.

<a name="section-4-5"></a>
<a name="project-roadmap"></a>

### 4.5. Project Roadmap

![Project roadmap](../docs/images/roadmap.png)

Roadmap shows accepted work, graph and schedule. Tasks exposes work packages and acceptance criteria. Requirements and Architecture show coverage, stack, alternatives and actual references. Risks & review presents advisory risks and the real Critic verdict if enabled. Save & export is a separate action; only a server-confirmed eligible live candidate may be saved after consent.

![Save and export](../docs/images/save-plan.png)

Before saving, the UI reads the current project and exact candidate. The server decides whether saving is allowed. A changed base revision, missing live authorization or historical result prevents a save. If the response is lost, inspect the actual records before trying again. Downloading Markdown, JSON or CSV does not save a revision.

![Revision comparison](../docs/images/revision-comparison.png)

Revision comparison reads two distinct exact immutable snapshots. Changes are displayed as recorded, not regenerated by a model. Historical projects and runs do not confer write authority.

<a name="section-4-6"></a>
<a name="settings"></a>

### 4.6. Settings

![Settings](../docs/images/settings.png)

Safe configuration and local journal maintenance. No key, raw settings, database paths or provider transport are exposed. A delete or purge requires explicit confirmation and a safe settled workspace. The backend also protects records with unused live receipts.

<a name="section-4-7"></a>
<a name="visual-walkthrough-choosing-what-to-inspect"></a>

### 4.7. Visual walkthrough: choosing what to inspect

![Execution tools](../docs/images/execution-tools.png)

Start with Overview, then inspect Tools and Changes if a result is incomplete or revised. Compare the actual source chunks with the architecture claim; a displayed citation is not proof of entailment. Inspect the task graph and total effort before saving.

![Save view](../docs/images/save-plan.png)

Export is a read operation; Save revision is an explicit host-authorized write. Historical runs are read-only even when their recorded plan is complete. A new accepted revision requires a new eligible live result.

---

<a name="section-5"></a>
<a name="4-local-development"></a>
<a name="local-development"></a>

## 5. Local development

Use Node 22.16.0 and npm 10.9.2 (supported Node 22 range in package.json). Start the API from the repository root:

~~~bash
uv sync --locked
uv run --locked python -m planforge.api
~~~

In another terminal:

~~~bash
cd frontend
npm ci
npm run dev
~~~

Open http://127.0.0.1:5173. Vite proxies to 127.0.0.1:8501. Export the same numeric PLANFORGE_UI_PORT if the backend port is changed. Do not pass provider credentials to frontend code. For ordinary use, build and launch the compiled app as described in the [main README](../README.md).

---

<a name="section-6"></a>
<a name="5-verify-and-change-contracts"></a>
<a name="verify-and-change-contracts"></a>

## 6. Build, test and verify API contracts

~~~bash
npm ci
npm run verify:api
npm test
npm run typecheck
npm run build
npm run verify:production
~~~

src/api/generated.ts comes from the committed [OpenAPI snapshot](../docs/openapi.json); regenerate with npm run generate:api only when the backend contract intentionally changes. From repository root, uv run --locked --offline python -m scripts.test_web_frontend_transport runs the isolated real HTTP test; use --compiled after building to exercise compiled serving. Keep current managers off conflicting ports. Actual Chromium checks, frontend tests and Docker integration are recorded in [evaluation](../docs/EVALUATION.md).

See [API reference](../docs/WEB_API.md) and [security boundary](../docs/SECURITY.md).

---

<a name="section-7"></a>
<a name="7-build-and-troubleshooting"></a>
<a name="build-and-troubleshooting"></a>

## 7. Troubleshooting

| Symptom | What to check |
|---|---|
| Browser cannot connect | Local API readiness, Vite proxy port, no competing owner |
| API type mismatch | Regenerate only for intended schema change; verify committed types |
| Missing production assets | npm ci and npm run build; launch backend with --serve-ui |
| Duplicate clicks or uncertain save | Inspect current intent and actual records, never force replay |
| No historical samples | Normal volume starts empty; authorized demo asset required |
| Provider timeout | Read recorded safe reason; not a frontend layout failure |

Public source distribution still requires a local backend; there is no hosted public API or frontend credential. See [deployment](../docs/DEPLOYMENT.md) and [public release](../docs/PUBLIC_RELEASE.md).
