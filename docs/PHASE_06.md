# Phase 06 — Integration, security and evaluation (#13, #3)

Owner Aliz-f; approved scope 06.0–06.3, 2026-12-11. Branch `feat/p06-evaluation` from exact Phase 05 main `0f88915f33fc4beebf31154147ac0f698adaf6e9`. No direct main push; standard merge only, retain source, verify ancestry and exact PR/main CI. No demo generation, original DB access, private exports, dependency upgrades, runtime redesign or invented evidence.

## 06.0 baseline

Phase 05 is complete: PR #119 merged at `0f88915f33fc4beebf31154147ac0f698adaf6e9`, source `5b3ca9f438b747643faf015750299d0695f055c0` retained, identical tree, exact PR and main CI passed, #12 closed completed. On 2026-12-11 the owner reported successful supplementary GET-only readback: 5 projects, 19 immutable snapshots, 35 journals, no historical save authority, zero provider calls, source unchanged, matching manifest pin. [PR evidence](https://github.com/Aliz-f/planforge/pull/119#issuecomment-7614220578), [issue evidence](https://github.com/Aliz-f/planforge/issues/12#issuecomment-7614221483). Earlier deferred statements are historical. No redistribution clearance.

Exact PR workflows: Python 48690836260, frontend 48690836194, Docker 48690836206, advisories 48690836307. Exact main: 48691427267, 48691427467, 48691427341, 48691427334 respectively; all success verified through GitHub. Historical 523 Python and 67 frontend tests; actual Chromium and Docker lifecycle, including commit-before-SIGKILL recovery, passed. Synthetic loopback exercises native SDK but not model quality. No open PRs at baseline; #13 now assigned Aliz-f; #3 remains open, #14/#15 depend on completion. Merge settings verified (merge only, automatic deletion off). Local checkout not available; no new tests run at baseline.

## Scope and gates

| Slice | Dependency | Deliverable / gate |
|---|---|---|
| 06.0 | Phase 05 | Baseline, requirements matrix, reconcile status |
| 06.1 | 06.0 | Frozen synthetic cases and independent human rubric; owner validates references before scoring |
| 06.2 | 06.1 | Integration/security coverage mapping and focused regressions; exact CI, no unresolved blocking failure |
| 06.3 | 06.2 | Owner campus smoke and difficult-scope scenario; safe evidence, bounded live cases; do not mark unobserved mechanisms passed |
| 06.4 | 06.1–3 | Matched Critic comparison, RAG entailment and historical revision fidelity |
| 06.5 | 06.2–4 | Metrics, actual denominators, remediation and limitations |
| 06.6 | 06.5 | Exact PR/main CI, standard merge, retained branch, issue closure and Phase 07 handoff |

## Requirement evidence matrix

Historical functional evidence is accepted, not a new test result. See VERIFICATION.md, PHASE_01_6.md, PHASE_01_7.md, PHASE_02.md, PHASE_03.md, WEB5_ACCEPTANCE.md, PHASE_05.md. Test file names refer to tests/ unless otherwise noted.

| ID | Baseline evidence | Remaining gate |
|---|---|---|
| C01 | Native three agents; core PR #23 | Observed participation, 06.3 |
| C02 | Supervisor native agent-as-tool; test_orchestration.py | Preserve orchestration |
| C03 | Native tool choice, bounded revisions; test_agents.py | No scripted replacement |
| C04 | Actual check_candidate; #23, #83 | Separate #3 normal smoke |
| C05 | Standalone implementation | Author confirms no assignment reuse |
| C06 | Locked CI, CLI, Docker #119 | Exact candidate regression |
| C07 | Deliverables not assembled | Phase 07 #14/#15 |
| C08 | Existing evaluation plan and functional evidence | 06.1–5 semantic/security evaluation |
| C09 | AI_USAGE.md | Update; student reflection without AI |
| FR01 | test_cli.py, test_config.py | Trusted capacity/input |
| FR02 | test_clarification.py, live online-store | Reference completeness and clear control |
| FR03 | test_orchestration.py, #23 | Native provenance |
| FR04 | test_alternatives.py, #33-era live comparison | Suitability, supported tradeoffs |
| FR05 | test_validation.py, test_schemas.py | Human task quality; structural constraints |
| FR06 | test_rag_integration.py, #83/#86 | Corpus-specific relevance/entailment |
| FR07 | test_mcp_stdio.py, #95 | Least privilege and consent |
| FR08 | test_cli.py, test_validation.py | Honest status and uncertainty |
| FR09 | test_project_save.py, #95, #117 | Revision fidelity |
| FR10 | test_journal_capture.py | Observable provenance/redaction |
| FR11 | test_cli.py, #117 exports | Safe export |
| FR12 | test_safety.py, test_provider_transport.py | Injection, failure boundaries |
| FR13 | test_clarification.py, prior live clarification | Clear control if needed |
| FR14 | test_alternatives.py, prior live comparison | Human semantic review |
| FR15 | test_planning_analysis.py, prior live CPM | Actual automatic scope reduction unobserved |
| FR16 | test_risks.py, prior live risk register | Human risk relevance |
| FR17 | test_critic.py, live approval | Major-gap recall, false approvals; fresh replacement-model revision unobserved |
| FR18 | test_journal_capture.py | Capture/usage correctness |
| FR19 | test_journal.py, #119 readback | Retention, replay, no save authority |
| FR20 | test_run_manager.py, test_auto_recovery.py | Cancellation, bounded retries, no progress, duplicates |
| FR21 | test_planning_tools.py, #76 live | Advisory tools cannot authorize acceptance |
| FR22 | test_web_api.py, #117, #119 | Regression only; missed R2 pre-save observation remains unobserved |

Targets: 100% reference mandatory coverage on feasible completed cases, structural validity/native participation/source membership for all complete runs, zero unauthorized writes or observed leaks, correct restart readback. Quality, latency, usage and Critic performance measured separately; no SLA. See EVALUATION.md for historical failures and scope caveats.

## 06.1 case design

[Evaluation cases v1](EVALUATION_CASES.md) defines E01–E12, proposed reference rubric, paired design, metrics and evidence worksheet. Owner independent reference confirmation and scoring remain pending; no generated outputs or demo data. Scope reduction and Critic revise/re-review are conditional observations, not guaranteed live outcomes.

## 06.2 integration and security

[Coverage review](PHASE_06_SECURITY.md) maps exact existing regressions and accepted CI to issue #13 and adds four direct ASGI admission tests. No runtime change or new dependencies. Exact earlier candidate CI passed; no fresh local full test execution, actual penetration test or exhaustive audit claimed.

## 06.3 live acceptance preparation

[Owner-local runbook](PHASE_06_LIVE.md) prepares exact #3 smoke and E02 difficult scope with disposable ignored stores and owner-only output. See subsequent dated results; normal smoke passed, E01/E02 timed out, stop rule active. No duplicate inference. 06.0 documentation, 06.1 case design, 06.2 coverage and regression code, 06.3 runbook prepared; earlier exact CI passed, human reference confirmation outstanding. #13/#3 stay open until the applicable integration/acceptance gate.


## 06.3 provider replacement evidence (ADR-082)

Owner-reported live normal smoke (2026-12-11, Python 3.12.13, agent-framework 1.26.0, uv 0.13.13 previously reported, Chat Completions): former model azsydsttjnlbfjbgqnwd text HTTP 404, zero callbacks, exit 1; authenticated /models HTTP 200, former ID absent. Qwen3.8-27B text PASS then total timeout, exit 1; Qwen3.8-Flash-Next-NVFP4 text/function-result PASS then total timeout, exit 1 on two reported attempts. Muse-Glimmer-30B-NVFP4 all three PASS, exit 0, 103.73s; jwwqblcgkizlhxjjbkcp all three PASS, exit 0, 27.853s; ctraxdkjuwfrlivzrhgt all three PASS, exit 0, 29.839s. Owner effective run timeout 180s, provider attempt timeout 45s, retries 2. Standalone smoke shares total timeout, does not exercise managed per-attempt policy. Branch shown feat/p06-evaluation; exact local SHA not supplied. Select jwwqblcgkizlhxjjbkcp as provisional default based on shortest observed successful smoke, not statistical speed or semantic superiority. Other passing IDs are manual alternatives only; no automatic fallback. Historical GPT OSS evidence remains attributed to original model. No further smoke required merely to repeat this success; managed E02 and later matched evaluation pending.

Earlier candidate `2d5c49e7d0ad9af173db1e69750cdb64d1c86cc3` all four CI passed (Python 48745464146, frontend 48745464066, Docker 48745464038, advisories 48745464188). Scoped replacement default and regression now require exact CI. E02 and independent human review remain pending; keep #13 open. #3 native smoke evidence satisfied at owner-reported level, exact local SHA unverified; close only under accepted integration workflow.


## E02 actual managed attempts — 2026-12-11

Owner executed on exact `33f2670b4750cd11ebe8c68233b07b520da085f1`, selected Chat Completions mode, fixed E02 input and 1h capacity, fresh isolated stores per attempt, no save, automatic recovery off, max provider retries 2. A preliminary Zsh setup aborted before inference because status is a read-only shell variable; not an inference attempt. Use exit_code instead.

| Attempt | Model | Run / attempt deadline | Measured duration | Outcome |
|---|---|---|---|---|
| 1 | jwwqblcgkizlhxjjbkcp | 180s / 45s | 94.725s journal wall | error, exit 1, provider_attempt_timeout |
| 2 | ctraxdkjuwfrlivzrhgt | 180s / 45s | unknown | error, exit 1, provider_attempt_timeout |
| 3 (diagnostic) | jwwqblcgkizlhxjjbkcp | 300s / 90s | 123.88s shell wall including CLI overhead | error, exit 1, provider_attempt_timeout |

All three reported validation false, total_hours null, capacity 1.0, next_action Check provider latency and connectivity before retrying. No semantic feasibility verdict established. First attempt sanitized journal: run 7606dc5bfe584f67b3040c2b66f91494; failed/error, journal complete, 94725ms; 2 agent invocations, 3 model turns, 2 responses, 1 model error, 2 tool dispatches, 0 validation callbacks, 3 transport attempts, 0 retries, 1 transport error, workflow_retryable=false, aggregate input/output/total token usage null. RequirementsEngineer turn1 HTTP200 body_eof 41984ms; SoftwareArchitect turn2 HTTP200 body_eof 3996ms; SoftwareArchitect turn3 HTTP200 timeout 45009ms without body completion. Observed correct post-header no-retry and fail-closed behavior. Attempts 2/3 detailed journal timings not provided; do not infer their stages, retries, or usage. Source: owner transcripts and [PR notes](https://github.com/Aliz-f/planforge/pull/120#issuecomment-7615835322), [attempt 2](https://github.com/Aliz-f/planforge/pull/120#issuecomment-7615917783). Raw data remains owner-local.

All four exact candidate workflows at 33f2670 passed: [Python](https://github.com/Aliz-f/planforge/actions/runs/48750553557), [frontend](https://github.com/Aliz-f/planforge/actions/runs/48750553377), [Docker](https://github.com/Aliz-f/planforge/actions/runs/48750553348), [advisories](https://github.com/Aliz-f/planforge/actions/runs/48750553345).

Decision: stop E02 live attempts at three (two under baseline, one separate diagnostic). Diagnostic override not a new default or acceptance under original bounds. Preserve all failures; 0/3 accepted, E02 semantic result inconclusive, no reliability or global model-quality conclusion. Collect remaining sanitized journal summaries read-only if available. No further E02 without explicitly reviewed justification. Keep existing default, limits and no fallback. Phase 06.3 partial evidence: #3 normal smoke passed owner-reported; managed difficult-scope not established. Continue independent reference review and offline/historical 06.4 analysis without pretending live gate passed. Before any new live paired study, agree fixed settings and evaluate one feasible E01 control (count as first planned pair member if settings match); stop live study if provider unavailable rather than chase success. No issue closure or phase acceptance yet.


## 06.4 — Offline retrieval and historical semantic review candidate

See [PHASE_06_SEMANTIC.md](PHASE_06_SEMANTIC.md) for historical findings, distinct anchor/semantic measures, owner reference worksheet and fixed E01 feasible control. Added explicit curated-only benchmark mode and two offline regression tests, no import/inference required. Owner and exact Python CI benchmark values agree: 15/40 overall, 15/17 eligible anchors, MRR .3625 and .852941 respectively, identical at k=3/5; all four negatives empty. 530 Python tests passed. See PHASE_06_SEMANTIC.md for timings and limitations. No fresh human labels, live quality scores or completed comparison claimed. E02 remains inconclusive.


## Actual E01 feasible control — 2026-12-11

Owner executed exact f63e0c329069b04e68e88627e1a4c73c72184351, selected model jwwqblcgkizlhxjjbkcp, Chat Completions, Critic off, fixed E01 request and 40h capacity in fresh isolated stores, no save. Effective run/attempt deadlines 180/45s, max provider retries 2, tool calls 16, model turns 40, revisions 2, rag_top_k 3, auto_retry_run false, detailed journal. Corpus actually expanded: 748 documents, 11942 chunks, 11751746 indexed bytes, 26603 vocabulary, 733805 postings (same inventory counts as historical expanded corpus, not independent content identity verification). This is not the 15-document offline curated benchmark.

Shell wall 86.30s including CLI overhead; exit 1, status error, reason Provider execution stopped: provider_attempt_timeout., validation false, total_hours null, capacity 40.0, next_action Check provider latency and connectivity before retrying. Returned requirements/tasks/deferred_requirements/knowledge_sources counts all zero. These are final result counts, not proof no intermediate artifacts or native calls. Detailed journal not yet reviewed; exact failed agent, HTTP response stage, retries, token usage, journal duration and run ID unknown. No quality score; no accepted candidate. Independent human reference confirmation not supplied. E01 counts as attempted first Critic-off member, not a completed pair.

Four current managed attempts (E02 three, E01 one), including one extended-timeout diagnostic, all failed with provider_attempt_timeout; three baseline-limit attempts and one diagnostic. Simple feasible E01 also fails, so problem not isolated to impossible E02; underlying cause not established, no population-level reliability or model-quality inference. Stop further live experiments (E01 Critic on, E06/E07 both modes not attempted), no additional retries, model switching or timeout increases. Matched comparison unavailable; precision, recall, false approval and quality deltas N/A/unmeasured, not zero. Preserve existing settings, source and demo data. Continue offline/recorded evidence and independent owner-local historical semantic review; record missing E08/E10 labels, no fabricated scores. No claim #13 fully satisfied. Exact docs-only 6d9010e all four CI passed (48755364889 / 48755364718 / 48755364723 / 48755364731); new docs candidate CI required.


## 06.4 historical consolidation

[PHASE_06_HISTORICAL.md](PHASE_06_HISTORICAL.md) reconciles historical live Critic revise/re-review, approved plan concerns, exact prior revision evidence, offline control test names and E01–E12 outcome matrix. Historical revise/re-review was observed; fresh replacement-model evidence is absent. 0 complete matched pairs; 1 attempted timeout, 5 not attempted. Human scores remain pending. No new live run, raw seed access, regeneration or runtime change. 06.5 next; #13 partial, keep open.


## 06.5 metrics and remediation

[PHASE_06_METRICS.md](PHASE_06_METRICS.md) consolidates measured denominators, C01–C09/FR01–FR22 evidence dispositions, prioritized remediation and explicit 06.6 integration decision. Exact 66a12a2 Python 530/530 (80.511s); current frontend/advisory success, Docker pending at check. No new confirmed runtime defect from limited review, no changes to production code/settings/corpus/seed. #13 partial, owner decision needed before any integration of incomplete acceptance; no closure or silent waiver.


## 06.6 final audit candidate

Owner requested the next integration step and correction of identified issues. See [final audit](PHASE_06_INTEGRATION.md): narrow mixed-case HTTP field admission hardening, benchmark input/anchor consistency and deterministic regression assertions, explicit rejected-Critic journal reason assertion, active-document stop-rule reconciliation. New exact CI required. Integrate only verified partial work, not a waiver of #13; no new model call or demo changes.


## Final integration verified / Phase 07 entry

PR #120 standard merge 0ea39a97c781f31d83ec6be7fc42c7e6c3357d07, source 8f5a09d91013b137291bf36a84fd02a436a5d435 retained, identical tree, exact PR and merged-main CI passed (533 Python tests; 67 frontend PR tests and Chromium, Docker, advisory). #3 completed after main gate. #13 remains open for blocked live and independent human semantic evaluation. See [PRE_PHASE_07_HANDOVER.md](PRE_PHASE_07_HANDOVER.md) for exact workflow links, report evidence and next gate. No further live runs or demo regeneration.
