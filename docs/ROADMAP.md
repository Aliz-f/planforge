# PlanForge development tracker

Team of three. Proposed dates only; verify official Moodle deadline (prior planning used Dec 18, 18:00). Tick only when validated, merged with original source commits reachable from main and verified source ref before any separately authorized cleanup, and accepted; teammate review is optional.

| Phase | Target | Main deliverable | State |
|---|---|---|---|
| 00 | Dec 8–9 | Shared repo, design/contracts, live compatibility | Integrated; separate smoke tracked for Phase 06 |
| 01 | Dec 9–10 | Three native agents, tools, CLI | Core integrated; 01.6.1 integrated/live verified; 01.6.2 live verified; 01.6.3 live critical path verified; 01.6.4 integrated/live verified; 01.6.5 integrated/live functional demonstration passed |
| 01.7 | Accepted | Execution journal, run controls, native tools | #51–54 and #71 integrated; PR #76 302 tests; standard and targeted live gates passed |
| 02 | Accepted | RAG knowledge and retrieval | #6/#7/#85 accepted; PR #86, 357 tests, 748 docs/11,942 chunks, 90% Hit@5, native live passed |
| 03 | #88 consistency audit accepted | MCP + SQLite durable project memory | #8/#9/#10 accepted; PR #95, 428 tests and live revision history |
| 04 | Accepted | Figma-approved React + FastAPI workspace | WEB.0–5 accepted; PR #117 exact PR/main CI, owner live/restart/save/export/CLI parity; Streamlit retired |
| 05 | After 04 | Docker and both databases volume | Completed; PR #119 merged and supplementary owner readback passed |
| 06 | After integration | Operational/security/semantic evaluation | Not started |
| 07 | After 06 | Report, agent table, submission | Not started |

## Phase 00
- [x] Create GitHub repo.
- [x] Configure merge commits only and disable automatic branch deletion (ADR-015).
- [x] Integrate foundation PR #2 after CI; source SHA is merge parent and branch retained.
- [ ] Coordinate teammate access and roles independently of merge.
- [x] Verify uv lock, locked sync and CI on Python 3.12 (implementation and merged main CI passed).
- [x] Pass text, native function and nested agent delegation diagnostics (Chat Completions, 2026-12-08).
- [x] Separate normal smoke (#3): owner reported all three PASS on replacement model jwwqblcgkizlhxjjbkcp; exact local SHA not supplied, default change CI/integration pending (ADR-082).
## Phase 01
See [PHASE_01.md](PHASE_01.md) for precise acceptance.
- [x] 01.1 Shared schemas and deterministic validation (#16): PR #19 merged, source ancestry/retention verified, CI passed.
- [x] 01.2 Three native agents and prompts (#4 / PR #20): merged with retained source, CI passed.
- [x] 01.3 Bounded supervisor orchestration and trace (#17 / PR #21): merged with retained source; CI passed.
- [x] 01.4 CLI and deterministic rendering (#5 / PR #22): merged with retained source, 80 tests passed.
- [x] 01.5 feasible live sample: complete, 29/30 h, all three native tools OK, 28.112 s; 92 offline tests passed.
- [x] 01.5 core integration (#18 closed): PR #23 merged at aaede0c1; source retained; final PR and main CI passed. Supplementary smoke/difficult-scope live checks moved to Phase 06.

## Phase 01.6 — Advanced planning capabilities
User approved all five enhancements on 2026-12-08. Implement sequentially before integrated Phase 02 work; independent knowledge/data components may be coordinated in parallel. See [PHASE_01_6.md](PHASE_01_6.md).
- [x] 01.6.1 Interactive requirements clarification (#24 / PR #29): integrated, 106 offline tests passed, live two-round scenario complete (60/60h); source retained.
- [x] 01.6.2 Architecture comparison (#25 / PR #31): integrated, 119 tests passed, final/main CI and ancestry verified.
- [x] 01.6.2 live coverage follow-up (#32 / PR #33): integrated at 007c33da; 127 offline tests, final/main CI and ancestry verified. Corrected live sample complete, 28/30h, eight requirements, three considered architectures, 46.852s.
- [x] 01.6.3 Critical path and scope optimization (#26 / PR #35): integrated at f94ca2c6, 146 tests, final/main CI and ancestry verified.
- [x] 01.6.3 live prerequisite follow-up (#36 / PR #37): integrated at 2383ec12; 150 tests, final/main CI and ancestry verified. Second live run failed during architecture revisions.
- [x] 01.6.3 transactional revision follow-up (#38 / PR #39): integrated at 33c4aa83; 153 offline tests, final/main CI and ancestry verified. Corrected live sample complete, 29/30h, 24h ideal duration, 28.796s. Automatic scope removal not triggered; live reduction/recovery evaluation tracked under #13.
- [x] 01.6.4 Risk register and mitigation (#27 / PR #41): integrated, 169 tests, final/main CI and ancestry verified; live sample complete with seven risks, 28/30h, 21.423s.
- [x] 01.6.5 Native Critic agent, opt-in review (#28 / PR #43): integrated at 634aa286, 182 offline tests passed; final CI 48177893076 and main CI 48178039515 passed; source ancestry/retention verified. First live demonstration failed closed (no Critic call); #45 / PR #46 correction merged, CI passed 184 tests, second live test reached all four agents but both Critic reviews rejected; #48 / PR #49 correction merged, 187 tests passed, third live sample COMPLETE with approving native review (28/30h, 38.463s). Live revision and semantic quality evaluation remain Phase 06.

## Phase 01.7 — Observable and reliable operations (accepted)
See [PHASE_01_7.md](PHASE_01_7.md), ADR-033/034.
- [x] 01.7.1 #51 journal schema, redaction, durable SQLite storage, retention/export; PR #58 merged, 199 tests passed.
- [x] 01.7.2 #52 actual native messages, tool I/O, candidate/review history, metrics, ordered live events and replay; PR #59 merged; 212 tests, final/main CI passed. Normal real provider capture and final corrected Phase 01.7 gate demonstrated.
- [x] 01.7.3 #53 business-grade execution controls (accepted): native admission, review whitespace normalization and separated metrics integrated (#61); model-turn cap and repeated rejection guard integrated (#62; 220 tests); application-managed candidate publication integrated (#64; 232 tests; successful live functional report); provider controls integrated (#66; 247 tests; normal live verified); shared manager, session caps, cancellation and recovery integrated (#68; 264 tests), real managed CLI gate passed (43.527s, 29/30h, actual revise/re-review and recovery).
- [x] 01.7.3F #71 opt-in bounded automatic workflow recovery (ADR-042); PR #72 merged, 278 tests passed on final PR and merged main. No live fault induction.
- [x] 01.7.4 #54 three optional native tools integrated (#74), live corrections (#75/#76), 302 tests passed. Standard 87836a0a... and targeted c71ade10... both COMPLETE; all three advisory tools observed, exact approving Critic, final gates pass and exported journal reconciled.
01.7 functional gate satisfied. Coordinate integrated RAG with B/A (#6/#7); Phase 06 broader evaluation remains open.

## Phase 02 — retrieval and native integration
- [x] #6: attributed knowledge docs (15/45 sections), bounded TF-IDF, 18 retrieval test methods; PR #81, final/main CI 328 tests; source SHA retained.
- [x] #7 native Architect RAG: actual search and observed source membership through planner/optimization/risk/Critic/final gates, shared journal and limits; PR #83, exact PR/main CI 343 tests; campus run 39f8c6e6... COMPLETE with 3 retrieved/2 exact cited, exact approval; see PHASE_02.md. Broader semantic/corpus review #13.
- [x] #85: verified 733 pinned imported documents (748 total/11,942 chunks), 40-query benchmark 90% Hit@5, actual native imported-source citation gate; PR #86 merged, final/main CI 357 tests, source tip retained. Preserve four misses and semantic caveats for #13.
- [x] #88: pre-Phase 03 consistency audit; PR #89 merged, 368 tests on exact PR/main CI, source retained. Phase 03 #8 next.
## Phase 03
- [x] #8: standalone SQLite ProjectRepository, immutable revisions, trusted evidence, restart/isolation/conflicts; PR #91 merged, 395 tests on exact PR/main CI, source retained.
- [x] #9: actual MCP stdio discovery/invocation with scoped project tools; PR #93 merged, 407 tests on exact PR/main CI, source retained.
- [x] #10: authorized supervisor memory integration, journal linkage and actual restart continuation. PR #95 merged; exact PR/main CI 428 tests, actual live revision 1 → 2 and immutable history verified; retained source. #11 next.
- [ ] Save and retrieve plan/decisions after restart.
- Pre-UI gate #97 accepted: PR #98 merged; exact PR/main CI 439 tests, retained source. #11 may start.

## Phase 04 — Custom frontend migration
See [PHASE_04_WEB.md](PHASE_04_WEB.md) for active staged plan (#104); [PHASE_04.md](PHASE_04.md) is historical. Owner approved Figma. No merge of rejected #103 presentation branch.
- [x] WEB.0 preparation: #105 merged, exact PR/main CI 465 tests, source retained and identical tree verified.
- [x] WEB.1 FastAPI single owner, local security, commands/queries and live cursor stream; #106 merged, exact PR/main CI 472 tests, generated schema verified.
- [x] Pre-WEB.2 audit #108/#109: exact PR and merged-main CI, schema equality, retained source ref; #108 closed. See [audit](PRE_WEB2_AUDIT.md).
- [x] WEB.2 #110/#111: imported design, locked frontend, typed API and real Workspace; exact PR and merged-main CI passed, #110 closed. See [workspace handover](WEB2_WORKSPACE.md).
- [x] WEB.3 #112/#113: eight exact execution views, live/replay and explicit controls; exact PR and merged-main CI passed, #112 closed. See [execution handover](WEB3_EXECUTION.md).
- [x] WEB.4 #114/#115 Project Roadmap, seven real views, native save and immutable revision comparison accepted on exact PR/main CI. See [roadmap handover](WEB4_ROADMAP.md).
- [x] WEB.5 #116 Owner E2E evidence verified, Streamlit retired, PR #117 merged and exact PR/main CI passed; #116/#104/#55/#56 closed; then #12. See [WEB5 acceptance plan](WEB5_ACCEPTANCE.md).

Historical legacy milestones:
- [x] 04.1 #11 interactive app shell and shared run controls. PR #99, 451 PR/main tests and actual browser run; manual post-fix timing/layout/keyboard checks carried into #55.
- [x] 04.2 #55 real-time agent activity, conversation/tool inspector, feedback/revisions, metrics and replay. PR #100 historical; combined React browser acceptance in WEB.5 / PR #117, closed.
- [x] 04.3 #56 project workspace, run history, plan views, comparisons, explicit save/continuation and safe exports. PR #101 historical; final React functional acceptance in WEB.5 / PR #117, closed (historical AppTest failure preserved in evidence).
## Phase 05
- [x] 05.0–05.1 deployment specification and secure listener: verified on exact PR CI.
- [x] 05.2 pinned multi-stage locked frontend/Python image: actual CI passed.
- [x] 05.3 Compose local port, persisted DBs/lease and recreation: actual CI passed.
- [x] 05.4 original owner-local seed verification: CI and configured-key scan passed; redistribution unapproved.
- [x] 05.5 atomic fresh demo bootstrap: owner initialization and existing-workspace reopen passed; supplementary exact original history readback deferred by owner.
- [x] 05.6 actual native Docker SDK/RAG/Critic/save, active SIGTERM/SIGKILL, committed-write crash, dotenv, launcher and VPN DNS/TLS passed.
- [x] 05.7 final repository consistency audit and handover prepared; exact code CI passed. Standard merge/main CI/issue closure recorded in PR #119/#12, not presumed here. See [PHASE_05.md](PHASE_05.md).
- [x] Supplementary owner-local exact 19-snapshot/35-journal readback passed; no new generation.
## Phase 06

See [PHASE_06.md](PHASE_06.md) for staged gates 06.0–06.6; 06.0 documentation, 06.1 proposed cases/rubric, 06.2 coverage/regressions and 06.3 live runbook prepared; initial CI passed; selected replacement native smoke passed; default-update CI passed; E02 three timeout failures, semantic result inconclusive; owner reference confirmation pending. 06.4 offline retrieval and historical semantic review candidate started; curated benchmark measured and reproduced, E01 control failed provider timeout, live comparison blocked, historical documentary Critic/revision consolidation prepared, human labels pending; 06.5 metrics/remediation documented; 06.6 partial integration verified on exact PR/main CI via #120; #3 completed, #13 unresolved. [Pre-Phase 07 handover](PRE_PHASE_07_HANDOVER.md) prepared.
- [x] Offline functional, operational and safety tests; historical native/persistence/UI evidence and current retrieval benchmark recorded (see limitations).
- [x] Owner normal native provider smoke (#3) recorded; successful three-stage smoke on three models.
- [ ] Difficult-scope semantic outcome, fresh live automatic scope optimization, matched Critic study and independent human labels (#13); stop rule active, no further runs under current gate.
- [x] Requirements/metrics traceability and proposed evaluation plan documented; no new feature expansion in final integration.
- [x] Exact final candidate and merged-main CI, retained branch, partial acceptance disposition (#3 completed; #13 open).
- [x] Pre-Phase 07 evidence index and handover prepared; report/release work not yet started.
## Phase 07
- [ ] README setup, sample data, dependency versions, final clean run.
- [ ] Fill report and PPTX, actual AI declaration; each student writes reflection without AI.
- [ ] Secret-free ZIP with code or public repo URL, report and agent table.

Parallel A core, B RAG/UI, C MCP/memory/Docker after contracts are available and coordinated. Integrate via validated PRs with merge commits only; preserve original commit SHAs and record source/merge refs before authorized cleanup (ADR-047). Peer feedback optional. Optional features must not block mandatory core. Dates are planning targets, not verified deadlines.

Expanded scope invalidates the previous detailed date targets; re-estimate with team and verify official submission deadline before committing calendar milestones. Prior dates were proposals, not verified deadlines. Prioritize functional course requirements and a working local application over cosmetic extras; do not defer approved capture/safety gates silently.

Phase 05 evidence is consolidated in PHASE_05.md. No production model call or seed redistribution during Docker acceptance.
