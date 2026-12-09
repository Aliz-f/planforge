# PlanForge

An agentic software project planning system that converts natural-language ideas into grounded requirements, software architectures and feasible development roadmaps.

**Current status:** Phase 00, Phase 01 core, advanced planning (01.6.1–5), journal and managed operations (01.7.1–3F) are integrated. Phase 01.7.4 native planning tools were merged in PR #74 (290 tests, final/main CI passed). User-supplied normal live samples after #74 include one fail-closed incomplete run and one complete reviewed plan; neither invoked the three optional new tools. PR #75 / ADR-045 corrects lost original constraints, stale recovery diagnostics, stale candidate selection and strict validation boundaries; code CI passed 298 tests. Final corrected live acceptance remains open before RAG. See [Phase 01 audit](docs/PHASE_01_AUDIT.md), [STATUS](docs/STATUS.md) and [VERIFICATION](docs/VERIFICATION.md) for precise evidence and limitations. Broader reliability and semantic evaluation remain Phase 06.

## Development policy
Use issue-based feature branches and validated PRs. Merge commits only; preserve original commit SHAs in main and retain every development branch. No squash, rebase or automatic deletion. Peer approval optional. See [CONTRIBUTING](CONTRIBUTING.md) and ADR-015 for settings and verification.

## Documentation
- [AGENTS.md](AGENTS.md): required session startup and handover instructions for all coding assistants.
- [Specification](docs/SPECIFICATION.md), [architecture](docs/ARCHITECTURE.md), [contracts](docs/CONTRACTS.md), [decisions](docs/DECISIONS.md).
- [Phase 01 implementation plan](docs/PHASE_01.md): original five subphases, scope and evidence.
- [Phase 01.6 advanced planning](docs/PHASE_01_6.md): five additional capabilities.
- [Phase 01.7 observability and operational controls](docs/PHASE_01_7.md): current implementation and remaining gate, issues #51–54.
- [Phase 04 interactive workspace](docs/PHASE_04.md): expanded dashboard and run inspector, issues #11/#55/#56.
- [Repository consistency audit](docs/REPOSITORY_AUDIT.md): current code impact map and plan boundaries.
- [Roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md), [team workflow](CONTRIBUTING.md).
- [Configuration](docs/CONFIGURATION.md), [verification](docs/VERIFICATION.md), [evaluation](docs/EVALUATION.md), [AI usage](docs/AI_USAGE.md).
- [Development environment](docs/DEVELOPMENT.md): uv dependency policy and commands.
- [Local validation](docs/LOCAL_VALIDATION.md): copy-paste commands and validation gates.

## Setup (uv)
Install uv using https://docs.astral.sh/uv/getting-started/installation/ (Manjaro: `sudo pacman -S uv`). Python 3.12 is selected by .python-version; pyproject.toml restricts the supported minor version. Live tests require University of Oulu campus network or VPN.

    uv --version
    uv python install 3.12
    uv sync --locked
    uv run --locked python -m unittest discover -s tests -v
    uv run --locked python -m compileall -q planforge scripts
    test -f .env || cp .env.example .env
    # Edit .env locally with the course credential; set LEHMUS_API_MODE=chat_completions.
    uv run --locked python -m scripts.smoke_test

The initial sync needs access to package repositories (or a populated uv cache). After syncing, offline tests need no LLM, VPN or credentials. `uv run --locked --offline python -m unittest discover -s tests -v` checks without external network access; orchestration tests use a synthetic loopback HTTP server. The live smoke test must verify text, an actual function invocation and nested native agent delegation. UI, RAG, MCP, memory and Docker are planned, not yet implemented.

## Run the planner
Connect to campus/VPN with your local .env configured. The sample flag runs the actual native workflow, not a canned response.

    uv run --locked python -m planforge.cli --sample
    uv run --locked python -m planforge.cli --request "Plan a Python task manager with login and CRUD" --capacity-hours 30

For human-in-the-loop clarification, enable the optional mode. The supervisor may ask focused questions before calling specialists; answer in the terminal, or submit a blank answer to stop.

    uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60

At most two answered rounds, 1–3 questions per round. Capacity must still be provided explicitly. The standard sample and noninteractive command are unchanged. Questions and prompts go to stderr; stdout/export contain one final result. See PHASE_01_6 for scope and evidence.

For an explicit new file export:

    mkdir -p outputs
    uv run --locked python -m planforge.cli --sample --format json --output outputs/task-manager.json

JSON includes the rendered Markdown and observed trace. Exit codes: 0 complete, 2 incomplete/infeasible or invalid CLI usage, 1 execution/export error, 130 interrupted. Existing files are never overwritten by --output. Choose a new filename per run. See [sample requests](examples/README.md) and [LOCAL_VALIDATION](docs/LOCAL_VALIDATION.md). Core live acceptance passed in Phase 01.5; new extension live scenarios tracked separately; no RAG or persistence yet. Do not include secrets in request arguments or commit generated outputs.

Three-person team; no code reused from assignments 2 and 3. Final submission includes code or public repository link, report and agent table. Never commit credentials, student IDs, private course material or reflections. The personal reflection must be written without AI assistance.

### Architecture decisions
Every new complete plan includes one selected architecture (concrete stack, components, rationale and tradeoffs) and two or three distinct considered alternatives, with advantages, disadvantages and rejection reasons. The planner schedules only the selected design. Comparisons are qualitative and advisory, not independently measured benchmarks. See ADR-024 and PHASE_01_6.

### Planning analysis and capacity optimization
Every new complete plan includes computed total effort, remaining capacity, dependency-only ideal parallel duration, a representative critical path, tied-path count, all zero-slack tasks and earliest/latest timing. The ideal duration assumes unlimited resources, not calendar time or solo delivery duration. If capacity is the only validation failure, the native check_candidate tool conservatively selects optional feature bundles within capacity, retaining mandatory work and prerequisites. It does not change estimates or dependencies; all selected plans are revalidated. See ADR-026. A feasible proposal is unchanged; scope_optimization is null unless a capacity reduction was recorded for the accepted candidate. No extra CLI option, dependency or .env change.

### Risk register
Every accepted complete plan includes rule-based risk screening with qualitative likelihood, impact, evidence, assumptions, concrete mitigation and accepted task/requirement references. No new required model calls. Screening is advisory, not a vulnerability assessment or exhaustive review. Mitigations do not silently add work; review capacity if adopting them. See ADR-029.

### Optional independent Critic

    uv run --locked python -m planforge.cli --sample --critic

Use --critic to require an approving native semantic review of the exact accepted candidate. The supervisor can revise and revalidate within existing bounds; without approval, the run is incomplete. Default --sample still uses three agents. --interactive and --critic can be combined. No new .env variables or dependencies. Approval is advisory, not proof of correctness. See ADR-030.

## Approved next milestones (not implemented)
Phase 01.7 adds durable redacted execution journal, visible agent conversations/tool inputs/outputs, rejected and revised artifacts, usage metrics when available, live ordered events, cancellation, bounded retry/model/session controls and three optional deterministic native tools. Phase 01.7.4 registers 6 tools by default/7 with Critic; calls are optional except the original required workflow gates. Phase 04 becomes a full interactive Streamlit workspace with Activity, Conversations, Feedback, Plan, Metrics, run history, project management and exports. Journal v1 storage, native capture, shared managed run controls, bounded recovery and the three advisory tools are implemented. Compact PlanResult trace remains compatible. Phase 01.7 functional live acceptance passed; Phase 02 integrated RAG may proceed with owner coordination. See ADR-033/034.

### Execution journal (Phase 01.7.2)
Normal CLI runs persist a redacted local execution journal; detailed mode is default. Run ID appears at start and capture status at completion on stderr; stdout remains the plan. To omit message/tool payloads, use --journal-mode metadata (or set PLANFORGE_JOURNAL_MODE=metadata). Never enter secrets; redaction is best-effort and project text remains private. Inspect stored runs without VPN or LLM:

    uv run --locked python -m planforge.cli --journal-list
    uv run --locked python -m planforge.cli --journal-show RUN_ID
    mkdir -p outputs
    uv run --locked python -m planforge.cli --journal-show RUN_ID --output outputs/journal-RUN_ID.json

Replace RUN_ID with actual ID. Export is JSON, never raw provider data; output must be a new file. Usage not exposed by provider is null, with observed coverage and subtotal; hidden reasoning excluded. Shared lifecycle and interruption reconciliation integrated in #53E (PR #68; 264 tests passed, live managed path verified); UI remains Phase 04. See PHASE_01_7.md.

### Current operational safeguards (Phase 01.7.3A/B)
Native delegation argument preflight and narrow review whitespace canonicalization are integrated. Default 16 charged tool calls, three specialist attempts per role, 180-second wall deadline and new 40 logical model turns; two identical rejected actions at the same accepted state stop the run. Malformed delegation attempts consume aggregate budget, not specialist budget. Journal differentiates observed dispatch/return/acceptance and invalid arguments. Provider attempt timeout/retry, managed queue/session lifecycle and restart reconciliation are implemented; see the sections below. Existing caps are unchanged.

### Candidate publication reliability (Phase 01.7.3C)
The Planner uses a fixed publish=true JSON signal after a successful check; the supervisor selects the latest application-published candidate using a fixed selection signal. Python binds publication to the exact native invocation and its successful validation receipt. Unknown/stale references cannot themselves become accepted candidates; a well-shaped legacy echo error is recoverable only for a single eligible current-invocation candidate. Independent Critic approval remains mandatory in --critic mode. No new settings; #64 merged, 232 offline tests passed and main CI succeeded. Later managed live evidence is recorded in VERIFICATION; the corrected #54 functional live gate passed.

### Provider execution safeguards (Phase 01.7.3D)
Managed native Chat Completions has a single application-owned retry policy (SDK/HTTPX retries disabled): 45-second per-attempt deadline, at most one retry per logical model call and two per run, 42 transport attempts at default model-turn limit. Only classified transient inference failures are retried before successful response headers. Retry-After and deadline honored; no retry for partial response, auth/schema/quota/cancellation or project writes. Journal records actual local dispatch counts and safe error classifications, not remote execution or billing. Default settings apply automatically. No provider fallback. Shared lifecycle is next. PR #66 merged; 247 offline tests passed; no live retry claim.

### Shared lifecycle manager (Phase 01.7.3E)
Ordinary and interactive CLI use the same local RunManager intended for the future UI. One active run, default queue 3, durable queued/running/cancelling/terminal states, clarification session status, duplicate-submission protection, explicit fresh retry and interrupted restart recovery. Use `uv run --locked python -m planforge.cli --sample --critic --retry-run RUN_ID` to explicitly retry a retained unsuccessful run (resupply custom request and capacity for a custom project). `--journal-show RUN_ID` includes session control metadata. Pending request content lives only in memory, never automatically resumed. Manager uses a POSIX local filesystem lock next to the execution DB; concurrent CLI writers rejected, offline journal reads allowed. No remote cancellation guarantee. PR #68 merged; 264 tests and merged-main CI passed. Real managed CLI check passed; see docs/VERIFICATION.md. Phase 01.7.3F (#71, ADR-042) is integrated; Phase 01.7.4 (#54) implementation is merged in PR #74; audit corrections in PR #75 and final live gate remain tracked.

### Optional automatic recovery (Phase 01.7.3F)
Set `PLANFORGE_AUTO_RETRY_RUN=true` and `PLANFORGE_MAX_RUN_RETRIES=1` to opt into at most one additional linked managed run for classified failures. Default is off. CLI returns the final run result and prints both IDs when recovery occurs. No automatic replay after restart or retries for permanent, unsafe, cancelled or ambiguous operations. PR #72 merged; final and merged-main CI passed 278 tests. No live recovery claim.

### Native planning advice (Phase 01.7.4)
Supervisor get_run_status(), Architect check_architecture_coverage(requirements, architecture), Planner analyze_task_schedule(tasks) are optional deterministic read-only tools. Each allows two attempts within existing global limits. No extra mandatory model calls, no candidate reference or approval from advisory tools. The independent Critic remains tool-free. Critic-driven revisions require a new task-specific explanation decision for any retained task estimate decrease (Estimate revision ID: explanation). Final plan quality remains advisory. See ADR-043/044 and the live gate in docs/LOCAL_VALIDATION.md.

### Phase 01 live audit (ADR-045)
Original request/clarification context is delivered to both native specialists. Current validation errors are cleared after actual matching native return; a stale historical rejection does not prevent classified bounded recovery. Final selection must match the latest accepted planner artifact and exact review when enabled. Closed native schemas guard check_candidate and all three advisory tools; unknown source IDs and configured credential content cannot become accepted architecture artifacts. The report displays computed unallocated reserve percentage. Journal agent_errors means SDK agent execution errors; specialist_artifact_rejections counts rejected raw specialist artifacts separately. Actual semantic correctness is not guaranteed. See docs/PHASE_01_AUDIT.md and docs/LOCAL_VALIDATION.md.

**Latest live handover (ADR-046):** standard and corrected targeted live runs passed. The targeted c71ade10... run invoked all three advisory tools and all required acceptance tools, 35.421s, 41,345 tokens, 96 journal events, no failures or retries; exact Critic approval. PR #76 merged, 302 tests passed. Phase 01.7 functional gate satisfied. Coordinate Phase 02; broader semantic and operational evaluation remains Phase 06. See docs/PHASE_01_AUDIT.md.
