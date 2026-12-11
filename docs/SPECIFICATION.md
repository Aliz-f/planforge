# Specification v0.2 — integrated baseline and approved expanded target

## Goal
Transform a natural-language software idea and constraints into a grounded requirements list, architecture, development roadmap and validation report. One local user, multiple named projects. Continue previously saved projects after restart.

## Boundaries
In scope: requirements and assumptions, architectural trade-offs, task dependencies and estimated effort, technical knowledge retrieval, project-specific memory via MCP, CLI, durable execution journal, bounded managed runs and Figma-approved custom local web workspace (React/TypeScript + FastAPI), reproducible single-container deployment.
Out of scope: code generation/execution, actual deployment or project execution, accounts and multi-user hosting, scraping, payment, remote MCP, arbitrary file access, fine tuning. Plans are advisory estimates, not promises.

## Course requirements
| ID | Requirement | Evidence |
|---|---|---|
| C01 | >=3 distinct agents | Native framework instances, different prompts/roles, trace shows all three on complete planning request |
| C02 | Multi-agent pattern | Supervisor/hierarchical (Lecture 4 slide 81), native agent-as-tool |
| C03 | Fully agentic | Supervisor selects specialists, specialists choose tools, supervisor decides revision or finish; not raw hardcoded sequence |
| C04 | >=1 actual tool call | Observed tool call and result in live run |
| C05 | New implementation | No code copied from assignments 2 and 3 |
| C06 | Runnable | Clean install, sample inputs, controlled API failure, CLI; Docker optional |
| C07 | Deliverables | Code or public URL, report DOCX, agent PPTX in ZIP |
| C08 | Evaluation/security | Measurable evaluation plan and safety discussion; Lecture 5 slide 5 says implementation of evaluation not required |
| C09 | AI usage | Actual usage declaration; no AI in reflection |

## Functional requirements
- FR01 accept idea, mandatory features and constraints; trusted explicit user capacity hours required for complete plan, optional explicit host-selected project ID (Phase 03 accepted).
- FR02 extract requirements, assumptions, scope and clarification needs.
- FR03 delegate architecture and planning to native specialist agents.
- FR04 recommend architecture with tradeoffs and requirement mapping.
- FR05 roadmap with task IDs, dependencies, estimated hours, priorities and acceptance criteria; validate schema, requirement coverage, architecture mapping, explicit deferrals, effort and acyclicity.
- FR06 retrieve attributed technical chunks using actual RAG tool.
- FR07 save/retrieve project-specific decisions and plan through real MCP protocol; separate general knowledge and memory.
- FR08 produce user-readable Markdown with sources, uncertainty, validation and status.
- FR09 support continuation after restart.
- FR10 show real redacted agent/tool traces; FR11 Markdown export.
- FR12 reject unsafe/out-of-scope requests and handle missing knowledge or provider failure.

## Non-functional requirements
Python 3.12, uv-managed locked dependencies (pyproject.toml and uv.lock), local CLI, optional single local web runtime container with built frontend; project state survives recreation via volume. Read-only knowledge and no unrestricted tools. Validate config and tool arguments, limit retrieval and input size, enforce run duration/tool/revision limits. Do not label incomplete or invalid plan validated. Explicit user constraints must survive specialist handoff. Structural and execution checks and optional Critic approval are not proof of semantic correctness. Latest validated publication and exact approving review are required in Critic mode. No credentials in docs or logs. Test offline without LLM. Respect constraints and flag unknowns; no invented citations. Single local user; no production authentication claim.

## Advanced planning extensions (approved, staged)
FR13 bounded opt-in interactive clarification using the existing supervisor (implemented in 01.6.1, offline tested and one live interactive scenario passed). Answers remain live-session data; the implemented Phase 01.7 journal records safe observable Q/A, distinct from project memory and never automatically replayed. FR14 compare architecture alternatives with rationale (implemented in 01.6.2, 127 offline tests after coverage correction and one corrected live comparison passed). FR15 deterministic critical path and optional scope optimization (implemented 01.6.3, 153 offline tests after corrections; live critical-path demonstration passed; automatic capacity reduction verified offline, live trigger pending). FR16 structured risk register (implemented 01.6.4, deterministic advisory rules, 169 offline tests and one live demonstration with seven findings passed). FR17 optional native Critic review with actual evidence and bounded revisions (implemented 01.6.5, 187 offline tests after corrections; third live functional demonstration passed; review quality/revision evaluation pending). See PHASE_01_6.md. Three agents remain the default; fourth PlanCritic is constructed only on explicit opt-in. Review approval is required for complete opt-in plans and bound to the exact candidate.

## Operational and workspace extensions (approved; FR18–21 implemented, FR22 custom replacement accepted)
- FR18: full observable native agent/model/tool execution journal: visible messages, tool arguments/results, intermediate and rejected/revised artifacts, validation/Critic feedback, clarification, errors, timestamps, token usage when available, deterministic summary and persistent history. No hidden reasoning or credentials; explicit omissions/redaction and capture status.
- FR19: application-owned run/session/span identity, live ordered events and replay, bounded SQLite storage/retention, safe export and local deletion; journal distinct from project memory.
- FR20: business-style shared lifecycle, user cancellation, bounded classified retries, model/session/aggregate limits, no-progress guard, concurrency/duplicate-submission prevention, restart interruption and explicit linked retry. Preserve current native acceptance gates.
- FR21: three optional native read-only planning tools get_run_status, check_architecture_coverage, analyze_task_schedule, within existing budgets and least privilege; no substitute for check_candidate or Critic.
- FR22: interactive custom project/run workspace with distinct Execution Studio and Project Roadmap with actual live agent graph, Activity, Conversations/Tools, Feedback/Revisions, Plan, Metrics, history/replay, comparisons, user clarification and cancellation, scoped MCP project management and exports.

See PHASE_01_7.md and PHASE_04.md. FR18/19 journal, native observable capture, metrics, local replay and export implemented/offline verified in #51/#52; normal live capture/provider path verified. FR20 integrated in #53E PR #68 and #71/PR #72, offline CI and normal live managed path passed. FR21 integrated and functionally accepted through #54/PRs #74–78. Corrective ADR-045/046 work preserves intent, recovery and strict validation; final targeted live run invoked all three advisory tools and all required acceptance tools, with exact Critic approval (35.421s, 41,345 tokens, zero errors). FR22 legacy Streamlit integrated; custom WEB.0–4 integrated, WEB.5 compiled SPA and offline browser checks implemented on #117; owner real-provider and final cutover accepted in PR #117. Single local user; no production multi-tenant auth, remote orchestration or SLA.

## Human oversight
User provides goal and constraints; if necessary asks for clarification or accepts explicit assumptions. Trusted app scope decides permission to save selected project. User reviews advisory output and approves overwrites. No human needs to manually orchestrate agents.

## Minimal success demonstration
Input: solo Python task manager with authentication, CRUD and a 30-hour capacity. Supervisor calls architect, planner, validation tool. The Phase 02 integrated version already retrieves attributed technical knowledge and binds actual observed sources. Phase 03 implements host-authorized persistence through MCP, with Supervisor read-only memory access. Restart and ask to add notifications; retrieve same project, preserve prior decisions, revise plan and show real trace. If impossible within capacity, return infeasible or incomplete and clearly defer requirements. No fake success.

## Initial course-requirement evidence (Phase 01.5, 2026-12-08)
| ID | Current evidence |
|---|---|
| C01 | Live sample trace shows all three distinct native agents starting and completing |
| C02 | Supervisor invokes native consult_architect and consult_planner; observed nested planner validation |
| C03 | Supervisor chooses specialist calls; planner invokes actual validation tool; bounded native runtime, not hardcoded LLM sequence |
| C04 | Three successful native tool calls, including actual check_candidate (2 ms) |
| C05 | Standalone implementation; authors must confirm no assignment reuse |
| C06 | Locked CI and user-run CLI complete sample, 28.112 s; broader live cases pending |
| C07 | Submission artifacts not yet complete |
| C08 | Evaluation plan and initial core evidence; later integrated tests pending |
| C09 | AI_USAGE maintained; personal reflection must be written by students without AI |

See VERIFICATION for user-reported live evidence and limitations. No claim of final course grade or full project acceptance.

Phase 01/01.6/01.7 accepted. ADR-048 (#79/#80) corrects additive advisory metadata, escaped configured-secret checks and export hygiene without changing FRs or budgets. Current report evidence: VERIFICATION.md; FR06 RAG is functionally accepted in #6/#7/#85 (748 local documents after import, actual benchmark and native retrieval). FR07 project memory/MCP and FR09 additive continuation after restart are functionally accepted through #8–10 (PR #95, actual revision 1 → 2); FR22 legacy Streamlit integrated; approved custom WEB.0–4 accepted; WEB.5 owner acceptance and final integration accepted (#104/#116); Docker and persistence implementation and automated acceptance passed in PR #119; integration evidence and deferred supplementary owner check are in PHASE_05.md.

P03-01 implements the repository foundation for FR07: durable versioned snapshots, independent structural validation, run linkage and conflict detection in a distinct local SQLite file. The subsequent #9/#10 implement and verify actual scoped MCP and host-authorized continuation. CLI creation, inspection and exact approved save are implemented; no unrestricted mutation or automatic write replay.

FR22 replacement specification (ADR-061): [PHASE_04_WEB.md](PHASE_04_WEB.md). No change to native agent/course requirements, storage, actual evidence or trusted consent. Figma screens are illustrative, not runtime evidence.
