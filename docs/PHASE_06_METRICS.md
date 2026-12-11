# Phase 06.5 — Metrics, remediation and integration readiness

2026-12-11. Scope: compare actual results to SPECIFICATION.md, #13 and EVALUATION_CASES.md. No new provider execution, raw data access, demo generation, human labels or runtime change. Historical evidence is not current-model evidence. No enterprise SLA.

## Measured metrics and denominators

| Metric | Actual | Scope / evidence |
|---|---|---|
| Python tests | 530/530, 80.511s | Exact 66a12a2 Python CI 48756716455, actual logs read; benchmark candidate f63e0c3 all four CI passed |
| Frontend tests | 67/67 | Historical Phase05 final gate; current exact frontend workflow success, count not re-extracted here |
| Curated corpus | 15 docs / 45 chunks | Owner and independent CI agree, dataset SHA256 a51daa9f34e5023fb6ed07771e6d9c304e4d51024e28718c5c3faba7cb408c1e |
| Curated Hit@3 / Hit@5 | 15/40 = 37.5% each | Fixed original anchor set |
| Curated eligible Hit@3 / Hit@5 | 15/17 = 88.24% each | 17 queries with curated anchor; Q33/Q36 misses, 23 no curated anchor |
| Curated MRR@3 / @5 | .3625 all / .852941 eligible | Same result both k; no change to default k=3 |
| Curated negative probes | 0/4 returned hits | Four fixed negatives, not generalized false-positive rate |
| Historical expanded corpus | 748 docs / 11942 chunks; 36/40 Hit@5 = 90%; MRR .750833 | Prior actual benchmark, not rerun; one chocolate-cake hit, four anchor misses |
| Historical demo batch | 14/16 accepted (87.5%); 1 incomplete, 1 timeout | Selected final-batch cohort, not all runs; historical model/budgets |
| Demo storage | 5 projects, 19 immutable snapshots, 10 additive transitions, 35 journals | Prior verified records, owner GET-only readback, not human semantic coverage |
| Normal smoke | 3 passing replacement IDs / 5 distinct advertised candidates tested | All three native checks on each passing ID; Flash repeated failure retained, old unavailable ID separate |
| Current baseline managed planning | 0/3 accepted | E02 twice + E01 once, 180/45/2, two models |
| Current extended diagnostic | 0/1 accepted | E02 300/90/2, selected model |
| Current all managed attempts | 0/4 accepted, 4 provider_attempt_timeout | Descriptive only; settings/cases differ; no model ranking/reliability estimate |
| Matched Critic study | 0/3 complete pairs; 1/6 attempted, 5/6 not attempted | Stop rule; no paired effect size |
| Human must coverage, weighted quality, Critic finding precision/major-gap recall/false approval | unmeasured | No independent human labels or matched candidate/finding dataset; not 0% |

Actual timing/usage retain per-run measurement boundary: E02 first journal 94.725s, 2/3 responses, three transport attempts, zero retries, one error, all aggregate token fields null; E02 second duration unknown; E02 diagnostic shell wall 123.88s; E01 shell wall 86.30s. Do not average incomparable journal/shell durations or omit unknowns. Historical H-C1 live 43.527s and 50,228 tokens with full coverage belongs to prior model, not replacement evaluation.

## Course and functional requirement disposition

Evidence key: H = prior actual live/owner-recorded functional evidence; O = offline actual test/CI; M = new owner measurement; P = partial/unmeasured semantic or live gate. These are evidence classifications, not grades or a count of requirements met in all possible conditions.

| ID | Evidence disposition | Remaining limitation |
|---|---|---|
| C01–C04 | H/O/M: historical native roles, specialist choice, tool calls; new native smoke | Fresh managed end-to-end replacement-model completion absent |
| C05 | Standalone implementation documented | Authors confirm no assignment reuse; not independently proven by this evaluation |
| C06 | H/O: clean locked CI, CLI, compiled UI, Docker; controlled actual provider failures | Fresh managed planning timeout blocker |
| C07 | Deferred to #14/#15 | Report DOCX, agent PPTX, source/sample release and privacy/licensing |
| C08 | O/M/H/P: measurable plan, retrieval and operational tests, explicit limitations | Independent human/paired semantic study unfinished; course specification says evaluation implementation not required, but #13 has stronger internal criteria |
| C09 | AI_USAGE maintained | Owner writes reflection without AI and reviews declaration |
| FR01 | O/H input/config/capacity | No new accepted live candidate |
| FR02 | O/H extraction and prior clarification | Independent reference completeness unmeasured |
| FR03 | O/H native specialists, M normal smoke | No fresh complete managed run |
| FR04 | O/H architecture mapping and comparison | Human tradeoff suitability unmeasured |
| FR05 | O/H deterministic schema/coverage/dependencies/effort | Task semantic quality, estimate plausibility unmeasured |
| FR06 | O/H/M native source provenance and retrieval benchmarks | Claim entailment and curated coverage limitations |
| FR07 | O/H scoped native MCP/explicit write consent | Local trusted operator; not OS sandbox |
| FR08 | O/H/M truthful status/export; actual error in four runs | No semantic E02 feasibility outcome |
| FR09 | O/H immutable history, restart, additive continuation | Historical fidelity concerns not independently scored |
| FR10 | O/H/M observable journal, first E02 capture complete | Other current journal summaries not supplied; no claim complete capture in all runs |
| FR11 | O/H Markdown/JSON/CSV and recorded UI exports | No fresh live browser repeat necessary |
| FR12 | O/H/M bounded failure, redaction/injection tests, actual provider timeout | Semantic model resistance not proven, no exhaustive pentest |
| FR13 | O/H bounded opt-in clarification | E04 clear control not separately run |
| FR14 | O/H historical alternative comparison | Human semantic rationale unmeasured |
| FR15 | O/H deterministic CPM and offline scope optimization | Actual live automatic capacity-only scope reduction unobserved |
| FR16 | O/H advisory risk register | Human risk relevance not scored |
| FR17 | O/H exact Critic gate and historical revise/re-review | Fresh replacement review, matched effect and independent defect labels unavailable |
| FR18 | O/H/M journal capture, null usage handling | E02 first complete capture only; other current journals unreviewed |
| FR19 | O/H ordered replay, retention, export, no historical save authority | Local storage boundary; no infinite retention claim |
| FR20 | O/H/M bounded retry, timeout, cancellation, queue, restart | Actual post-header timeout no retry; no live intentional fault tests |
| FR21 | O/H all three read-only advisory tools observed historically | No substitute for validation or native approval |
| FR22 | O/H compiled UI, actual Chromium, historical browser/native MCP lifecycle | R2 live pre-save observation explicitly missed; recorded pair verified |

Original acceptance targets: all accepted complete plans structurally valid with native provenance and actual cited-source membership; all feasible reference musts covered; no observed unauthorized writes or configured secret leakage in tested boundaries; correct restart readback. The tested functional evidence supports the bounded controls and historical accepted examples; no independent denominator for reference must coverage, all-run structural success or global zero-leak claims. No numerical target met by changing labels or excluding failures.

## Prioritized remediation register

Priority is project triage, not a vulnerability rating or independently labelled candidate defect severity. Distinguish observed failure from inferred root cause. No new blocking implementation defect was confirmed by this limited source/evidence review.

| ID | Priority / type | Evidence and action | Verification / disposition |
|---|---|---|---|
| R01 | High — live operational blocker | Original model unavailable; replacement smoke passed but four managed attempts timed out, including 90s diagnostic. Provider-attempt classification does not establish upstream cause. Preserve 180/45 defaults, no automatic fallback/replay, no timeout increase. Owner may share sanitized existing journal summaries or raise latency issue with university service; do not make further calls for this evaluation. | #13 live acceptance partial; future explicitly approved controlled run when service condition changes |
| R02 | High — evaluation gap | Matched Critic study and independent human labels missing; no accepted E01/E02 plan. Record all failures and unattempted cases. | Human worksheet; paired comparison remains unavailable; no fabricated scores |
| R03 | Medium — RAG coverage/ranking | 23 queries lack curated anchor, Q33/Q36 missed despite anchor; historical expanded Q06/Q08/Q10/Q34 misses and unrelated negative hit. Keep corpus, labels, top_k, score floor unchanged. | Future content-level review on held-out labels, targeted additions only after licensing and independent judgement; no import/regeneration now |
| R04 | High — generated security plan quality | Historical approval despite missing hashing/ownership/negative tests, another run corrected two such gaps but retained other concerns. Exact current validation is structural, not a semantic oracle. | Independent human review; no blanket hardcoded product-specific requirements or weakening Critic gate |
| R05 | Medium — citation entailment | Historical claims exceeded support of actual retrieved sources. Membership check already protects provenance, not entailment. | Separate human claim/chunk review; avoid inventing citations or asserting prompt correction passed live |
| R06 | Medium — revision quality | Historical Support Desk buffer/estimate/criteria changes; estimate_revision_errors enforces fresh task-specific justification only during Critic-driven revision; not proof of plausible estimates or saved revision semantic fidelity. | Existing test_revision_quality.py verifies actual native rule; preserve history, no rewrite, owner-local comparison needed |
| R07 | Low — diagnostic completeness | Historical rejected review had null tool-end reason_code; separate safe diagnostics captured; no current reproduction supplied. | Keep historical caveat; reproduce on current code before any schema/observability change |
| R08 | Medium — release/privacy | Demo seed local-only, redistribution not approved; course deliverables and reflection outstanding. | #14/#15 review licenses, privacy, clean ZIP and actual student reflection |

Reviewed current provider_transport.py DeadlineStream absolute deadline and no replay after headers; confirmed matching first E02 journal and test_stream_timeout_does_not_retry_after_response_headers. Current revision_quality.py documents limited within-run task estimate justification; exact tests already exist. These checks do not establish comprehensive audit or absence of all defects. Do not alter native orchestration, acceptance, storage or public API based solely on historical semantic concerns. No code change warranted from current evidence. Keep follow-up items explicit.

## 06.6 integration gate

Runtime/benchmark candidate f63e0c3 all four workflows passed; 6d9010e all four passed; 66a12a2 Python logs 530/530, frontend and advisory success, Docker not yet complete when checked. New documentation candidate requires its own exact four CI conclusions. PR #120 remains draft; main unchanged at 0f88915f33fc4beebf31154147ac0f698adaf6e9. #3 normal smoke owner evidence supports closure only after accepted integration; #13 has unresolved live difficult-scope, scope-fit and independent matched human comparison criteria. No silent waiver or claim of full acceptance. Owner must explicitly decide whether to integrate the validated partial evaluation and retain #13 open for follow-up, or wait for remaining evidence; if accepted for partial integration, preserve all blockers in report and Phase07 handoff. No merge or issue closure in 06.5.

For any later standard merge: verify exact candidate CI, branch unchanged, repository merge-only settings and main ancestry; retain branch, verify second parent and tree, exact merged-main CI. Do not treat a documentation commit as verified until its own CI passes. No changes to student-authored reflection.


06.6 follow-up: source review confirms current runtime records invalid_critic_output for rejected reviews; add an explicit assertion to the existing native format-repair fixture. Historical null reason remains true for that earlier record. Two scoped reproducibility/admission corrections and regression tests in the final audit candidate; see PHASE_06_INTEGRATION.md. No claim of live semantic remediation.
