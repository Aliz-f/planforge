# Phase 01 live audit and corrective handover — 2026-12-09

Scope: user requested a review of both post-#74 live execution journals, the generated plan, Phase 01 core/advanced/operational contracts, implementation, current documentation, and regression tests. This is a focused integration/consistency audit, not a complete security audit or statistical evaluation. Source journals were inspected locally in the conversation runtime; raw files, provider credentials and private model content were not committed. Exact local checkout SHA, CLI exit codes and direct evidence that the offline export command had no provider access were not supplied.

## Actual live evidence

| Metric | Standard sample | Targeted sample |
|---|---:|---:|
| Run | 795134667f2549b383e726cf71fc0abf | 3a9a6a22c303459fbec2673606fa7084 |
| Session | 9b41a3cd70b041ffb1871db5b441898c | c3440bb3dddd46ddaefb43657f55160b |
| State | incomplete | completed |
| Wall duration (s) | 79.880 | 34.414 |
| Model responses / transport attempts | 18 / 18 | 8 / 8 |
| Input / output / total tokens | 64031 / 13691 / 77722 | 24054 / 5898 / 29952 |
| Admitted / accepted native tool calls | 10 / 7 | 4 / 4 |
| Failed native tool artifacts | 3 | 0 |
| Planner validation attempts / success | 3 / 2 | 1 / 1 |
| Native Critic attempts / accepted review objects | 3 / 1 (revise) | 1 / 1 (approve) |
| Events / artifacts | 156 / 14 | 72 / 6 |
| Event / artifact redaction markers | 28 / 5 | 12 / 2 |
| Omission markers | 0 | 0 |
| New advisory tool attempts | 0 | 0 |
| Provider errors / retries / automatic recovery | 0 / 0 / 0 | 0 / 0 / 0 |

Both exports have continuous event sequence, nondecreasing elapsed timestamps and terminal run_end; actual response usage sums agree with summary. Second pasted Markdown matches the final result plan, except it omits the last explanatory sentence about nested overlapping durations. Both sessions are independent attempt-1 runs, not an automatic recovery chain. Both enabled recovery but neither used it. No actual optional advisory tool use or live retry demonstration can be claimed.

### Standard sample failure

Original request explicitly requires a small Python web task manager; supervisor's first delegation omitted language, architect selected Node.js/Express/PostgreSQL/Jest (event 16/20), and planner published a structurally valid 29h draft (validation 36, publication 47). First Critic model response at event 58 has stop, usage and no visible messages; rejected review artifact 63, tool error 64. No evidence of transport failure; cause of missing visible content is unknown. Second response 75/accepted review 78–79 has a revise verdict for mandatory Python mismatch. Second architecture accepted 94 (Flask/Python), requirement R6 explicitly added. Validation 110 rejected because T4 ID was reassigned from 5h CRUD to 2h validation without estimate-revision decision. At 122 the same work IDs were restored (CRUD T4 5h, validation T5 2h), 29h valid, published 133. Third response 144 has stop, usage and no visible messages; review rejected 147/148. All three Critic attempts used, 6 aggregate tool slots remained, supervisor correctly reported incomplete, final result contains no accepted roadmap. The stale last_validation_errors field still held the earlier failed check, suppressing automatic recovery classification despite the corrected native validation. Native agent_errors=0 reflects SDK execution, not accepted artifacts.

### Targeted sample

One native architecture, planner, validation and approving Critic succeeded; exact candidate review alias matches final selected candidate. Six tasks, seven requirements, optional R5 deferred; 29/30h; ideal unlimited-resource dependency duration 24h, path T1 -> T2 -> T4 -> T5 (2+8+8+6), 1h unallocated reserve = 3.33%. No automatic scope reduction. FastAPI stack satisfies Python in actual selected design, but requirement R7 labels Python should and invents framework/ORM preference, R6 introduces planning docs as a product task, T6 criteria claim 10% reserve, T5 tests logout without corresponding explicit implementation, rationale overstates framework-provided features. These are semantic issues despite valid structure and approving native review. No proof of security, measured estimates, or general reliability.

## Reviewed Phase 01 boundaries and corrections

| Area | Inspected implementation/contract | Result |
|---|---|---|
| 01.1–5 core | config/provider, schemas, validation, agents/prompts, runtime/orchestration, CLI/rendering; native evidence and locked tests | Original request/history now reaches both specialists; explicit language constraints retained in prompts; no domain-specific hard-coded validator. Closed check_candidate boundary and latest candidate evidence corrected; unknown-source/unsafe architecture rejected. |
| 01.6.1 clarification | clarification/history validation, run manager, existing live evidence | Two answered rounds unchanged; no user clarification required solely to repair internal output. |
| 01.6.2 architecture | exact selected design, alternatives, requirement mapping, transactional accepted artifact | Original request comparison now available in architect; structural coverage remains draft-relative. |
| 01.6.3 scheduling/scope | planning_analysis, fit_scope, validation, rendering | Existing CPM and protected closure unchanged; display actual numeric reserve. No live capacity reduction in supplied runs. |
| 01.6.4 risk | risks, capacity and dependency heuristics, rendered mitigation | Advisory only, no implementation/security claim. |
| 01.6.5 Critic | critic schema, native exact review, prior requirement preservation, bounded revision | Empty output diagnosed explicitly; known current revise verdict not format-retry eligible. Latest artifact mandatory. Prompt addresses constraint/contingency/test gaps. |
| 01.7.1–2 journal | journal/store/capture, spans, usage, export | Distinguish SDK agent errors, application tool error, raw specialist artifact rejection; history remains immutable; omission/redaction markers retained. |
| 01.7.3A–F controls | RunState, provider policy, observed runner, RunManager, fixed limits | Actual successful native validation return supersedes earlier rejection state; malformed current Critic output may qualify for one bounded linked recovery. No semantic-only, unsafe, deadline or ambiguous retry; existing session reservations unchanged. |
| 01.7.4 tools | planning_tools, native schemas, per-role admission, runtime counters | Six default/seven Critic tools registered, all three new tools verified through native synthetic SDK in #74. Neither live sample invoked new tools; do not claim live optional use. |

ADR-045 corrections in PR #75. New regression coverage includes real SDK loopback sequence: first native execution follows empty/valid revise/empty review, rejected then repaired native validation and changed architecture, second linked execution succeeds; no model/transport/tool limit increase. Known current revise + empty response does not trigger retry. Strict check_candidate extra fields rejected and cannot reuse stale receipt. Old approved candidate selection after newer publication rejected; unknown source and configured credential architecture rejected before handoff; unsafe delegation refused; original context observed on wire; additive specialist rejection counter and actual reserve rendering.

## Test evidence and handover

Baseline #74 merged at 9f727a4cdfb13beaf8057509c397f65a0bd0d62d, final CI 48313321783 and main CI 48313579879 succeeded. PR #75 initial 48316561579/job 148347433616 passed 295 tests (25.873s), expanded code CI 48317433567/job 148350505769 passed 298 tests (26.446s), locked offline suite, compilation, SDK imports and unchanged manifest/lock. Exact final PR and merge CI documented on PR. No new dependency/settings/PlanResult shape, no increase of limits, no automatic approval, no mandatory extra calls. All verification is actual GitHub Actions/controlled native SDK loopback; assistant did not access the campus provider. 

Remaining: use merged main and instructions in LOCAL_VALIDATION.md to verify corrected standard and targeted live requests, actual optional tool selection and replay/export. No promise of deterministic semantic completeness from arbitrary natural language; default mode still lacks independent review, Critic can be wrong, estimate truth and replaced task semantics remain advisory. No exhaustive security audit, no forced live fault. #54 stays open, Phase 02 integrated RAG blocked until corrected gate; Phase 06 retains broader evaluation and unreported live cases.

## Post-#75 live acceptance follow-up (ADR-046)
User supplied two complete detailed journals and standard Markdown, inspected locally. Standard 87836a0a48e2488490e911d3ad8af295 completed, 58.871s, 8 model/transport attempts, 29,244 tokens, 4 accepted tools, 72 events/6 artifacts, no omissions, Markdown exactly matches final artifact. 29/30h, computed reserve 3.33%, Python/Flask chosen, nine tasks, five requirements, actual approving review; no advisory calls or recovery. Python retained in stack and hard delegation constraint, not separately recorded as must requirement; ownership criteria in tests but not explicit all-route implementation, optional notification test maps mandatory testing requirement (may protect optional work in scope reduction), CRUD dependency on auth and validation-test order need semantic review. These are quality limitations, not deterministic proof of implementation correctness.
Targeted 8109f1d3407c466a89146c977ecff78f incomplete, 53.840s, 6 model/transport attempts, 20,638 tokens, 6 charged tool requests, 2 admitted/1 accepted, 4 blocked, 51 events/1 unvalidated result, no omissions. get_run_status accepted (event 13); architect coverage requested with id/type rather than id/description/priority (25–26), then bare IDs (31–32); both pre-dispatch rejected, errors empty. Further two calls refused at existing two-attempt cap (37–38,43–45); repeated rejection guard stopped execution (44). Nested SDK sanitized AttributeError follows termination, exact exception origin not in journal. No planner/validation/Critic, transport failures or automatic recovery. Recovery is deliberately not triggered for a no-progress stop. Both logs contiguous, no automatic recovery or provider errors. ADR-046 fixes missing actionable feedback, adds exact prompt examples and explicit skip at cap, preserves guard and acceptance. Targeted live gate remains open until actual successful optional calls; no live call by assistant.
