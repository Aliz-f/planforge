# Architecture — accepted native backend and approved web target

> **Current frontend direction (ADR-061, #104):** owner approved the [Figma redesign](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y). [PHASE_04_WEB.md](PHASE_04_WEB.md) is the active migration plan; Streamlit is retired in WEB.5F; historical code remains in retained Git commits. Existing native backend and data contracts remain. WEB.0–5 are integrated on main through PR #117. WEB.5 (#116) adds compiled same-origin serving, browser/security checks, consolidated dashboard and pre-Docker integration corrections. Owner real-provider acceptance and React-only cutover are accepted in PR #117; exact PR and merged-main CI passed. Phase 05 (#12) implementation and automated acceptance passed in PR #119; see [PHASE_05.md](PHASE_05.md) for integration handover; supplementary owner readback subsequently passed. Phase 06 corrective work integrated via #120, see [pre-Phase 07 handover](PRE_PHASE_07_HANDOVER.md).


## Current integrated web candidate

```mermaid
flowchart LR
 B[Local browser: React dashboard] -->|same-origin typed API / SSE| H[FastAPI + compiled SPA]
 H --> W[Workspace bridge]
 C[CLI] --> W
 W --> M[Single RunManager owner]
 M --> A[Native agents + deterministic validation]
 A --> R[Local Markdown TF-IDF retrieval]
 A --> L[Lehmus Chat Completions]
 M --> J[(Execution journal)]
 M -->|trusted scoped stdio| P[MCP subprocess]
 P --> D[(Immutable project revisions)]
```

CLI and web share contracts, not concurrent ownership. Dashboard selects projects/runs and links to exact execution/roadmap; diagnostics never confer save authority. Phase 05 must retain this boundary, see [pre-Docker audit](PRE_DOCKER_AUDIT.md).

## Native core architecture

```mermaid
flowchart TD
 U[CLI] --> M[RunManager and trusted settings]
 M --> S[RequirementsEngineer]
 S <-->|consult_architect| A[SoftwareArchitect]
 S <-->|consult_planner| P[ProjectPlanner]
 S <-->|optional consult_critic| C[PlanCritic]
 S --> B[get_run_status]
 A --> D[check_architecture_coverage]
 A --> R[search_knowledge]
 R --> K[Local Markdown and sparse TF-IDF snapshot]
 K --> R
 R --> F
 P --> E[analyze_task_schedule]
 P --> V[check_candidate]
 V --> F[Exact candidate publication and final gates]
 C --> F
 S --> F
 F --> O[PlanResult / Markdown or JSON]
 M --> J[(Redacted local execution journal)]
 S -. native model calls .-> L[Lehmus Chat Completions]
 A -. native model calls .-> L
 P -. native model calls .-> L
 C -. native model calls .-> L
```

All native execution is observed by shared middleware, with bounded calls,
transport and managed lifecycle. The journal captures actual observable spans,
not hidden reasoning; it is not project memory. Python owns validation,
publication and final status; Critic mode requires approval of the exact selected
candidate. Native Architect RAG is implemented and accepted, with observed-source membership bound to the exact candidate. The default local corpus includes installed imports when present; operator-only download is separate from runtime. The persistent project repository is implemented in P03-01; scoped MCP stdio is accepted in #9; Phase 03.3 selected-project native memory and authorized host persistence are accepted in #10; Phase 04.1 Streamlit shell integrated (#99); #55 execution inspector integrated (PR #100); #56 project workspace implemented in PR #101; combined React owner acceptance completed in PR #117. Phase 05 packages the same runtime in a single nonroot Docker container with compiled UI and separate persisted project/journal DBs. Seven native tools registered by default, eight with Critic (3 supervisor, 2 Architect, 2 Planner; optional Critic delegate). Selected-project mode adds two read-only Supervisor tools (nine/ten respectively). The Critic itself has no tools.
Read [STATUS](STATUS.md) for accepted evidence and current next work.

## Original future architecture target (historical design)


```mermaid
flowchart TD
 U[CLI / Streamlit] --> S[Requirements Engineer / Supervisor]
 S <-->|native agent-as-tool| A[Software Architect]
 S <-->|native agent-as-tool| P[Project Planner]
 A --> R[search_knowledge]
 R --> K[Local Markdown / TF-IDF]
 P --> V[Effort / dependency validator]
 S <-->|MCP stdio| M[Local MCP server]
 M --> D[(SQLite / persistent volume)]
 S --> O[Plan or explicit incomplete status]
 S -. selected API .-> L[Lehmus AI]
 A -. selected API .-> L
 P -. selected API .-> L
```

The diagram describes the original target architecture, not current implementation or the planned Phase 01.6 enhancements. See PHASE_01_6.md for the staged extension. Phase 01 uses the three native LLM agents, shared provider, deterministic validation and CLI; no retrieval, persistence or web interface claims until their phases are implemented. One model initially, one supervisor pattern. Expected full request calls architect then planner; supervisor selects steps and may request revision, not a fixed Python chain. In Phase 01.2 the architect has no external tool, the planner has a native check_candidate tool bound to trusted capacity, and the supervisor has two native agent-as-tool delegates. Phase 02 adds architect retrieval; Phase 03 adds scoped supervisor MCP tools. Supervisor checks real evidence and required artifacts, returns incomplete if necessary. Application-enforced aggregate native tool invocation budget, per-specialist revisions (initial delegation plus configured revisions) and wall deadline; P01-03 implements these through native middleware and an async wall deadline, not just prompt instructions. Final result/status/trace are application-owned, validated independently of model proposals. MCP stdio with minimal environment, never pass API key to subprocess. Local single user, one container, localhost port, persistent SQLite volume.

| Agent | Input | Responsibility | Tools | Success/stop and guardrails |
|---|---|---|---|---|
| Supervisor | User idea, constraints, project state | Requirements, delegation, review, final result | Specialist agents, scoped MCP tools | Valid plan or explicit infeasible/incomplete; bound revisions, selected project only |
| Architect | Requirements and constraints | Architecture and stack, evidence/tradeoffs | search_knowledge | Essential requirements addressed; cite returned chunks, no unsupported guarantees |
| Planner | Requirements and architecture | Tasks, effort, dependencies and priorities | check_candidate (delegates to deterministic schema/effort/DAG checks) | Feasible plan or explicit infeasibility; never hide omitted requirements |

External knowledge: architect uses curated Markdown; supervisor uses project-specific memory through MCP; planner uses current context. Session-only for specialists. No independent long-term memory except selected project record. All use separate role prompts; same LLM endpoint.

## Trust boundaries
User text, retrieval and MCP results are untrusted data. Fixed knowledge folder, no arbitrary path. Parameterized SQLite; validated IDs; trusted write authorization and optimistic version checks. Never include API key in prompt, logs or child env. Compact PlanResult trace contains type/tool/status/time. Detailed local journal separately records redacted observable messages, tool I/O, artifacts and usage; never hidden reasoning. Cap execution and no unrestricted shell/code or external actions. Local interface and synthetic samples.

## Dependency and deployment policy
Python 3.12 with uv project management; pyproject.toml and uv.lock define the reproducible environment. Docker builds use uv sync --locked from the committed manifest/lock (no second dependency list). MCP child process should use the current environment's interpreter (sys.executable), not a globally installed Python; pass only the minimum required configuration without the Lehmus key. See docs/DEVELOPMENT.md.

## Provider feasibility
Selected Microsoft Agent Framework 1.26.0, GPT OSS 120B (azsydsttjnlbfjbgqnwd), shared planforge/provider.py client factory. OpenAIChatClient targets Responses, OpenAIChatCompletionClient targets Chat Completions; both use the same /v1 base URL. Lehmus supports a documented subset of OpenAI-compatible parameters. User-run diagnostics on Python 3.12.13 passed all three native gates and both raw tool stages using Chat Completions. This is the default transport. Responses passed raw tool selection and round-trip plus native text, but returned HTTP 501 after one native local callback; nested delegation not reached. Exact unsupported operation unknown. Responses retained for explicit diagnostics, not automatic fallback. MCP SDK and full application integration must be verified separately in P03 and later milestones. References: https://learn.microsoft.com/en-us/agent-framework/hosting/self-hosting/openai-endpoints and https://learn.microsoft.com/en-us/agent-framework/agents/tools/local-mcp-tools and https://pypi.org/project/agent-framework/1.26.0/ . Native compatibility gate passed for Chat Completions; production role construction and tool wiring implemented in Phase 01.2; bounded workflow implemented and offline-validated in 01.3; live feasible sample passed in 01.5. Lehmus API reference: https://ict.oulu.fi/en/27503/ .

## Native roles implementation (initial milestone; subsequent sections record extensions)
Role instructions live in prompts/supervisor.md, prompts/architect.md and prompts/planner.md. planforge/agents.py is the sole factory. All roles use the same validated client configuration; independent agent instances, no shared persistent conversation. Native Agent.as_tool wrappers let supervisor choose specialists. The deterministic check_candidate tool is planner-only and exposes typed requirements, assumptions, tasks and decisions (ADR-021); the application attaches observed architecture, derives optional deferrals, and binds trusted capacity. Orchestration supplies shared trusted middleware to observe and enforce actual calls.

## Bounded runtime (Phase 01.3)

```mermaid
flowchart TD
  U[Trusted request and capacity] --> B[run_plan preflight and async deadline]
  B --> S[Native supervisor]
  S <-->|consult_architect| A[Native architect]
  S <-->|consult_planner| P[Native planner]
  P --> V[check_candidate]
  S --> J[Parse candidate and independent validation]
  V --> E[Per-run execution evidence]
  A --> E
  P --> E
  J --> G[Match successful native artifacts and checked candidate]
  E --> G
  G --> O[Trusted PlanResult]
```

All registered function calls pass through the same per-run admission budget. Agent middleware observes real starts; delegated streaming completion is observed at native wrapper return, not when a stream is merely constructed. Chat middleware blocks new model turns once a limit denies a call. A fresh bundle prevents cross-run state sharing. Successful candidate/section fingerprints and validated parsed candidates are retained only in per-run memory until return; trace has fixed role/tool names and timings, no raw prompts, reasoning, references or hashes. Final structural validation is independent; fingerprints tie the accepted result to actual specialist outputs and the planner callback. Failure yields controlled incomplete/error, not accepted model artifacts. A model notice is not proof of infeasibility. Markdown rendering implemented in 01.4, provider live integration in 01.5. No RAG/MCP/UI yet.

## CLI and rendering (Phase 01.4)
planforge/cli.py accepts a custom request or synthetic sample and trusted capacity, calls only shared run_plan, and prints its Markdown or JSON. planforge/rendering.py is deterministic and provider-independent; run_plan builds the Markdown field from application-owned PlanResult. Complete plans show requirements, assumptions, architecture, tasks, deferrals, decisions, validation, source IDs and observed trace. Incomplete/error reports show reason, next action, validation and observed trace, not accepted artifacts. No source citations without retrieved IDs; no invented trace. Untrusted text is escaped for Markdown, controls stripped, and UI must keep unsafe HTML disabled. Explicit user-selected exports are new files only; no model-specified file path or persistence tool. JSON includes Markdown. No new dependencies.

## Live acceptance refinement (ADR-019)
The first live run failed structural validation and skipped the planner callback. Explicit mapping instructions now cover setup/testing/integration. Native check_candidate returns an opaque run-local candidate_ref only after successful deterministic validation. Planner publishes the reference, supervisor selects it. Runtime resolves the exact stored candidate and checks all original independent validation and matching specialist evidence. No extra agents or forced Python sequence, no schema weakening, no fake trace, no persistent memory introduced. Legacy full JSON remains supported with identical evidence gates. Historical design, superseded in part by ADR-020/021; see live core demonstration.

## Second live acceptance refinement (ADR-020)
Second live sample made nine failed planner validation attempts and exceeded the 180-second deadline. Root cause of each rejection was not recorded in that result. The preferred native check_candidate tool argument is now a structured planning object, excluding architecture; application assembles the full candidate using latest successful observed architect artifact. No re-generation of architecture in planner tool argument; no change to schema, capacity or evidence acceptance. Legacy candidate_json remains supported for compatibility. Aggregate validation attempts are capped at 1 + max_revisions (default 3) in addition to global tool budget and specialist delegation caps. Failures include last actual validator errors and a safe indication if native tool arguments failed before callback. Deadline unchanged. Historical design; generic tool arguments superseded by ADR-021.

## Third live acceptance refinement (ADR-021)
The generic planning dictionary from ADR-020 was insufficient: last reported validation error was malformed deferred_requirements[0]. Replace it and legacy candidate_json with a single native typed function signature: requirements, assumptions, tasks, decisions. SDK-generated schema exposes nested required fields. Canonical full candidate is built by Python using observed architecture and computed optional deferral records. Unscheduled mandatory requirements remain invalid, and all prior independent validation, capacity, dependency and execution evidence gates remain. No model-generated deferral objects; no invented deferral motive; reason is a factual statement that tasks do not schedule the optional requirement. Retains public result contract and existing execution limits. Typed interface subsequently passed the fourth live sample; see live core demonstration.

## Live core demonstration
The corrected ADR-021 typed validation interface passed one actual Lehmus CLI run: supervisor, architect and planner all completed, consult_architect, consult_planner and check_candidate all succeeded; 29/30h, 5/5 requirements mapped, 28.112s supervisor duration. See VERIFICATION. This is the working core baseline for subsequent RAG/MCP extensions. Do not introduce redundant orchestration or extra model calls without a concrete reason. Broader reliability and semantic quality still need evaluation.

## Planned advanced capabilities (ADR-022)
Keep the proven supervisor/hierarchical baseline. Add opt-in interactive clarification through the existing supervisor, architecture alternatives, deterministic critical-path and scope optimization, structured risks, then an opt-in fourth native Critic agent. The Critic adds meaningful semantic review, not a mandatory extra model turn; actual native evidence is required for review claims. No new framework, persistence, retrieval, model, infrastructure or generic tool arguments are required by 01.6.1. Later subphases define their own typed contracts and tests before implementation.

## Interactive requirement clarification (01.6.1)
Opt-in path: CLI or future UI -> existing native supervisor with conditional clarification prompt -> either structured incomplete notice before any native tool call, or unchanged full delegation. User supplies answers, caller adds them to the original request in transient history, then calls the same run_plan with a fresh agent bundle. At most two answered rounds, 1–3 questions each, fixed input bounds. No new agent, forced extra LLM turn, automatic retry on validation failure or persistent storage. Existing per-run limits apply to each turn; the final output reports answered rounds and current-run trace only. Application rejects invalid, late and unsafe notices. See CONTRACTS and ADR-023. Offline native synthetic gateway and one live interactive scenario passed. See VERIFICATION: two question rounds, six answers, successful bounded planner recovery and final validated plan.

## Architecture alternatives (Phase 01.6.2)
The Software Architect chooses a single selected pattern/stack and emits two or three rejected alternatives with advantages, disadvantages and explicit reasons. The supervisor delegates the same native architect tool; the planner plans selected design only. The existing typed validation callback receives requirements/assumptions/tasks/decisions and the application attaches the full observed architecture (including alternatives). Structural validation before native architect success and final validation reject malformed/duplicate patterns; canonical fingerprints prevent comparison replacement after validation. No extra agents or mandatory model turns, no retrieval claims or invented comparative measurements. The renderer includes qualitative comparison. See ADR-024. Corrected live comparison passed after ADR-025; see VERIFICATION.

## Exact architecture coverage handoff (ADR-025)
First comparison live sample failed because a scheduled ID lacked an architecture component. Planner no longer depends solely on a potentially incomplete supervisor summary: native agent middleware supplies the observed selected architecture and exact union of component requirement IDs before the native planner model turn. Validator returns targeted model-only coverage feedback and a distinct mandatory-coverage category; missing mandatory coverage requires architecture revision, while unsupported optional work can be deferred by planner. The supervisor still chooses actual native delegations; final candidate includes full original comparison and exact evidence checks. No synthetic execution/automatic mapping fabrication, no new agent/tool/model call, no timeout increase. See VERIFICATION for failed live run and offline recovery tests.

Observed corrected live run: layered n-tier selected, microservices and serverless rejected with qualitative reasons, 8/8 requirements mapped, 28/30h, four successful native calls. Two architect invocations, first validation successful. This is structural evidence, not proof of optimality. No further architectural changes in this evidence update.

## Deterministic planning analysis (01.6.3 / ADR-026)
Existing native planner check_candidate remains the single tool. After full original candidate validation, if capacity is the sole error, application computes dependency/optional-feature closure, protects all mandatory tasks and mappings, greedily selects remaining optional bundles by priority and revalidates the actual reduced candidate. Preserves original task estimates/edges and selected architect artifact. Callback returns actual candidate reference and optional scope metadata, stored with exact candidate fingerprint. No synthetic trace/new model step. Final independent validation and matching evidence gates unchanged. Deterministic critical path/earliest/latest/slack/tied-count are recomputed from accepted tasks and rendered; distinction between total effort and ideal unlimited-resource parallel time. No resource leveling, calendar schedule, global scope optimum or semantic guarantee. See CONTRACTS v0.5. Offline verified; live pending.

## Architect prerequisite and recovery (ADR-027)
Native function middleware returns a structured valid=false notice with fixed validator field paths and explicit correction instructions for rejected architect artifacts; next native architect receives the same safe feedback. Premature planner invocations are intercepted before native agent dispatch; count toward aggregate tool budget, not specialist revision allowance. The original ADR-027 reset policy was superseded by ADR-028 transactional promotion; rejected revisions are never accepted, but prior accepted artifacts are retained. Supervisor still chooses repair or stop; strict schema, existing limits, candidate references and native evidence unchanged. No new required LLM calls, configuration or dependencies. See VERIFICATION for user-reported failure and actual native synthetic wire regression. The model may still fail to repair invalid mappings; do not claim reliable live recovery based only on scripted responses.

## Transactional architecture revisions (ADR-028)
ADR-028 supersedes the destructive reset in ADR-027: architecture revision is transactional. Only a structurally accepted replacement updates the latest accepted artifact; failed revisions preserve it. Native architect still returns the exact seven-field object, and the application supplies explicit accepted/rejected tool envelopes with remaining architect attempts, safe error fields and previous accepted artifact if available. The supervisor should plan with a design satisfying the original mandatory requirements and constraints rather than request cosmetic revisions. At the architect cap, an intercepted call returns a recoverable notice if a prior accepted design exists, with no new architect invocation; it consumes aggregate tool budget. Without an accepted design, the architect cap remains terminal. A rejected or insufficient retained design cannot bypass mandatory coverage, other candidate validation or matching native evidence. No automatic architecture creation, no forced model sequence, no increased limits, no new dependencies or settings.

## Observed live critical-path result (01.6.3)
Corrected live sample passed with 29h effort, 24h ideal parallel duration, one longest path and one explicitly deferred optional requirement. No automatic task removal or architect revision recovery was triggered in that run. See VERIFICATION. The proposed project's Python 3.11/Docker Compose stack is not PlanForge's own Python 3.12 runtime or Docker implementation.

## Risk screening (01.6.4 / ADR-029)
ADR-029: application-owned deterministic advisory risk screening of the independently accepted final scope. No new required LLM output, agent, tool argument or model call; existing architect/planner consider risks in existing tradeoffs/assumptions/criteria/decisions. Derive a bounded register (at most eight entries) using fixed rules for effort reserve, critical dependencies, access controls, potential ownership gaps, external integration, persistence, quality and deferred scope. Likelihood/impact are qualitative heuristics, not measurements. Tight reserve is <=10% of capacity; explicit assumption recorded. Feature checks use accepted scheduled requirements/tasks and active selected components, not rejected alternatives or deferred-only scope. Every entry references existing retained task IDs and scheduled requirement IDs; raw model prose is not copied into risk entries. Stable IDs/order; no mutation of candidate, estimates, dependencies, validation or execution evidence. Mitigations are recommendations, not automatically scheduled work. Keyword screening cannot establish security or semantic completeness; the optional independent Critic in 01.6.5 adds deeper review. Risk register generated in application-owned result construction, after independent structural/native evidence gates, and rendered deterministically. No synthetic agent/tool trace. Existing three native agents remain unchanged in number. See CONTRACTS v0.6. Offline passed; live pending.

## Observed live risk screening (01.6.4)
Live sample complete, seven advisory findings in accepted scope, 28/30h; three successful native tools, final turn 21.423s. No new agent/tool invocation. See VERIFICATION and EVALUATION. This is rule-based screening, not an independent LLM review.

## Optional independent native Critic (01.6.5 / ADR-030)
ADR-030: explicit opt-in --critic / run_plan(critic_enabled=True) constructs a fourth distinct native PlanCritic agent with no tools. The supervisor uses native consult_critic agent-as-tool after a successfully published planner reference. Application middleware injects the exact run-local validated candidate, original request, clarification history, trusted capacity, computed planning analysis and risk register; the specialist reviews these instead of a supervisor paraphrase. Review is strict JSON with verdict approve/revise, summary and at most five findings; findings have major/minor severity, issue, recommendation and actual task/requirement IDs (empty arrays for project-wide findings). Approve cannot contain major findings; revise requires one or more major findings. Reject unknown/duplicate IDs, unexpected keys, nonprintable/oversized text and configured credential. Approval is bound to the exact canonical candidate fingerprint, recorded only after observed native specialist execution; it never replaces structural/native validation. The supervisor decides targeted specialist revision and re-review within existing aggregate tool, validation, deadline and per-specialist caps. Prior review feedback and candidate supplied directly to a subsequent planner invocation. Preserve requirement records from the first accepted review in the final candidate (new requirements may be added, not silently replacing earlier records). A missing or nonapproving review in opt-in mode prevents completion. Premature critic call is intercepted before native dispatch, counts toward aggregate budget but not specialist revision allowance. No new required calls in default mode; no new dependencies, environment variables, provider or planner tool arguments. Critic is independent in role, not an independently trained model; qualitative semantic approval is advisory and does not guarantee correctness/security. No saved review history, raw rejected responses, credentials or opaque candidate references in final result.

```mermaid
flowchart TD
 S[Requirements Engineer / Supervisor] <-->|consult_architect| A[SoftwareArchitect]
 S <-->|consult_planner| P[ProjectPlanner]
 P --> V[check_candidate / deterministic validation]
 V --> C[Published validated candidate]
 S <-->|consult_critic, opt-in| Q[PlanCritic]
 C --> Q
 Q --> R[Approve or revise]
 R --> S
 S --> O[Final validation and exact review evidence]
```

### Native agent inventory for final agent-table deliverable (Phase 07)
| Native role | Responsibility | Tools available in Phase 01.7.4 | Pattern |
|---|---|---|---|
| RequirementsEngineer | Requirements, clarification, dynamic orchestration, final selection | consult_architect, consult_planner, get_run_status; consult_critic only when opted in | Supervisor / hierarchical |
| SoftwareArchitect | Architecture selection, alternatives, requirement mapping | check_architecture_coverage; search_knowledge (added Phase 02) | Specialist agent-as-tool |
| ProjectPlanner | Task graph, estimates, acceptance criteria, bounded revision | check_candidate (typed deterministic validation, scope reduction), analyze_task_schedule | Generator specialist |
| PlanCritic | Independent semantic review, concrete findings and approve/revise feedback | None | Generator–Critic, opt-in native agent-as-tool |

This inventory is the implemented role description, not the final submitted PPTX. All enabled roles use the same configured Lehmus model via native framework; independent role/prompt, not separate trained model. Native Critic and managed capture have live functional evidence; the post-audit corrected gate and optional advisory live invocation evidence remain pending.

## Operational architecture (ADR-033/034; core and MCP implemented, UI planned)

```mermaid
flowchart TD
  CLI[CLI] --> RM[Shared run manager]
  UI[Streamlit workspace] --> RM
  RM --> CORE[Existing native supervisor and specialists]
  CORE --> OBS[Native agent/chat/function hooks]
  CORE --> TOOLS[Typed deterministic tools / later RAG and MCP]
  TOOLS --> OBS
  RM --> OBS
  OBS --> REDACT[Redaction and bounded event sink]
  REDACT --> J[(Execution journal SQLite)]
  J --> UI
  J --> EXP[Redacted replay/export]
  TOOLS --> PM[(Project SQLite via scoped MCP)]
```

Phase 01.7 adds separate journal, run lifecycle, cancellation, model/session/retry caps, no-progress guard and advisory native tools. All hooks observe actual messages/tool boundaries; no fabricated timeline or forced specialist sequence. Existing compact trace stays; full observable capture is a separate bounded redacted journal (not hidden reasoning or project memory). Phase 02/03 integrate their tools into the same budgets/event sink; project DB remains distinct. Phase 04 local dashboard reads journal by ordered cursor and uses shared run manager/project service; no independent agent execution. See PHASE_01_7.md and PHASE_04.md for exact planned inventory and controls. The #74 historical inventory was 6 default/7 opt-in; Phase 02 added search_knowledge, giving 7/8 in unselected mode. Accepted Phase 03 adds two Supervisor read-only MCP tools only in selected-project mode (9/10). No enterprise SaaS or external telemetry.

## Implemented journal and native capture boundary (#51/#52)
Phase 01.7.1 PR #58 merged at d17a503702aebc202a7d35a7b88bdd84dc61dd21; original source tip 61dee68000996a34124b69babd6ff9dd87325dc3 verified second parent and retained feat/p01-07-01-journal. Initial CI 48255519640 failed on missing MAX_EVENTS import; corrected, added cross-connection alias regression. Final CI 48255702067/job 148136754399 passed 199 tests in 3.127s, locked sync/compile/import/unchanged lock; issue #51 closed.
Phase 01.7.2 (#52): ExecutionCapture observes pinned SDK AgentContext and ChatContext (including finalized streaming response hooks) and outer native function boundary; BoundTools still owns admission/validation/evidence. Capture actual visible content types and safe errors only; no reasoning/protected data, raw provider envelopes/headers or arbitrary SDK serialization. Journal events carry parent span links, chronological sequence and durations, actual requested/admitted/blocked tool boundaries, native result and app envelope, before-scope proposal, structural candidate and review artifacts linked by run-local alias, final validation/PlanResult and summary. Actual per-chat logical turns and available usage fields counted once; partial/missing totals null with observed subtotal/coverage, transport attempts/retries unavailable until #53. Default CLI creates local detailed journal and prints run ID/capture status to stderr; --journal-mode metadata omits visible payload but keeps trusted metrics; --journal-list/--journal-show RUN_ID read/export offline. Clarification turns share session and parent_run_id; accepted answers logged on next run, human-wait/cancel/retry queue and crash reconciliation remain #53. Direct run_plan optional trusted run_context preserves legacy default result/trace; run_observed_plan finalizes managed turn and fails closed on journal write failure. No new dependencies or settings. SDK stream finalization, wire counts and redaction checked by new synthetic tests; CI/live pending until actual evidence.
RunManager was integrated in #53; dashboard in Phase 04 remains planned.

## Application-owned candidate handoff (ADR-039 / #53C)
ADR-039 / #53C: native Planner completes with exactly {publish:true}; supervisor selects exactly {select:"latest_published_candidate"}. Python owns identifiers and publication; no extra required model calls, no tool signature/PlanResult/dependency/setting changes. Each admitted planner delegation owns a context-local invocation receipt, architecture fingerprint and ordered validation-attempt receipts. A successful callback must belong to that started invocation and actual native check_candidate boundary, produce a trusted reference and be matched by the actual successful tool return. Require normally finalized native Planner response (stop), no blocked/expired state, no overlapping checks, latest validation successful and architecture unchanged. Fixed publish signal resolves only one distinct validated candidate in this invocation (duplicate identical checks allowed); legacy exact last reference can explicitly select the latest checked candidate even with multiple distinct checks. A well-formed unknown CAND-24hex echo may be treated only as a completion signal for a single unambiguous current-invocation checked candidate, not as a valid identifier; reject known stale/earlier refs, malformed outputs, later failed validation, missing callback/native completion, credential content, changed architecture, or explicit blocked notice. Preserve exact legacy planning triplet compatibility only when it matches the last checked candidate; this legacy form provides full-candidate evidence but does not publish an opaque ref. Final full candidate must have exact invocation-bound accepted digest in addition to original evidence checks. New admitted planner or changed accepted architecture clears implicit latest pointer; prior explicitly published references retain historical exact evidence (legacy explicit selection only). Supervisor fixed selection resolves latest published candidate; existing unknown supervisor references still fail closed, and premature-review bounded continuation supports fixed selection. Critic independently reviews exact published candidate, original requirement baseline and approval gates unchanged. Raw response remains redacted diagnostic artifact; recovered bad echo stored as rejected, separate accepted publication event with true reference alias, counters and reason codes. Rejected planner output is replaced with fixed structured failure envelope (valid=false, reason/error code, remaining planner/validation/tool budgets and next action) rather than forwarding raw candidate_ref. No mandatory extra model turn or increased caps. Transport retries and managed lifecycle remain #53 later slices.

## Provider transport boundary (ADR-040)
ADR-040 / #53D: use the locked native Agent Framework Chat Completions client with injected AsyncOpenAI(max_retries=0) and HTTPX AsyncHTTPTransport(retries=0). Existing lock resolves openai 3.66.0, httpx 0.28.1 and agent-framework-openai 1.18.2; no dependency or lock change. Managed run owns and closes client. Explicit base URL/model/key, TLS verification, no redirects or ambient proxy configuration. Only exact configured POST /chat/completions is eligible, with a buffered SDK-generated body; never replay a tool, whole agent/workflow, Responses operation or project write. Bind each actual transport request to one admitted logical turn via SDK pull-context hook, reject unexpected duplicate SDK requests, preserve native parsing/function invocation and acceptance gates. PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS=45 (5–180), PLANFORGE_MAX_PROVIDER_RETRIES=2 (0–3), one retry per logical turn and total attempts <= model-turn ceiling + retry cap (42 defaults). Absolute attempt deadline min(run deadline, attempt start+timeout), including successful body reads; no retry after success headers, partial stream, cancellation, write error, unknown/TLS connect failure, permanent status, auth/schema/quota, or explicit provider retry opt-out. Allow transient pre-header connect/timeout classification and HTTP 408/429/502/503/504; 429 bounded error-code inspection for quota exhaustion. Exponential backoff base 250ms plus 0–250ms jitter; respect valid Retry-After (seconds/date) or decline if outside remaining deadline. Retry only stateless inference; a pre-header timeout may still have cost or upstream execution, no server-side cancellation or duplicate-billing guarantee. Sticky terminal provider error stops further admissions; no whole-run retry. Journal provider_attempt/provider_attempt_end/provider_retry events correlated to actual logical model span; fixed codes/status/delay/duration, no raw body/header/URL/exception. Distinguish body EOF vs response close and SDK finalized response; transport counts mean observed local dispatches, not remote execution; unknown/null for injected unmanaged fixtures or preflight without established transport. Actual token usage still derived once per successful SDK model response; failed attempt token costs unknown. Settings in immutable snapshot. Session limits, queue, cancellation and stale-run recovery remain #53E. No campus provider run by assistant.

## Managed lifecycle boundary (ADR-041)
ADR-041 / #53E: shared RunManager(settings,store?,runner?) async context owns one local journal workspace via stable sibling .manager.lock using nonblocking POSIX flock, restrictive regular file, never unlink; kernel releases on exit/crash. One active native run, PLANFORGE_MAX_QUEUED_RUNS=3 (0–10), FIFO queue; live sessions including human-wait bounded by 1+queue cap to limit in-memory requests/answers. Managed CLI and future UI use this service; low-level run_plan/run_observed_plan compatibility/test paths are not concurrent managed entry points. Single local user/POSIX local filesystem only, no Windows or network filesystem guarantee, no distributed lease or remote cancellation claim. Add managed_runs index (version-1 additive, FK cascade on retention), hashed opaque submission key, session_state and updated_at; existing v1 records unchanged. Create queued row and lifecycle event atomically before provider admission, started_at null until running, queued→running and running→cancelling transactional, at most one running/cancelling managed row, terminal immutable. Store waiting_for_input in control record only when terminal provider turn incomplete with questions, retain waiting run during automatic/explicit deletion; run_end preserves initial session state, control updated_at records later continued/closed state without rewriting terminal provider run. Queue cancellation never dispatches, running cancel sets sticky trusted flag and task cancellation, blocks further admissions and late acceptance even if cancellation swallowed. Capture close failure still finalizes with journal_failed where possible; storage failure stops managed dispatch. On exclusive startup recover queued/running/cancelling as interrupted (partial or metadata journal), close abandoned waiting sessions as interrupted, preserve earlier provider turn and never fabricate missing span completion/usage. Unmanaged legacy active rows not assumed stale; never run old unmanaged CLI concurrently. No raw queued request persisted, no replay or resume from diagnostic journal. Stable 32-hex application-generated submission ID; duplicate operation returns existing run ID within retention, no duplicate execution; same ID means same logical submission, caller must issue new ID for new intent; prior live result unavailable after restart, use journal. Manager mutation commands confined to owner asyncio loop; RunOptions frozen trusted capacity/flags/mode, start(request,options,submission_id), status(run_id), wait(run_id) shielded, answer(run_id,answers,submission_id) binds current exact question list, cancel(run_id), retry(run_id,request,options,submission_id) requires retained unsuccessful finished session and resupplied request, new session ID and attempt=1 linked to prior run. Ordinary session max 1 run, interactive max 3 runs/two answered rounds; fixed per-session Settings ceilings and per-turn reservations guarantee defaults 48 tools/120 logical turns/126 transport attempts/6 provider retries/540s active native timeout across clarification turns, no reset until explicit fresh session. Human/queue wait excluded, clamp next turn deadline to remaining monotonic active time; cancellation/timeout cooperative and cleanup may add wall time. Session_limits, session_reserved and prior active wall ms stored in safe snapshot, cumulative observed session_usage in summary (null for unavailable counts; diagnostic data not agent instructions/admission truth). Operator metadata cannot upgrade. CLI --retry-run RUN_ID requires --sample/--request again; default one-shot and existing interactive/output/exit contracts preserved, Ctrl-C closes manager, --journal-list/show remain offline readers; journal-show adds control for managed rows. Future Streamlit marshals commands onto owner loop, no duplicated orchestration. No new dependency/lockfile; no new native tool or model call. Full real lifecycle sample still required; no deliberate live faults. #54 precedes RAG.


## Optional automatic workflow recovery (ADR-042)
Only the shared manager may schedule one additional fresh native run under opt-in trusted settings, using its current session request, options and answered history. It accounts prior active time and cumulative usage, reserves one extra bounded turn, writes the linked child before dispatch, and reuses the active session slot ahead of queued unrelated sessions. Each execution builds a fresh native bundle with unchanged validation/review gates. No journal content is loaded into agent context; no project writes or automatic restart replay. The child decision and predecessor terminal result are separate observable records. Future UI follows the manager and journal linkage, not an independent retry loop.

## Native read-only advisory boundary (ADR-044)
Supervisor status, architect draft coverage and planner draft schedule are native SDK FunctionTools attached only to their owning agents. BoundTools admits and observes them under existing shared run limits; independent Critic remains tool-free. No extra required model turns, no alternative acceptance route. Pure planning_tools uses shared schemas and deterministic CPM, with trusted capacity and current RunState only. Advisory results cannot create candidate references, set approval or modify a draft. ADR-043 retains trusted latest reviewed candidate for the existing validation boundary, requiring task-specific reasons for decreases rather than mutating estimates.

## Phase 01 audit corrections (ADR-045)
ObserveAgents delivers original request/history/trusted capacity to both specialists in addition to the native delegation task, selected architecture and prior review. Original natural-language intent is still a semantic check, not a deterministic parser. BoundTools rejects stale final selection against latest accepted digest, unknown source IDs and unsafe architecture, and requires exact raw check_candidate fields; malformed checks consume both global and validation budgets and invalidate that invocation's latest receipt. Current structural rejection state is superseded only by actual matching native validation return. Empty finalized Critic content remains rejected; classify only current-candidate malformed output when no known current revise verdict or unresolved validation/unsafe failure. RunManager retains existing one-linked-recovery ceiling. Journal stores rejected attempts and separates execution errors from specialist artifact rejections. See PHASE_01_AUDIT.md.

## Post-acceptance audit (ADR-048)
Advisory application envelopes retain scalar current-tool remaining attempts and the complete trusted per-tool map. Literal/JSON-escaped configured credential guards are shared; explicit local CLI exports are exclusive owner-only POSIX files. No native role, tool input, limit, publication or PlanResult change.

## Phase 02.2 native retrieval extension

The existing native SoftwareArchitect has search_knowledge alongside coverage advice; no new agent or fixed model chain. One lazy local TF-IDF snapshot per bundle, strict role/input admission, bounded tool callback receipt and actual SDK return, per-invocation observed IDs and immutable cited evidence for accepted architecture/planner candidate. Revisions retain previous accepted evidence transactionally; only explicitly delivered retained citations and current returned rows are eligible. Planner validation, scope fit, risk analysis, coverage advice, final acceptance and exact Critic context use trusted evidence. Existing journal records native query, rows/scores, count, duration and controlled failure; metadata mode suppresses raw content. No corpus reads by the model, no network retrieval or write authority. Targeted native campus tool use passed in #7 and #85. Semantic citation correctness, ranking quality and independent human review remain Phase 06 evaluation. Historical Phase 01 sections describe their original implementation.

## Phase 02.3 expanded corpus and pre-Phase 03 audit
The explicit operator importer verifies pinned upstream Git objects and retains license notices, writes a normalized ignored local corpus atomically and never runs upstream code. Runtime remains local sparse TF-IDF (733 imported plus 15 bundled files measured on the owner's laptop). The exact source document identity is retained internally for offline anchor evaluation; native row schema and ranking unchanged. See PHASE_02.md and ADR-052. No MCP or project persistence until Phase 03.

## Phase 03.1 standalone project memory boundary
Separate SQLite repository owns projects and immutable accepted revisions; current pointer and accepted run ID update transactionally. Trusted application supplies validated canonical candidate, capacity and actual observed evidence; repository independently checks structure and stored integrity, not user consent or native execution. No journal read/replay, no extra native tool or model access in 03.1. #9 introduces scoped stdio protocol; #10 integrates trusted application authorization and actual acceptance. See PHASE_03.md and ADR-053.

## Phase 03.2 stdio boundary
Trusted host -> private selected-project scope -> real MCP SDK Client/stdio -> scoped server -> ProjectRepository. Four discovered project tools; selected-only list/read and exact one-shot create/save grants. No provider key, dotenv, arbitrary file/network tool or agent registration. Trusted host binds exact candidate digest, capacity, run and observed source records; child revalidates before transaction. #10 must establish consent and actual native acceptance before creating the grant. See PHASE_03.md.

## Selected project memory (#10 / ADR-055/056; accepted)
Trusted host chooses project; Supervisor read tools invoke actual scoped MCP stdio; Architect and Planner cannot read other project memory and no agent receives write grants. The read receipt and additive preservation checks enter the existing native validation gates. After a successful plan, the CLI/host reviews the immutable exact accepted candidate and asks for explicit save consent. An idle RunManager performs actual create/save via a separate one-shot granted child and links the write journal run to its completed planning run. Project revisions and diagnostic journal remain separate; uncertain write outcomes are reconciled via independent reads, never automatic replay. No new service, provider or dependency. Exact loaded baseline projection supplied to all specialists without historical citations. Live revision 1 → 2 and history acceptance verified; see PHASE_03_3.md.

## Pre-Phase 04 storage and lifecycle audit (ADR-057)

Read-only project inspection is independent of the mutation lease and uses existing-only SQLite access. Project creation and saving remain authorized manager operations. Journal retention temporarily protects a retained parent while admitting a linked child and during queued/running/cancelling execution; ordinary bounded retention resumes after terminal completion. A historical link may therefore outlive its retained target; UI must tolerate unavailable records. The journal binds its regular file identity, rejects redirected paths and refuses missing/replaced files. Selected-project MCP discovery checks every expected schema; response record values, operation-specific identity/revision and exact saved candidate are checked before use. Native model-facing baseline projection excludes historical source IDs and rows while preserving full host-side records. Timeout state is application-owned, not inferred from arbitrary incomplete notice prose. See CONTRACTS and PRE_PHASE_04_AUDIT.

## Phase 04.1 local application (ADR-058)

app.py delegates to planforge.ui.app; planforge.ui.workspace owns a single process-local registry, one worker thread and asyncio event loop, and the existing shared RunManager. All mutations are marshalled explicitly to that loop; UI waits only on short read queries and observes pending command futures. Retained-run selector reads persisted status; no recovery by replaying old inputs. Active status refresh uses a Streamlit fragment without resubmitting input. UI never constructs agents and never requests persistence grants. No new server or database beyond the local Streamlit listener and existing stores. Launcher uses existing Settings, loopback and disabled telemetry. Phase 04.2 adds actual event inspection; Phase 04.3 adds consent-bound save/create/history and exports.

## Phase 04.2 journal inspection (ADR-059)

The read-only JournalStore.inspection_page returns exact retained run/control, a bounded event page and matching artifacts atomically. Workspace marshals journal reads through the existing process owner and applies a configured-credential guard before view/export. planforge/ui/inspection.py derives graph, observed counters, filters and redacted diffs; planforge/ui/inspector.py renders these with safe text/JSON, graph from actual spans, and explicit terminal export. UI polls by sequence, never recreates model state from diagnostic history. Live manager snapshot still owns control/status and final acceptance. The independent retained-run navigation selects exact journal IDs, even if a live manager status lookup follows a recovery successor. No extra agent, database, service or dependency.

## Phase 04.3 project workspace (ADR-060)

Trusted explicit project create/save and journal maintenance commands marshal to the same owner loop. The UI receives only the detached result and save_available flag, not the receipt. RunManager uses a shared private eligibility check and rechecks authorization when saving; repository and MCP maintain actual scope and optimistic concurrency. Existing-only revision reads and exact terminal comparison artifacts are separate from writes. plan_views renders structured accepted live results and immutable saved records, reuses deterministic analyze_schedule for saved task schedules, and exports local bytes without arbitrary file paths. project_page handles project navigation, consent, operation outcomes, immutable revision comparisons and bounded retained history/maintenance. No separate agent orchestration, dependency or schema change.

## ADR-061 — Target web architecture (WEB.1 API accepted)

```mermaid
flowchart TD
  B[Browser: React and TypeScript] -->|same-origin JSON and SSE| A[FastAPI local API]
  A --> W[Single shared Workspace owner]
  CLI[CLI: separate exclusive process] --> M[RunManager]
  W --> M
  M --> N[Native agent orchestration and deterministic tools]
  N --> R[Local RAG]
  N --> C[Scoped MCP stdio]
  M --> J[(Execution journal)]
  C --> P[(Immutable project SQLite)]
```

The arrows show reuse, not concurrent CLI/web ownership. The shared bridge/projections live in planforge/workspace.py and planforge/inspection.py; legacy UI wrappers retired in WEB.5F. Target single HTTP process, one manager, built frontend served same origin; Vite proxy in development. See WEB_API.md for the implemented endpoints, strict local security and acceptance state. No new provider, agent, DB or public service. Use exact observed evidence. WEB.5F removes only the old presentation layer after actual replacement acceptance. Phase 05 adds multi-stage build and volume, not independent microservices.

## ADR-063 — Pre-WEB.2 consistency gate

[Audit #108](PRE_WEB2_AUDIT.md) hardens transport and journal projections without changing agents, stores, orchestration, native authorization or the ADR-061 two-workspace target. Actual runtime contract is WEB_API.md and generated OpenAPI. Complete exact PR/main CI before starting WEB.2. Dev proxy and production static/CSP acceptance remain future gates.
