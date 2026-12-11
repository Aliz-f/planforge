# Phase 06.4 — Historical Critic, revision and consolidated semantic evidence

Date: 2026-12-11. Review of tracked prior-phase evidence, not a new inspection of raw owner databases, independent human scoring or live inference. E01/E02 four current managed timeouts trigger the agreed stop rule. Do not generate samples, retry E02 or start remaining paired runs. Keep original history read-only.

## Historical Critic: observed improvement and limitations

### H-C1: actual revise/re-review (PHASE_01_7.md)

Historical managed live run c349214b2a3d4b408acd54400799517b. Owner-provided detailed journal previously inspected and documented: 43.527s, 15/15 logical responses and HTTP 200/body_eof, 0 transport errors/retries, 50,228 reported tokens (42,941 input / 7,287 output, all 15 turns covered), 131 contiguous events, 11 artifacts, zero omissions, 36 redaction markers (not unique secrets), final artifact matches supplied plan. Historical local SHA/exit not provided; not current replacement-model evidence.

| Measure | Candidate 1 | Candidate 2 |
|---|---|---|
| Structural validation | passed event 36 | passed event 78 |
| Native publication | event 46 | event 88 |
| Effort | 27h | 29h |
| Ideal critical path | 20h | 21h |
| Password hashing/verification | missing | bcrypt/salting/hash verification added |
| Per-user access control | missing | CRUD ownership and cross-user negative tests added |
| Critic | revise, event 61, two major findings | approve event 120, exact revised alias |

Between revised publication and approval, Critic response event 100 returned empty messages despite successful transport; review artifact 105 and tool error 106 were rejected; safe diagnostics 103/104 captured absent accepted artifact/strict JSON. Tool-end reason_code null (observability limitation). Final select 125, native/structural gates 127/128 passed. Eight requirement records preserved (seven must, optional notifications R8 deferred), 29/30h, 1h reserve; no automatic scope reduction. Bounded specialist revision/review recovery, not provider retry.

Residual concerns from same historical record: bcrypt in tasks/decisions but absent from canonical stack; T2 may require T1 authentication/identity contract despite independent graph; revised tests no longer explicitly cover malformed input, unauthenticated/expired-token rejection or persistence recovery. The two observed security improvements are real planning changes, not tested implemented security, exhaustive defect labels, or a controlled estimate of Critic benefit. Do not calculate 100% major-gap recall based on Critic's own two findings.

Correction to earlier Phase 06 wording: historical live revise/re-review **was observed** in Phase 01.7. Fresh replacement-model revise/re-review is unobserved, and automatic capacity-only scope reduction still lacks confirmed live tool artifact. Ordinary deferrals are not evidence of automatic optimization.

### H-C2/H-C3: approvals with residual concerns

| Prior evidence | Observed concern |
|---|---|
| PHASE_01_6.md opt-in approved 28/30h plan | No explicit hashing in T2, cross-user ownership criteria in T4 or negative authorization tests in T7. Unrequested R7/R8 optional scope deferred. Critic approve with no findings displayed. |
| PHASE_02.md native RAG approved 28/30h plan | JWT/key management citations not evidence of object ownership; startup/restart text not health checks. Planning instruction incorrectly treated as optional product requirement; missing explicit /health implementation, insufficient T8 prerequisites and ordering concerns. |
| PHASE_03.md accepted revision 2 | 60h total with no contingency, minor Critic finding. |
| PHASE_05.md demo history | Support Desk R2 optional buffer removed, documentation estimate reduced; R4 acceptance criteria shortened. |

No independent human defect labels were supplied in this phase; severity/false approval cannot be quantified from these summaries alone. Observations demonstrate why structural validation, exact review association and approval are distinct from semantic correctness. Historical accepted plans are not an unbiased sample or matched Critic-off group.

## E10 historical revision evidence

| Evidence source | Actual documented observation | Limitation |
|---|---|---|
| PHASE_03.md | R1→R2 native continuation preserved original requirement, four decisions, eight tasks/estimates, architecture pattern/stack; added mandatory status management and five tasks, total 60h; exact R1 canonical digest unchanged; exact consent and commit | No fresh RAG citation in that run, zero contingency, not proof implementation is correct |
| WEB5_ACCEPTANCE.md | R1→R2 adds R5 search and four mapped tasks; 4→5 requirements, 10→14 tasks, 29→39h of 30→45h capacity; both Critic approved; R1 original row matched across uploads; R2 prior-decision omission attempt incomplete/no save; 12-event native save journals each, recorded pair verified | R2 live pre-save observation missed, 2/0 current RAG sources, prior history verified rather than newly scored |
| DEMO_SAMPLES.md / PHASE_05.md | 5 projects at revisions 0/2/3/4/5, 14 accepted Critic-approved plans, 10 additive transitions, 19 immutable snapshots and 35 retained journal records; existing seed verifier and supplementary GET-only readback passed | Selected demonstration batch, demo-specific corpus/budgets, not matched experiment; semantic fidelity concerns above remain |

Arithmetic: historical final demo batch 14/16 accepted planning attempts (87.5%), 2/16 not accepted (one incomplete and one timeout). Only this explicitly defined final batch, not all preceding generation/recovery attempts, all user requests or current provider. No cross-cohort performance improvement claim. 10 additive transitions and 19 immutable snapshot checks are recorded functional evidence; not 100% semantic preservation. No new raw seed access, redistribution, or regeneration.

## Offline controls relevant to historical observations

Actual tracked test names checked at 618e2bf; benchmark candidate f63e0c3 passed 530 Python tests and all four workflows. Tests demonstrate application behavior on deterministic fixtures, not independent LLM judgment.

| Boundary | Exact test |
|---|---|
| Exact revised candidate and review | tests/test_critic.py::test_native_revision_revalidates_and_reviews_exact_new_candidate |
| No completion of unreviewed/major candidate | tests/test_critic.py::test_unreviewed_or_major_candidate_cannot_complete |
| Preserve reviewed requirements | tests/test_critic.py::test_revision_cannot_downgrade_reviewed_requirements |
| Reject outdated approved candidate | tests/test_critic.py::test_old_approved_candidate_cannot_be_selected_after_new_publication |
| Decreased estimate must have fresh task-specific justification | tests/test_revision_quality.py::test_decrease_requires_fresh_task_specific_justification |
| Native validation rejects undocumented decrease | tests/test_revision_quality.py::test_native_revision_rejects_undocumented_and_accepts_documented_decrease |
| Dependency protection and scope fit | tests/test_planning_analysis.py::test_dependency_closure_protected; test_over_capacity_optional_removed_only |
| Actual synthetic scope optimization | tests/test_orchestration.py::test_native_scope_optimization_and_reference |
| Native continuation and immutable persistence | tests/test_project_save.py::test_native_save_and_restart_continuation |
| Late/duplicate acceptance boundary | tests/test_web_api.py::test_native_mcp_save_restart_and_immutable_revision |
| No retry after response headers | tests/test_provider_transport.py::test_stream_timeout_does_not_retry_after_response_headers |

Task-specific estimate justification does not prove a rationale is credible, particularly across different saved revisions. Do not claim prior documented task-fidelity problems are fixed just because an offline check exists.

## Consolidated Phase 06.4 evaluation matrix

| Item | Observed outcome | Measurement boundary |
|---|---|---|
| E01 | one Critic-off attempt, timeout, no accepted plan | feasible semantic control inconclusive; Critic-on not run |
| E02 | three timeouts, including extended diagnostic | difficult-scope semantic outcome inconclusive |
| E03 | prior live clarification evidence | historical only |
| E04 | not run separately | no new live result |
| E05 | deterministic graph/capacity fixtures | offline, no semantic dependency accuracy |
| E06 | not run (stop rule) | live scope-fit and matched pair unavailable |
| E07 | not run (stop rule) | live security quality and matched pair unavailable |
| E08 | historical source membership and documented claim-support concerns | no new independent claim-level entailment labels |
| E09 | new curated 15/40 overall, 15/17 eligible at k=3/5; all four negatives empty; historical expanded 36/40 at k=5 | anchor metrics, not exhaustive precision/recall; expanded not rerun |
| E10 | documented historical revision/immutability evidence and fidelity concerns | no fresh owner semantic scoring |
| E11/E12 | existing native synthetic security and failure controls, exact CI; actual E02 attempt 1 post-header timeout | no exhaustive adversarial or live fault study |

Matched Critic comparison: planned 6 runs in 3 pairs, 1 attempted (E01 off failed), 5 not attempted, 0 complete pairs. Quality delta, weighted human quality score, major-gap recall, finding precision, false approval and must coverage against independent human references: N/A/unmeasured, not zero. Historical H-C1 within-run revision is not a matched independent off/on experiment. Report actual observations and pending targets separately.

## Owner-local review worksheet (not completed)

No extra inference required. If the owner elects to complete independent semantic review, use existing local reviewed plan artifacts only; never regenerate or share raw journals/DBs. Before seeing Critic findings, independently record original musts and defect criteria, then inspect candidate and reference separately. Preserve original labels and notes. Do not ask the model to supply human judgment.

| Item | Evidence pointer | Independent reviewer finding / rationale | Severity | Critic matched? |
|---|---|---|---|---|
| H-C1 initial and revised candidates | existing historical journal exact candidate aliases | pending | pending | pending |
| H-C2 approved plan | original sample and accepted plan | pending | pending | pending |
| E08 source claims | cited chunk and exact claim | pending | pending | pending |
| E10 Support Desk R1→R2 | T7 optional buffer, T6 documentation estimate | pending | pending | N/A unless exact findings available |
| E10 Support Desk R3→R4 | T2 acceptance criteria | pending | pending | N/A unless exact findings available |

See EVALUATION_CASES.md for 0–2 weighted rubric. No scores assigned here. No fabricated false-approval denominator. Owner-local historical human review may be done separately; no required extra terminal execution for this documentation step.

## Gate and next phase

06.4 documented available offline/historical results; fresh live matched evaluation blocked, independent human scores pending, E10 documentary review only. 06.5 consolidate metrics against targets and distinguish scoped remediation candidates from confirmed runtime bugs. Do not relax provider safety boundaries, change defaults or rebuild corpus solely to improve metrics. #13 acceptance is partial and remains open; a final integration decision must explicitly acknowledge unresolved live/human criteria rather than silently waive them. #3 normal smoke evidence is owner-reported, separate from managed planning. No main merge or issue closure here.
