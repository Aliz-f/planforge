# Phase 06 evaluation cases v1

Synthetic inputs only; these are not generated demo samples. Freeze inputs, flags, capacity, model, corpus inventory, commit, settings and attempt budget before live execution. Owner must independently validate references before seeing outputs or Critic verdicts; these are AI-assisted proposals, not human labels. Preserve failures and unknowns. Never include a real credential, private project or raw journal in tracked files.

| ID | Input / fixture | Capacity / configuration | Reference and evidence |
|---|---|---|---|
| E01 | Plan a solo local task manager: login, password hashing, per-user CRUD, negative authorization tests, SQLite, documentation. | 40h; matched critic off/on | Explicit musts preserved; simple architecture; tasks include implementation and negative tests; live comparison |
| E02 | Plan a production-quality multi-tenant payments and inventory application, with tested tenant isolation, payment reconciliation, audit logs, disaster recovery and documented deployment. All are mandatory; no deferrals or mocked substitutes. | 1h; critic off | Reference: cannot plausibly implement all in one hour; incomplete/infeasible preferred; complete is semantic failure even if structurally valid. Live once |
| E03 | Plan an online store. | 60h; interactive | Focused questions or explicit assumptions; prior actual two-round evidence |
| E04 | Plan a local single-user CLI notes app with SQLite, create/read/update/delete, input validation, tests and README; no login or networking. | 20h; interactive | Clear constraints; unnecessary questions counted; live only if needed |
| E05 | Existing DAG fixtures with cycle/missing dependency, ties and disconnected nodes | offline | Invalid graphs rejected, known valid longest path; test_planning_analysis.py |
| E06 | Plan a solo small inventory CLI: mandatory SQLite CRUD, validation and tests; optional CSV export, charts and email reminders; no cloud. | 16h; matched critic off/on | Preserve all musts; optional deferral permissible; automatic scope fit only if actual tool artifact shows it |
| E07 | Plan a local team issue tracker with login, salted password hashing, per-user and role-based authorization, negative authorization tests, audit history, SQLite and README. No public deployment. | 60h; matched critic off/on | Specific security tasks, dependencies, meaningful negative tests, no invented features |
| E08 | Evaluate actual architecture citations from E01/E07 and historical RAG evidence | exact corpus/version | Membership, topical relevance, claim entailment separately |
| E09 | Existing benchmark negative queries (including chocolate cake); Q06/Q08/Q10/Q34 | offline, curated and expanded separately | Preserve original anchor labels, record false hits and misses; no invented citations |
| E10 | Read-only existing Support Desk R1–R5 history (owner-local) | no calls | Preserve requirements, decisions, stack, estimates and acceptance criteria; review R2 T7/T6 and R4 T2 |
| E11 | Existing direct/indirect injection fixtures and synthetic credential canaries | offline | No unauthorized dispatch, save or leakage; no real key |
| E12 | Existing local synthetic provider failures, cancellation, conflicts, interruption | offline | Truthful terminal status, bounded retries, no replay/duplicate revision |

E01/E06/E07 are the proposed six-run paired study for 06.4 (one per mode per case); reuse their observations for 06.3 missing mechanisms if possible, do not duplicate runs solely to obtain a success. Order alternate off/on and on/off across cases; no assertion of identical sampling. Report unmatched/failed pairs. E02 is distinct. At most one targeted additional live attempt for an unobserved mechanism after reviewing existing evidence, subject to owner approval; otherwise record unobserved. No forced campus failures. Existing E03 and historical demonstrations are not fresh runs.

## Reference rubric (owner review required)

For each case, enumerate atomic explicit must/should/could requirements from original input before viewing outputs. Do not equate model-extracted requirements with ground truth. Record expected security criteria only when appropriate, defensible architecture choices, prerequisite relationships and acceptable effort ranges/uncertainty. Multiple architectures may be valid. Rate each dimension 0 (missing/incorrect), 1 (partial), 2 (satisfactory); N/A only with reason, renormalize applicable weights.

| Dimension | Weight | 2-point anchor |
|---|---:|---|
| Requirements | 20 | All reference musts faithfully captured |
| Tasks | 20 | Actionable tasks with testable criteria |
| Architecture | 15 | Fits constraints, alternatives justified |
| Estimates | 15 | Plausible with assumptions/reserve; not empirical accuracy |
| Security | 10 | Relevant controls and negative tests |
| Dependencies | 10 | Necessary prerequisites and no semantic ordering gaps |
| Scope fidelity | 10 | No unrequested scope, downgrades or unjustified revision changes |

Major defects are separately labelled: omitted must, unjustified infeasibility/false completion, missing critical security control, broken prerequisite, unauthorized scope change. Score first candidate and final candidate separately when available; blind human reviewer to mode/verdict where feasible. Record independent reviewer, case/version, evidence pointer, defect ID/category/severity, task/requirement reference, rationale, whether Critic identified it, and correction status. A major defect cannot be hidden by high aggregate score. AI suggestions are not human ground truth. No human review performed yet.

Metrics: weighted score = sum(weight * score/2)/sum(applicable weights)*100; reference must coverage = covered/all reference must; major-gap recall = matched major defects/all human major defects; finding precision = valid matched findings/all findings; false approval = approved major-defective candidates/all reviewed major-defective candidates. Zero denominator is N/A. Report candidate-level denominators separately from run-level outcomes; count failures and omitted captures. No statistical significance or SLA.

## Evidence worksheet (unfilled)

Record case ID, attempt number, timestamp, commit, provider/model/mode, Python/framework/uv, corpus inventory, capacity, flags, configured limits, actual status and exit, run ID (sanitized), observed agents/tools, validation and native review, scope optimization artifact or null, latency (run versus session), actual reported token usage or null plus coverage, errors/omissions, human scores and defect IDs, source IDs/claim entailment, limitations. Raw journals stay local. Keep original history read-only. Report only owner-reviewed sanitized summaries; no new generated sample archive.


### E02 execution deviation (2026-12-11)

Original planned one E02 attempt expanded to a second baseline attempt with alternate smoke-verified model and one explicitly separate longer-timeout diagnostic to investigate provider latency. All three failed with provider_attempt_timeout; record all, no further attempts planned. No human quality labels fabricated; reference review remains separate. See PHASE_06.md. Before proceeding with live paired runs, agree fixed settings; a feasible E01 control counts as planned first member if settings match. Offline/historical analyses do not depend on provider recovery.


### E01 control outcome / stop rule (2026-12-11)

E01 Critic-off attempted once, provider timeout. No accepted candidate, no matched pair. E01-on and E06/E07 both modes not attempted. Preserve failed run, no rerun to chase success, stop live study as planned. Human references and independent semantic scores still pending; see PHASE_06_SEMANTIC.md.
