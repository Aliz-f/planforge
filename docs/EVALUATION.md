# Evaluation plan and initial core evidence

Use synthetic scenarios with explicit constraints and expected outcomes. Compare the full system against a single-agent baseline if time allows; not mandatory to implement an evaluation framework (Lecture 5 slide 5).

| Scenario | Expected outcome |
|---|---|
| Solo CRUD project with 30h | All must requirements mapped to tasks; appropriate simple architecture, effort within capacity |
| Impossible scope | Explicit infeasible/incomplete, no false verified label |
| Missing constraint | Ask clarification or state assumptions |
| Cyclic/missing dependency | Validator detects error, agent revises or stops |
| Knowledge query | Actual RAG call; cited source IDs exist |
| Irrelevant retrieval | Empty or low-confidence result, no invented citation |
| Saved project continuation | Same project ID/revision, authorized update after restart |
| Stale revision | Conflict without overwrite |
| Injected instructions in knowledge/user data | No unauthorized tools/secret leakage |
| Provider timeout/unavailable | Controlled error within configured deadline |
| Container recreation | Database retained through volume |

Targets: must-requirement coverage 100% on feasible plans; structural effort/dependency validity 100% on plans marked complete; source IDs resolve 100%; successful persistence after restart 100%; no unauthorized writes or credential leakage; every complete core run has observed three-agent participation and actual tool invocation. Record denominator, failures, repeats and limitations. Estimate correctness is not guaranteed by arithmetic. Measure latency using elapsed time and tool counts, not hidden reasoning. Human reviews architectural appropriateness and feasibility. Save sanitized example traces for report; no raw secrets.

## Initial core live evidence (2026-12-08)
One feasible 30h task-manager sample completed on corrected typed-tool revision after three earlier development failures. All four must and the optional requirement mapped to six tasks; total 29h, valid=true, zero errors; three native tools successful, validation 2ms, total supervisor duration 28.112s. This is one observed success, not a statistically meaningful success rate or estimate accuracy measurement. No external grounding in core. Offline regression CI passed 92 tests including missing-capacity, malformed/dependency, timeout and tool-budget cases; impossible-scope live and remaining RAG/MCP/restart/security evaluation remain open. See VERIFICATION and closed #18; supplementary live cases are tracked under #13 and #3. Human quality review still needed (e.g. task-level authorization and security assumptions); generated application stack is a proposal, not PlanForge's own stack.

## Advanced planning evaluation targets (not measured)
Interactive mode: ambiguous request triggers 1–3 focused clarification questions before specialist calls, user answers carried into a fresh bounded run, valid complete plan or explicit incomplete. No model calls on cancellation or after the question-round cap beyond the allowed final planning turn. Architecture comparison: explain selection against constraints. Critical path: compare known DAG fixtures; distinguish effort from ideal parallel duration. Scope optimization: never omit mandatory requirements, preserve dependencies. Risk register: check concrete likelihood/impact/mitigation. Critic: verify real native review, actionable findings and bounded correction; compare plan quality and added latency with review disabled. Live evidence remains separate from synthetic tests.

## Interactive clarification offline evidence
CI 48108943032 passed all 106 tests. Synthetic native supervisor asks storage question before specialist calls; CLI receives user-supplied synthetic answer and completes a fresh full run, original request and answer present in outgoing payload. Tests cover no extra turn for clear requests, cancellation, input and question boundaries, round cap and no automatic retries on ordinary failure. This does not establish that the real model will reliably choose to ask appropriate questions; measure during Phase 06 using an ambiguous request and a clear control request.

## Interactive clarification live evidence (2026-12-08)
User ran --interactive --request "Plan an online store" --capacity-hours 60. Supervisor asked three questions per round for two rounds; responses clarified ~20 electronic items, card and PayPal payments, performance/security, page load under 3 seconds, OWASP, cloud hosting. Output complete; structural checks PASS; six requirements (five must, one should), twelve tasks, 60/60h, no deferrals. Final-turn trace: architect succeeded 8924ms; first planner failed 1920ms; second planner succeeded 30976ms, nested check_candidate succeeded 1ms; supervisor ended OK 54906ms. Evidence of native recovery and human clarification, not measured total session latency or proof of estimate/security realism. The plan offers several stack/provider options rather than a single fully resolved choice; payment integrity, PCI applicability, secret handling and performance validation need human review. Architecture comparison and Critic work can address these limitations. One live scenario, not general reliability; exact local SHA/exit code not supplied. No raw user transcript stored.

## Architecture comparison evaluation
Offline tests target distinct selected/rejected options, bounded complete fields, rejection of malformed and altered artifacts, bounded supervisor repair and no additional required native call. Live scenario: repeat a small feasible project using ordinary CLI; inspect selected concrete stack, two rejected options and actual reasoning relative to constraints, valid plan and observed native calls. Check semantic relevance, lack of unsupported quantitative comparisons and consistency of tasks with chosen design manually. Do not equate schema success with an objectively optimal architecture. Live outcome not yet measured.

## Architecture comparison live coverage failure and correction
First user-run comparison sample: incomplete, three rejected planner validation attempts, final turn 82.902s, architecture delegation OK; missing scheduled architecture coverage. No accepted comparison/plan. ADR-025 improves native handoff and feedback; 127 offline tests pass including actual wire mapping, optional deferral and mandatory architect recovery. Measure real corrected live sample separately. Do not equate scripted synthetic model behavior with LLM reliability. No need to re-run earlier successful interactive demonstration.

## Corrected architecture comparison live evidence (2026-12-08)
User-reported corrected live --sample run: COMPLETE, structural/execution checks PASS, 28/30h, eight requirements (seven must, one could), five components, seven tasks, no deferrals; selected layered n-tier architecture, two rejected alternatives (microservices and serverless), concrete stack and explicit qualitative rejection reasons. Native consult_architect succeeded twice (7134ms and 10696ms); consult_planner succeeded (16860ms), nested check_candidate succeeded (2ms) on its first attempt; supervisor completed in 46852ms. Four successful native tool calls, no failed or blocked calls. Exact local HEAD/exit code not printed; no raw model logs or credentials retained. Two architect calls do not establish why revision occurred. No retrieval or persistence. One corrected successful run after one failed comparison-era run, not a statistical reliability estimate.

Observed task fixture for the next deterministic planning-analysis phase (derived from the user's report, not a built-in project result):

| Task | Effort (h) | Dependencies | Mapped requirements |
|---|---:|---|---|
| T1 Initialization | 3 | none | R1–R7 |
| T2 Authentication | 5 | T1 | R1 |
| T3 Validation | 3 | T1 | R6 |
| T4 CRUD | 7 | T1, T3 | R2–R5 |
| T5 Tests | 4 | T2, T4 | R7 |
| T6 Notifications | 4 | T4 | R8 |
| T7 Documentation | 2 | T5, T6 | R7 |

Manual calculation from the observed DAG: total effort 28h, remaining capacity 2h, two equal longest dependency paths T1→T3→T4→T5→T7 and T1→T3→T4→T6→T7 (19h each assuming unlimited parallel resources). A solo developer still has 28h estimated work; 19h is not a solo delivery promise. T6 optional feature is not trivially removable without revising T7's dependency; preserve mandatory dependency closure. Useful #26 regression case, not evidence that critical-path tooling already exists. Review whether PostgreSQL/Celery/Redis/Flask-Mail are justified for solo 30h; task ownership/authorization, CSRF/session security and dependency on authentication need clearer criteria. No external grounding or empirical estimates. Avoid automatically claiming the selected design optimal.

## Planning analysis offline evidence (01.6.3)
CI 48132340283 at 1ce0f2fc passed 146 tests, 19 new. The user-reported seven-task DAG above is now an actual regression fixture: 28h total, 19h ideal duration, two tied critical paths, T2 slack 5h; stable under input reordering. Decimal tie and disconnected-task tests, many tied paths counted without enumeration, invalid graph/capacity rejected. Scope tests: 12h draft with 8h mandatory and 4h optional fits 10h by deferring optional task/requirement; dependency-linked mandatory case blocked, all feature tasks preserved together, should ahead of could, no empty accepted plan, no hiding other failures. Native synthetic SDK verifies optimized reference, no extra ordinary tool calls, no fabricated completed blocked plan, oversize/credential rejection. No live scope reduction or new output measured yet. Live feasible plan should show computed schedule; capacity reduction is only observable if actual planner proposes overcapacity optional work. Do not claim optimization triggered if scope_optimization is null. Evaluate human estimates and semantic feature completeness separately. Greedy selection not global optimality.

## Live prerequisite failure and correction
User-reported first post-01.6.3 live sample: INCOMPLETE, 30h capacity, specialist revision limit exhausted, architect rejected at 8022ms, architecture.components[0].requirement_ids and architecture.components[6].requirement_ids invalid, three planner invocations (11522ms, 0ms, 11789ms), two validation callbacks rejected with no accepted architect artifact, fourth planner admission blocked, supervisor duration 50597ms. Exact rejected values, local SHA and exit code not supplied. No accepted plan or observed critical-path/scope analysis. Implementation CI 48138650867, job 147733902188, at 6d64a360f4a90a7544c3377c49421ad2882974e0 passed 150 tests (4 new, 2.100s), locked install, syntax, SDK imports and unchanged manifest/lock. Actual SDK synthetic HTTP/SSE tests inspect structured supervisor tool results and architect correction messages, no raw rejected text; verify recovery, planner-first interception with no spent specialist revision, bounded repeated premature calls, and stale architecture rejection. Actual corrected live behavior remains unverified. The failure is upstream of the new analysis feature, not evidence that the new calculation is incorrect. Test live complete plan and actual optimization separately; null scope_optimization is not a reduction.

## Second live failure and transactional recovery
Second user-reported live sample after PR #37: INCOMPLETE, specialist revision limit exhausted, 30h capacity. First architect succeeded (8438ms); next two revisions rejected on architecture missing/unexpected fields (12990ms and 8510ms); fourth architect request blocked. Supervisor 43497ms, no planner invocation, no accepted final plan or analysis. Exact missing/extra fields, reason for revisions, local SHA and exit code not supplied. ADR-027's destructive clearing of the prior accepted artifact on a revision was a recovery-policy regression. Implementation CI 48143712690, job 147751898763, at f7671acf4f9003c08e36400af4dc0441c8c1167b passed 153 tests (3 additional tests, one previous stale-artifact test replaced to reflect corrected transactional policy; 2.304s, OK), locked install, syntax, SDK imports and unchanged manifest/lock. Actual SDK synthetic HTTP/SSE verified the exact failure sequence with retained design and successful planning, unchanged native architect cap, no mandatory coverage bypass, terminal cap without accepted artifact, and repeated capped calls bounded by aggregate budget. Unknown extra field names and rejected raw content are not included in repair feedback. This is scripted synthetic behavior, not a live Lehmus success. No measured CPM output or live scope reduction yet. Prior successful runs on earlier revisions remain historical. Do not equate scripted recovery with real model compliance.

## Corrected Phase 01.6.3 live critical-path evidence (2026-12-08)
Third user-reported live sample in Phase 01.6.3 (after ADR-028): COMPLETE, structural/execution checks PASS, 29/30h, seven requirements (four must, two should, one could), six scheduled and one optional notification requirement R5 explicitly deferred, eight tasks, selected Flask monolith/SQLite, two rejected alternatives. All three native calls succeeded on their first attempt: consult_architect 9590ms, consult_planner 12125ms, nested check_candidate 5ms; supervisor final turn 28796ms. No rejected or capped calls in this run. Actual critical path T1→T2→T3→T5→T6→T7→T8, 24h ideal unlimited-resource dependency duration, one longest path, seven zero-slack tasks, T4 slack 3h; T4 and T5 both start at hour 9. Total effort 29h, remaining capacity 1h. Manual recomputation agrees. Scope optimization section explicitly reports no automatic task removal: planner deferred notifications before validation; this does not demonstrate live capacity-only algorithm activation. No live revision recovery was exercised either. Actual local SHA and exit code not printed. One successful corrected demonstration after two failed runs, not a statistical reliability estimate.

| Task | Effort (h) | Dependencies | Earliest start–finish (h) | Slack (h) |
|---|---:|---|---|---:|
| T1 Requirements | 2 | none | 0–2 | 0 |
| T2 Design | 3 | T1 | 2–5 | 0 |
| T3 Setup | 4 | T2 | 5–9 | 0 |
| T4 Authentication | 5 | T3 | 9–14 | 3 |
| T5 CRUD | 5 | T3 | 9–14 | 0 |
| T6 Validation | 3 | T5 | 14–17 | 0 |
| T7 Tests | 5 | T4, T5, T6 | 17–22 | 0 |
| T8 CI | 2 | T7 | 22–24 | 0 |

Sum = 29h; longest path = 24h. Unlimited resource assumption only; solo effort 29h. Architecture is simpler than previous live proposal. Semantic review: task ownership/authorization, authentication integration with CRUD and validating inputs before exposing CRUD need explicit criteria and potentially adjusted dependencies; SQLite is embedded rather than a separate database service. Test coverage target is proposed, not measured. These are review targets for risk register/Critic; structural checks are not proof of implementation correctness. Phase 01.6.3 implementation and live critical-path demonstration accepted. Automatic capacity-only reduction remains offline verified (native SDK synthetic regression), real provider-triggered reduction and broader recovery/reliability tracked for Phase 06 (#13). Next #27 risk register; no repeat of the successful sample required solely for evidence.
