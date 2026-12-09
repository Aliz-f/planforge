# Local validation and merging

## Foundation (already merged)
From existing clean clone or clone repository first:

    gh repo clone Aliz-f/planforge
    cd planforge
    git fetch origin
    git switch main
    git pull --ff-only origin main

The foundation branch is retained for history only. Do not overwrite local edits or develop on it.

    uv --version
    uv python install 3.12
    uv lock --check
    uv sync --locked
    uv run --locked python --version
    uv run --locked python -m unittest discover -s tests -v
    uv run --locked python -m compileall -q planforge scripts
    test -f .env || cp .env.example .env
    git check-ignore .env

Edit .env locally (never share key), set LEHMUS_API_MODE=chat_completions (validated default, see ADR-013), and connect to university network/VPN. The diagnostic comparison already passed all native stages for Chat Completions on 2026-12-08; use the normal smoke below to verify the selected configuration.

    uv run --locked python -m scripts.smoke_test

If native function calling fails after text succeeds, run this single comparison (synthetic requests, no secrets or raw response text printed):

    uv run --locked python -m scripts.smoke_test --diagnose

It probes tool selection and delivery of a locally generated token using raw requests, then checks the native framework's text, local function and nested agent-as-tool callbacks on each API. Raw Responses replay is diagnostic only and may differ from the SDK's conversation protocol. Look for SUMMARY and Validated native modes. A raw-only pass does not satisfy the course gate. If one native mode passes, set LEHMUS_API_MODE to that value in .env and run the normal smoke test again. Do not select a mode or model based only on text success. Report only the sanitized diagnostic output (never .env or curl authorization headers).

Expected three PASS lines: text generation, native function call and result, native agent-as-tool delegation. Report sanitized output, Python and uv versions; if fail, do not approve compatibility. Check VPN, config, model and framework install. Do not print env or raw provider headers. The smoke probe is not the final multi-agent app.

## Validate and merge
Use GitHub PR page or gh pr checks <number> and gh pr view <number>. Inspect the diff, confirm relevant acceptance evidence and successful CI. No teammate review or formal PR approval is required. The author or authorized integration owner may merge only with standard merge commits and retained branches (ADR-015). First verify repository settings in CONTRIBUTING.md; do not merge until merge commits are enabled, squash/rebase disabled and automatic branch deletion disabled. For an open PR, substitute its number and source branch below (example uses the Phase 01 schemas branch):

    gh pr checks 19
    head=$(gh pr view 19 --json headRefOid --jq .headRefOid)
    gh pr merge 19 --merge --match-head-commit "$head"
    git fetch origin
    git merge-base --is-ancestor "$head" origin/main
    git ls-remote --exit-code --heads origin refs/heads/feat/p01-01-schemas

Both checks must succeed. Retain local and remote branches; never delete or rewrite the accepted branch. See CONTRIBUTING.md for general commands. Provider feasibility passed in diagnostics; production core live claim still requires its own live acceptance tests. Switch main and pull --ff-only after merge.

## Later phases
Use uv commands and the committed lockfile for every validation. Every PR lists exact offline commands and expected output, plus any live command requiring VPN. Integration PR must include sample run, actual traces, limits, and negative cases. Docker validation must include fresh build, localhost port, restart and persistence checks. Do not fabricate verification.

## Phase 01.1 (schema validation, no live API needed)
    git fetch origin
    git switch feat/p01-01-schemas
    git pull --ff-only
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p 'test_schemas.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked --offline python -m compileall -q planforge scripts

If not checked out before, use git switch --track origin/feat/p01-01-schemas. The subphase introduces no new dependency or .env variable. Expected schema tests: 14, whole suite: 37. Actual implementation CI passed 37 tests; evidence recorded in PR #19 and VERIFICATION. Once integrated, run the same tests on main. See PHASE_01.md for later gates.

## Phase 01.2 (native agent construction; offline)
    git fetch origin
    git switch feat/p01-02-native-agents
    git pull --ff-only
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p 'test_agents.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v

If not previously checked out, use git switch --track origin/feat/p01-02-native-agents. After merge use main instead. Expected 11 agent tests, 48 total. CI 48064776845 verified these counts. No live API needed, no new dependencies or configuration. Factory is not a user-facing runner; do not invoke unbounded agents directly as a production CLI. The live core acceptance is P01-05.

## Phase 01.3 (bounded orchestration; offline)
After merge use main. Before merge use feat/p01-03-orchestration from origin. Keep the completed branch unchanged.

    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p 'test_orchestration.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked --offline python -m compileall -q planforge scripts

Expected 16 orchestration tests, 64 total; implementation CI 48069239545 verified these. Real SDK with synthetic loopback HTTP/SSE responses, no Lehmus call or credentials; local sockets must be allowed. Negative boundary tests use mocks. No dependencies or env changes. Shared async run_plan is usable from Python; CLI and Markdown rendering follow 01.4. Real provider run is a separate campus/VPN acceptance in 01.5.

## Phase 01.4 (CLI / deterministic rendering)
Use main after PR #22 merge; before merge use feat/p01-04-cli. No dependency or .env changes.

    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p 'test_cli.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked python -m planforge.cli --help
    uv run --locked python -m planforge.cli --request "Build a task manager"

Initial implementation CI passed 78 tests; final suite expected 80 (16 CLI/render tests); verify current PR CI. Missing-capacity request is incomplete (exit 2, empty trace); it does not call Lehmus. Real sample requires campus/VPN and valid .env:

    uv run --locked python -m planforge.cli --sample
    mkdir -p outputs
    uv run --locked python -m planforge.cli --sample --format json --output outputs/task-manager.json

Each sample command is a separate real run. For acceptance use one JSON run (includes Markdown) and choose a new filename if repeating. Report status, validation, redacted trace and exit code; no keys or confidential project input. Expected complete for feasible sample is a test target, not a measured live result. P01-05 records live acceptance separately. See examples/README.md.

## Phase 01.5 acceptance retry
First sample failed closed. Use acceptance branch while PR is open:

    git fetch origin
    git switch --track origin/test/p01-05-acceptance
    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked python -m scripts.smoke_test
    mkdir -p outputs
    uv run --locked python -m planforge.cli --sample --format json --output "outputs/task-manager-retry-$(date +%Y%m%d-%H%M%S).json"

If branch already exists locally, git switch test/p01-05-acceptance and git pull --ff-only. VPN required for smoke and sample. Report status, validation, trace, reason and next_action only; no secrets. Expected success is complete with validation true and all three agents plus check_candidate success. A failure is useful evidence but not completion; do not overwrite previous export. See ADR-019.

### Retry after second live failure
If already on test/p01-05-acceptance, run git pull --ff-only. No .env change needed; leave 180-second timeout and default two revisions (three validation attempts). Use the same sample and fresh filename above. For concise output if jq is installed:

    uv run --locked python -m planforge.cli --sample --format json --output "outputs/task-manager-retry-$(date +%Y%m%d-%H%M%S).json" | jq '{status,validation,trace,reason,next_action}'

Do not treat jq's exit code as CLI acceptance (pipeline status can mask CLI exit). Share only status/validation/trace/reason/next_action. If still incomplete or error, the last actual safe validator errors should now be included when a callback rejected input; if argument validation failed before callback, a fixed diagnostic identifies that. The exact upstream cause may still need investigation.

### Retry after third live failure (ADR-021)
Do not change .env or increase timeout. On test/p01-05-acceptance, git pull --ff-only and run the sample once with a fresh output filename. The tool now has four required typed arguments, no deferral object supplied by the LLM. Expected acceptance is complete plus native evidence and valid=true. 92 offline tests at bef82974 passed; this is not a guarantee of live success. If unsuccessful, retain exact sanitized status/validation/trace. Do not report the project request as infeasible based only on a malformed model response.

### After successful fourth live run
The feasible sample passed with status complete, 29/30 h, zero errors, all three native tools successful and supervisor duration 28.112s. No need to repeat it solely for evidence. PR #23 is merged; use main and retain historical acceptance branch. Remaining checks are normal selected-mode smoke (#3) and difficult-scope live case in examples/README.md, tracked under Phase 06 (#13). Do not label those passed before actual evidence. Phase 01.6 extensions follow, no .env/dependency changes. Earlier retry commands are historical, not instructions to modify a merged branch.

## Phase 01.6.1 (interactive clarification)
Use main after PR #29 integration; branch feat/p01-06-01-clarification remains historical. No dependency or .env changes.

    uv sync --locked
    uv run --locked --offline python -m unittest discover -s tests -p 'test_clarification.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked python -m planforge.cli --help

Expected 14 clarification tests, 106 total; actual CI 48108943032 verified. Optional live test during Phase 06 (VPN):

    uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60 --format json

If the model asks questions, answer with non-sensitive project constraints; e.g., single vendor, product catalog/cart/order management, mock payment only, no production deployment. Blank answer or EOF stops. The agent may proceed directly if it judges the request clear; do not fabricate a question turn. Expected interactive evidence: structured questions before tools, answer continuation, final plan with clarification_rounds >0, valid complete and real native trace. Record actual outcome, not assumed success. Noninteractive --sample remains supported and does not need another live rerun solely for this extension.

### Recorded interactive demonstration
The user completed the online-store scenario above: two rounds/six answers, six mapped requirements, twelve tasks, 60/60h, complete and valid. First planner attempt failed; supervisor retried successfully; final-turn duration 54.906s. PR #29 merged and main CI 48109711058 passed. No need to rerun this successful demonstration solely for evidence. Broader reliability and clear-control live evaluation remain separate.

## Phase 01.6.2 architecture comparison
    uv run --locked --offline python -m unittest discover -s tests -p 'test_alternatives.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v

Optional live scenario (campus/VPN, existing .env, after integration):

    uv run --locked python -m planforge.cli --sample

Inspect selected pattern, concrete stack, two or three rejected options with advantages/disadvantages/reasons, structural validation and actual trace. No additional CLI flag. A successful old sample is historical; it does not prove new comparison generation. No dependency or .env changes. For JSON use --format json and inspect architecture.alternatives. Keep live quality verification separate from CI.

## Architecture coverage correction (ADR-025 / PR #33)
After merging, use git switch main and git pull --ff-only origin main. No dependency or .env changes. Optional verification: uv run --locked --offline python -m unittest discover -s tests -v (127 tests on correction). Live retry of the feasible sample is needed to verify real comparison: uv run --locked python -m planforge.cli --sample --format json. Preserve unchanged capacity, timeout and retry settings; no need to change the request. If failure persists, capture status/validation/trace, no credentials. First failed run is recorded in VERIFICATION; no claim that correction has passed Lehmus yet.

### Recorded corrected live comparison
The user reran --sample after PR #33 and returned complete, 28/30h, eight mapped requirements, seven tasks, two rejected alternatives, four successful native calls and one validation attempt. Final turn 46.852s. PR #33 and main CI 48123186759 passed. No further live rerun needed solely for evidence. Broader reliability and semantic assessment remain Phase 06 work.

## Phase 01.6.3 planning analysis and scope optimization
After PR #35 integration, use main. No dependency or .env changes.

    uv run --locked --offline python -m unittest discover -s tests -p 'test_planning_analysis.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked python -m planforge.cli --sample

Offline implementation CI 48132340283 verified 14 planning-analysis tests and 146 total. Live sample should show Critical path and dependency analysis and Scope optimization sections for complete result. Check total effort, ideal parallel duration, slack, actual native trace; ideal time not solo duration. To inspect structured output use --format json and keys planning_analysis / scope_optimization. A feasible proposal has null scope_optimization and is not modified; this does not prove live capacity reduction. Optional constrained scenario: --sample --capacity-hours 20; may return complete, reduced or incomplete depending on actual candidate. Record actual outcome; do not force arbitrary estimate reductions. No need to rerun prior live evidence solely for documentation.

## Corrected architect prerequisite (ADR-027 / PR #37)
After integration, git switch main; git pull --ff-only origin main. Run uv run --locked python -m planforge.cli --sample with unchanged settings. Expect complete plan with critical-path analysis if model provides valid architecture and tasks. A premature planner invocation cannot reach the native planner; rejected architect feedback is returned for bounded correction. Live retry remains unverified. Offline suite: 150 tests passed in CI 48138650867. Do not increase limits merely to bypass invalid mappings.

## Transactional architecture correction (ADR-028 / PR #39)
After merge, git switch main; git pull --ff-only origin main. Same command uv run --locked python -m planforge.cli --sample. No configuration changes. Offline suite 153 tests passed (48143712690). If native architect rejects a revision, retained accepted artifact remains available; actual final candidate still requires all mandatory coverage and matching native evidence. Corrected live sample pending; if incomplete, record actual new diagnostics and trace, not credentials. Do not increase limits merely to bypass invalid architecture.

### Recorded successful corrected 01.6.3 demonstration
User returned COMPLETE, 29/30h, 24h ideal parallel duration, one critical path and T4 slack 3h; all three native tool calls OK, supervisor 28.796s. PR #39 merged/main CI passed. No automatic scope reduction occurred; optional R5 was deferred by the model before validation. No need to rerun this successful sample solely for evidence. Evaluate a genuine over-capacity proposal and recovery separately in Phase 06, alongside remaining smoke/difficult scope checks.

## Phase 01.6.4 risk register
After PR #41 integration, use main. No dependency or .env changes.

    uv run --locked --offline python -m unittest discover -s tests -p 'test_risks.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked python -m planforge.cli --sample

Offline implementation CI 48173866347 passed 13 risk unit tests and 169 total. Complete live output should show Risk register and mitigation; JSON risk_register has stable risk IDs, evidence/assumption, qualitative levels, mitigations and scheduled task/requirement references. Failed plans have empty register. No extra model call; do not treat findings as proven vulnerabilities, measured probabilities or new scheduled work. Live result pending. Previous successful critical-path run need not be repeated solely for its own evidence.

### Recorded 01.6.4 live demonstration
User returned COMPLETE, 28/30h, seven advisory risks, six tasks, five scheduled requirements, all three native tool calls OK, supervisor 21.423s. Main CI 48174342406 passed. No further rerun needed solely for evidence. Actual mitigation implementation and independent semantic review remain separate.

## Phase 01.6.5 optional native Critic
After PR #43 integration, use main. No dependency or .env changes.

    uv run --locked --offline python -m unittest discover -s tests -p 'test_critic.py' -v
    uv run --locked --offline python -m unittest discover -s tests -v
    uv run --locked python -m planforge.cli --sample --critic

Offline implementation CI 48177381054 passed 182 tests (13 new). Complete opt-in output must show Independent Critic review with approve verdict and actual PlanCritic/consult_critic trace. If revise occurred, inspect actual revised plan and fresh approval; otherwise do not claim revision occurred. JSON --format json has critic_requested=true, critic_review object on accepted result. Incomplete results do not carry accepted review; use reason/diagnostics and trace. No need to rerun already successful ordinary sample solely for evidence. Live opt-in pending; existing campus/VPN needed. --interactive --critic combines modes.

PR #43 integrated at 634aa2866d83344901c0c55c9833b9406a003e72; original source tip 57683b8dce2df535c6e78c870d99ae67378d04e7 verified as second parent and retained feat/p01-06-05-critic remote branch. Final PR CI 48177893076 and merged-main CI 48178039515 passed. Main job 147873216580 logs confirm Python 3.12.16, 182 tests in 3.483s (OK), uv lock check/sync, compilation, SDK imports and unchanged lock. Live opt-in Critic demonstration remains pending; no claim of live semantic review or revision.

### Record the pending live Critic gate
Use a clean local main checkout and the existing campus/VPN configuration. Run a single real sample, saving its complete result locally with a unique filename. In a POSIX-compatible shell:

    git status --short
    git switch main
    git pull --ff-only origin main
    git rev-parse HEAD
    uv sync --locked
    mkdir -p outputs
    uv run --locked python -m planforge.cli --sample --critic --format json --output "outputs/critic-$(date +%Y%m%d-%H%M%S).json"
    echo "CLI exit code: $?"

Do not change capacity, timeout or revision limits to force success. Verify exit 0, status complete, validation.valid true, critic_requested true, critic_review.verdict approve, actual successful native architect/planner/check_candidate/consult_critic events, all mandatory mappings and effort within 30 hours. Inspect semantic security and testing criteria, including password storage, cross-user task ownership and notification test dependencies if applicable. These are review targets, not guaranteed findings. A first-pass approval is valid if the plan meets the requirements; do not claim a revision solely from repeated tool calls. The final JSON stores the accepted review only, not the history of earlier reviews. A revision-quality demonstration is separate if not observable. Share sanitized sample output and exact HEAD/exit code, not .env or credentials. If incomplete, record actual diagnostics and trace; do not start integrated RAG work until the live Critic gate is resolved or explicitly deferred.

### First live Critic failure (#45)

First user-run live Critic sample on 634aa2866d83344901c0c55c9833b9406a003e72 returned incomplete (CLI exit 2), 27/30h structurally checked candidate; architect 7784ms OK, initial planner tool error 0ms (cause unknown), subsequent planner 10188ms OK, check_candidate 4ms OK, supervisor 27891ms. No consult_critic invocation or accepted plan/review. The missing-review gate correctly rejected completion. PR #44 integration handover merged at f698b0cb665fbe2531da61bcd32dd375405216b9 after CI 48178484700 passed; source 4f975487cc0f1768c5fc28156d26319e49380ec2 verified second parent and retained.

After validated correction PR integration, update main and rerun the same opt-in JSON sample above with unchanged limits and a fresh output filename. Expect real consult_critic and approval, not just another valid candidate. A bounded supervisor continuation may appear as another supervisor agent_start/agent_end. Share the actual sanitized result and exit code; no credentials.

### Second live Critic failure (#48)

Second user-reported live opt-in run after the handoff correction: incomplete; architect 8670ms OK, planner 13574ms OK, check_candidate 3ms OK, two actual PlanCritic invocations rejected (2323ms and 4835ms), supervisor 43409ms. All four native roles started. No accepted plan or review; exact rejected payload, local SHA and exit code not supplied. Supervisor explicitly reported missing remaining Critic attempts. The original validator returned only a Boolean and the failure envelope omitted the attempt count. Exact rejection cause unknown.

After the correction passes CI and merges, rerun the same --sample --critic command from main with unchanged configuration. If incomplete, report the fixed field-path diagnostics and observed trace; do not share raw model payloads or credentials. Actual semantic review remains unverified.

### Successful third live Critic demonstration

Third user-reported live opt-in sample: COMPLETE, structural/execution checks PASS, 28/30h, eight requirements (five must, one should, two could), five scheduled and three explicitly deferred (R6 email reminders, R7 CSV export, R8 dark mode), seven tasks, selected Monolithic Flask MVC with two rejected alternatives, seven advisory risks. Native architect tool results error 1239ms, error 0ms (no specialist start; cause unknown), then OK 12992ms; planner OK 10961ms, nested check_candidate OK 3ms; PlanCritic OK 2159ms with approve verdict and no findings displayed; supervisor final turn 38463ms. Four successful tool calls and two failed calls. No Critic revision, no rejected review in this run, no premature-completion recovery or automatic scope reduction observed. Exact local HEAD/exit code and structured JSON not supplied. One successful functional demonstration after two failed runs, not a statistical reliability estimate.

Phase 01.6.5 functional live acceptance passed; all five advanced capabilities integrated and demonstrated. No further sample rerun required solely for evidence. Next Phase 01.7 #51–54 before Phase 02 #6/#7, per user-approved expanded roadmap. No RAG implemented in this session. Keep semantic review quality and live revise/re-review as evaluation tasks; see EVALUATION.md. No new runtime or configuration changes.

## Planned Phase 01.7 / 04 gates (not executable yet)
For each #51–54 PR run uv lock --check, uv sync --locked, uv run --locked --offline python -m unittest discover -s tests -v, uv run --locked --offline python -m compileall -q planforge scripts. Use new targeted tests for journal store/redactor, native capture, lifecycle/limits and tools as implemented. Keep existing CLI sample working. After #54 integrated, run one real campus --sample --critic with managed detailed journal, inspect actual visible messages/tool args/results/rejected artifacts and metrics, verify final plan/trace, reopen persisted run offline; report exact HEAD, exit status, sanitized summary and any unavailable fields. Never share raw sensitive content. Run cancellation/timeout/retry/invalid-input and restart checks via synthetic gateway first. No command for unimplemented journal/UI flags is promised. Phase 04 demonstrate interactive Streamlit start, clarification, cancel, live timeline, history replay and explicit project save/continue; actual command added with implementation. See PHASE_01_7.md and PHASE_04.md.

## Phase 01.7.1/2 implementation validation
Phase 01.7.1 PR #58 merged at d17a503702aebc202a7d35a7b88bdd84dc61dd21; original source tip 61dee68000996a34124b69babd6ff9dd87325dc3 verified second parent and retained feat/p01-07-01-journal. Initial CI 48255519640 failed on missing MAX_EVENTS import; corrected, added cross-connection alias regression. Final CI 48255702067/job 148136754399 passed 199 tests in 3.127s, locked sync/compile/import/unchanged lock; issue #51 closed.
Run locked offline suite; new journal tests use temporary SQLite DBs and actual SDK loopback HTTP/SSE for #52, no campus credential. Once #52 CI passes, from updated main on campus/VPN:

    uv run --locked python -m planforge.cli --sample --critic
    uv run --locked python -m planforge.cli --journal-list
    uv run --locked python -m planforge.cli --journal-show RUN_ID

Replace RUN_ID with printed stderr ID; inspect terminal record, request, actual roles/messages, tool args/results, rejected/accepted artifacts, final summary and token coverage. Never send raw sensitive journal to chat/issue; share safe summary and counts/diagnostics only. Offline replay works without VPN; live verification separate. No rerun required solely for old phase 01.6 evidence.

Corrected native capture CI 48257614538 passed 211 tests. Final integration revision adds active cursor regression and run ID at creation. Use actual --journal-list/--journal-show after provider execution or in another terminal while the run is active. Do not equate complete journal status with complete plan status, nor share unreviewed full raw project text. Keep #53 lifecycle and #54 final live gate separate.

#59 is merged and final 212-test CI/main push CI succeeded. Actual campus journal capture is the remaining live check; run the documented sample and inspect the safe local summary. Next implementation #53. Do not send complete sensitive journal exports or .env values.

## Phase 01.7.3A/B local check
01.7.3A and B integrated: PR #61 at 41ad95f5f63c98c780842d7516a824c502e9a1e7, source 08797a72a824ea12372cee4d716d1c6e80092989 retained and verified second parent; CI 48261982123/job 148157873440 passed 216 tests, merged-main CI 48262195808 passed. PR #62 at 57aee955cac0a7e908d450de8224eb3be2e92747, source 5da2a8e3d7cb409fa0348c7590a2a933340aa6fc retained and verified second parent; CI 48262752749/job 148160490495 passed 220 tests in 10.889s. #62 merged-main CI 48262993435 pending at drafting. Native synthetic SDK verifies malformed arguments do not spend specialist attempts, narrow Unicode prose normalization, actual model-turn ceiling and repeated rejection guard; no budgets raised, native exact review remains required. Some forced nested planner terminations emit sanitized SDK AttributeError warnings while application returns controlled incomplete and wire counts respect caps. Investigate this in provider/lifecycle work without enabling detailed provider errors. No new campus execution. #53 remains open, next transport attempt timeout/retry and shared managed session lifecycle, queue, cancellation and restart. Full live acceptance and #54 still precede RAG.
For a real sample, update main, uv sync --locked, then uv run --locked python -m planforge.cli --sample --critic. Inspect the new --journal-show RUN_ID summary and tool metrics; verify actual approval and complete plan or retain failure details. Do not overwrite or edit the prior failed journal. No increase to limits needed for this regression. Transport retries and shared lifecycle are still pending.

## Phase 01.7.3C live regression
After the implementation PR passes CI and merges, pull main, uv sync --locked, run uv run --locked python -m planforge.cli --sample --critic. Inspect --journal-show RUN_ID for the exact publication decision (stage candidate_publication), actual Critic invocation/review and final validation. Do not overwrite failed-run-02; keep prior records for comparison. No budget increase. Offline test evidence does not establish live acceptance. Share a sanitized summary rather than private raw logs.

#64 is merged; final 232-test PR CI and merged-main CI passed. Use the same synthetic task-manager request with current defaults, not increased limits. Prior failed journal remains immutable. Check whether a native Critic review and final acceptance actually occur.

## Phase 01.7.3D provider controls live check
User-supplied third live sample report (2026-12-09, after #64): COMPLETE, validation PASS, 27/30h, eight requirements scheduled (7 must, 1 could), eight tasks, no deferrals or capacity removal, ideal dependency duration 14h, critical T1→T3→T4→T6. Four native tools succeeded first attempt: architect 10,145ms, planner 12,187ms (nested check 94ms), critic 2,960ms; supervisor 30,653ms. Actual Critic approve with minor ownership/cross-user access-control finding (T4/T7/T8, R1); separate semantic concern for #13, not proof of security. Exact checkout SHA, journal run ID, publication mode, token usage and journal completeness not supplied. #65 merged-main CI 48267660494 succeeded. Issue #53 comment 7546291600 records evidence.
After PR #66 CI/merge, pull main, uv sync --locked, run uv run --locked python -m planforge.cli --sample --critic. Inspect --journal-show RUN_ID summary metrics: transport_observed, transport_attempts, transport_retries, transport_errors, model_turns, provider_failure_code, usage coverage. No-fault normal sample should show transport_attempts equal to actual logical turns and retries=0; verify events, do not manufacture a fault against the campus service. Controlled retry faults are offline fixtures only. Do not send secrets or unreviewed full journal. #53E lifecycle remains pending.

#66 merged and final 247-test CI passed. Normal live transport confirmation is still pending; do not intentionally provoke rate limits or failures against Lehmus. Use the same sample and inspect the transport metrics and publication event. Next #53E.

## Phase 01.7.3E managed CLI live verification
2026-12-09 live #53D acceptance (issue #53 comment 7547447288; user report and complete detailed journal, checkout SHA not independently recorded): COMPLETE, 22/30h, 5 requirements (4 must, 1 could), 7 tasks, 16h ideal dependency duration, 8h reserve. Wall 29,304ms, 8 logical turns/8 actual provider spans, all HTTP 200/body_eof, zero retries/errors, 4 accepted tools, one validation, one application-managed publication (fixed publish/select), actual approving Critic, no reference recovery. 19,708 input + 4,983 output = 24,691 reported tokens, 8/8 usage coverage, 70 consecutive events, 6 artifacts, zero omissions, complete capture. Real normal provider path verified, retry/deadline fault behavior offline only. #67 main CI 48273178978 passed. Semantic evaluation #13: mandatory documentation depends on optional notifications (protects optional closure), auth task parallel with user model, missing explicit cross-user authorization and negative tests despite Critic approve, simulated notifications. No raw export committed.
After PR #68 passes CI and merges: pull main, uv sync --locked, run uv run --locked python -m planforge.cli --sample --critic. Inspect --journal-show RUN_ID: lifecycle queued/running, control.session_state=completed, run terminal, session_limits/session_reserved, actual cumulative session_usage equals single-run charged counters. Optional normal interactive check uses --interactive with an ambiguous sample and answers; expect terminal incomplete question turn, waiting_for_input, then fresh linked run with same session. Use Ctrl-C for intentional operator cancellation only if needed; remote may continue. Do not deliberately induce campus faults or kill provider runs; offline native fixture and subprocess crash recovery are separate evidence. Explicit retry of retained failed/cancelled/interrupted/incomplete session: --sample --critic --retry-run RUN_ID (or --request plus --capacity-hours). No automatic replay. Verify exact checkout SHA locally and share safe summary only.

#68 merged; final 264-test PR and merged-main CI passed. Normal managed CLI sample remains to be verified. No deliberate campus fault required. Next #54 only after live gate.

## Managed CLI gate result (2026-12-09)
2026-12-09 user-run managed CLI live acceptance: supplied final Markdown and complete detailed JSON journal match exactly (local checkout SHA and exit code not supplied; managed settings/lifecycle identify the #68 implementation). Run c349214b2a3d4b408acd54400799517b, session acf58436925e4d76bf901cbb8fb10c3d, attempt 1, noninteractive with Critic. UTC creation 10:38:22.204, start 10:38:22.208, end 10:39:05.740; queued/running events 1/2, terminal event 131 completed/complete, control.session_state=completed, journal complete, zero omissions, 36 redaction markers across event/artifact records (not a count of unique secrets). 131 contiguous events, 11 artifacts; every parent span exists and every observed agent/tool/model/provider start has its matching end; accepted final artifact Markdown equals supplied text. 43,527ms reported wall duration; 15 logical requests/responses and 15 transport attempts, all 200/body_eof, zero transport retries/errors, no provider failure; 42,941 input + 7,287 output = 50,228 tokens, all three usage fields 15/15 coverage and independently summed from responses. Per-role model turns/tokens: supervisor 7/23,752; architect 1/2,381; planner 4/13,469; Critic 3/10,626. Seven SDK agent invocations/ends with zero SDK errors; eight requested/admitted/dispatched/native-returned tools, seven application-accepted, one rejected, zero blocked or malformed arguments. Session usage equals single-run charged counters: 8/16 tools, 15/40 logical model turns, 15/42 transport attempts, 0/2 transport retries, 43.527/180 active seconds; specialist attempts 1 architect, 2 planner, 3 Critic (cap), two validations/publications (no publication rejections/recoveries). No repeated-rejection stop. No credentials or raw export committed. #69 merged-main CI 48281826150 passed.

Actual live revise/re-review demonstrated: candidate 1 (27h, 20h ideal duration) passed structural validation (event 36) and publication (46); accepted Critic review at event 61 verdict revise with two major findings: no secure password hashing/verification and no per-user object access controls. Planner candidate 2 (29h, 21h ideal duration) validated (78) and published (88), retains all eight requirement records (seven must, optional notifications R8 deferred), adds bcrypt hashing/salting, login hash verification, user ownership checks on CRUD, cross-user negative tests and 2h estimated effort. Second Critic model response at event 100 had empty messages and stop despite successful provider transport, rejected review artifact 105 and application tool error 106; safe diagnostics 103/104 identify absent accepted artifact/strict JSON. Tool-end reason_code is null for this rejection; separate diagnostics still captured. Third review at 120 approved revised candidate alias (different from candidate 1); fixed select signal at 125, final structural/native gates 127/128 passed. No provider retry; this is bounded specialist revision/format recovery. Final selected Flask MVC/SQLite/SQLAlchemy/PyJWT/pytest architecture, 3 tasks: T1=8h, T2=12h independent, T3=9h depends on T1/T2; sum 29h, 1h reserve; critical path T2→T3, 21h ideal, T1 slack 4h; one optional requirement deferred, six advisory risks, no automatic scope reduction. Security-plan improvement is concrete but not proof of implementation correctness: bcrypt added to tasks/decisions but absent from canonical architecture stack; T2 depends on identity/auth contract in practice though graph has no T1 edge (could be parallel if interface agreed); revised test criteria no longer explicitly cover malformed input, unauthenticated/expired-token rejection or persistence recovery. Track semantic evaluation and diagnostic reason-code completeness in #13, not as evidence of tested app security. One successful live functional gate, not reliability estimate. Cancellation, queue, clarification, restart and provider-fault behavior verified offline, not live in this run; no new campus fault testing needed. #53 acceptance satisfied with offline and normal live evidence; next #54, integrated RAG after #54 live observable gate.


## Phase 01.7.3F automatic workflow recovery
Initial PR #72 CI 48307175938/job 148314522773 passed 272 tests (19.145s), lock check, locked sync, compilation and SDK imports. Run the full offline suite using `uv run --locked --offline python -m unittest discover -s tests -v`; controlled recovery failures are tested only using local synthetic HTTP/SDK fixtures. For ordinary live functional acceptance after integration, use `PLANFORGE_AUTO_RETRY_RUN=true PLANFORGE_MAX_RUN_RETRIES=1 uv run --locked python -m planforge.cli --sample --critic` with existing authorized provider setup; do not intentionally induce failures or increase limits. Inspect each emitted run ID with --journal-show, ensure same session and incremented attempt only if automatic recovery occurred, and verify exact native validation/Critic evidence. Normal live success is not proof of actual live recovery. No provider run performed by assistant.

PR #72 merged at 0fe1cd459165ed5816478374cc7d624da54df801; original source 522e6d15776c4fb7352fafaffb4a90032e06b592 verified second parent and retained feat/p01-07-03-auto-recovery. Final PR CI 48307854037/job 148316856542 passed 278 tests in 19.714s; merged-main CI 48308131154/job 148317821366 passed 278 tests in 20.077s, lock check, locked sync, compilation, SDK imports and unchanged manifest/lock. Issue #71 closed. No live campus execution or deliberate live faults. #54 is next; full live observable acceptance after #54 still gates RAG.


Export each journal run separately: `uv run --locked python -m planforge.cli --journal-show RUN_ID --output run-RUN_ID.json` (replace RUN_ID; fresh path only). Do not append successive JSON documents with shell redirection. If collecting multiple exports, explicitly build a JSON array with a JSON parser. The existing CLI already emits one JSON object per journal-show invocation.

## Phase 01.7.4 live observable acceptance (pending)
After successful offline CI and synchronization, use the authorized campus provider with existing .env settings. Do not copy secrets or deliberately induce failures. Run `PLANFORGE_AUTO_RETRY_RUN=true PLANFORGE_MAX_RUN_RETRIES=1 uv run --locked python -m planforge.cli --sample --critic`. Check final native validation and exact Critic approval, any revision decrease justification, and actual journal events/metrics. If optional tools are not invoked, use a targeted normal request: `uv run --locked python -m planforge.cli --request "Plan a small Python web task manager with authenticated CRUD, validation and tests, optional notifications. When helpful, use get_run_status, check_architecture_coverage and analyze_task_schedule before final selection." --capacity-hours 30 --critic`. Calls remain optional; do not claim a live invocation unless the journal records it. Use --journal-list and --journal-show RUN_ID --output fresh-run.json (no provider) to reopen persisted journal. Compare tool actor, arguments/result, admission and dispatch, advisory counters <=2, global limits, validation receipt and final result. Do not append JSON files. Full Phase 01.7 acceptance after live evidence; no RAG before gate.

## Phase 01 corrected live gate (ADR-045 / PR #75)
After successful CI and synchronization to merged main, run the ordinary sample with unchanged provider and limits: `PLANFORGE_AUTO_RETRY_RUN=true PLANFORGE_MAX_RUN_RETRIES=1 uv run --locked python -m planforge.cli --sample --critic`. Check that Python is retained as a mandatory constraint in requirement extraction, selected stack and tasks, actual approval is bound to the latest published candidate, and the computed reserve agrees with estimated effort. If an empty Critic response occurs, distinguish actual semantic revise from malformed output; check workflow_recovery_code, parent/session IDs and automatic_retries_used. Do not induce live faults or increase limits to force success. If automatic recovery occurs, export both linked runs separately. If no retry occurs, do not claim a live recovery demonstration.
For targeted optional-tool evidence, use a small request that explicitly requests planning diagnostics, not software features: `uv run --locked python -m planforge.cli --request "Plan a small Python web task manager with mandatory authentication, per-user CRUD, input validation and tests within 30 hours; notifications optional. As part of the planning process, use get_run_status once before delegation, ask the architect to use check_architecture_coverage once before returning the design, and ask the planner to use analyze_task_schedule once before check_candidate, if feasible within the existing limits. These are planning diagnostics, not product requirements. Preserve Python and report the actual unallocated reserve." --capacity-hours 30 --critic`. The system still permits optional tool selection; do not assert any invocation absent actual journal tool_requested/admitted/dispatched/returned events. Inspect metrics.runtime_counters.advisory_attempts, actor, output and caps, native validation and exact review. Export each run to a fresh JSON path using --journal-show RUN_ID --output journal-RUN_ID.json; open the file offline. Earlier #74 examples did not invoke any new tool despite suggesting use. Keep #54 open until corrected live gate and actual optional tool evidence are reviewed; Phase 06 retains broader semantic/statistical evaluation.

### Post-#76 targeted retest only
The normal post-#75 --sample --critic run passed (87836a0a48e2488490e911d3ad8af295); no repeat required solely for evidence. After pulling main, rerun the same targeted command above with recovery opt-in if desired. Coverage requirements must be an array of complete objects with exactly id, description, priority; schedule tasks must be full records. On malformed advice the envelope now includes safe field errors, advisory_attempts_remaining, tool_calls_remaining and next_action. If optional budget is exhausted the agent should skip advice, not increase limits or repeat. For full #54 live evidence require successful actual native get_run_status, check_architecture_coverage and analyze_task_schedule in a complete validated reviewed run (not merely names in prompts or blocked attempts); inspect separate detailed journal export. A complete plan without optional advice is valid but does not demonstrate the outstanding tools. No fault induction.

### Final Phase 01.7 live gate — accepted
Standard and corrected targeted live runs passed; final targeted c71ade10bb7a423fa0c141a3cb3ac470 invoked all seven native tools, including all three advisory tools, with exact Critic approval, both final gates and complete exported journal. No further sample rerun required solely for this gate. Export was read and reconciled offline; exact local HEAD/exit and separate disconnected DB replay not independently observed. Offline CLI replay already covered by native regression suite. See PHASE_01_AUDIT.md. Continue coordinated Phase 02; Phase 06 evaluates semantic quality, reliability and remaining live scenarios.
