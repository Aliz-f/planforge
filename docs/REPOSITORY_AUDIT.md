# Repository consistency audit — expanded roadmap (2026-12-09)

## Scope and evidence
Audited remote main 208559630555eb0f006719a870394ff4bf32e65c, recursive tree (not truncated), source files, prompt files, test inventory, configuration, CI, existing documents, open issues and retained branches. No open PRs at audit start; merge-only settings true/false/false/false. Local working tree and .env not accessible or read. Dependency manifest and lock presence/pin checked from tree/manifest and preceding passing locked CI; large generated uv.lock was not manually reviewed line-by-line. This is a planning consistency audit, not a fresh full security/code review or implementation. No new runtime, prompt, test, settings, lock or dependency changes are required until scoped feature PRs.

## Code impact map
| Existing file / group | Current baseline | Future change point |
|---|---|---|
| planforge/__init__.py | package marker | unchanged unless needed |
| planforge/config.py, .env.example | validated existing timeout/tool/revision, planned settings | #51/#53 add validated journal and runtime settings with tests |
| planforge/provider.py | shared native client | #52 usage observation, #53 attempt timeout/retry enforcement; inspect SDK support before claim |
| planforge/agents.py, prompts/architect.md, prompts/planner.md, prompts/supervisor.md | 3/4 native agents and 3/4 tools | #54 optional typed native tools; role prompts change with actual wiring; #7 RAG later |
| prompts/clarification.md, prompts/critic.md, prompts/critic_supervisor.md | bounded questions and exact review | retain behavior; #52 capture actual observable messages/reviews; #53 propagate safe lifecycle feedback where relevant |
| planforge/runtime.py | RunState and agent/chat/function middleware, compact events, exact evidence, caps | #52 instrument observed boundaries; #53 enforce new caps/cancellation; #54 expand allowlist/admission |
| planforge/orchestration.py | run_plan, preflight, exact candidate validation, one bounded supervisor continuation | #52 optional trusted journal context; #53 shared manager and safe terminal handling; preserve final gates |
| planforge/clarification.py | two-round validation | #52 record questions/answers, #53 manage session budgets; no semantic bypass |
| planforge/cli.py | terminal input and final export | #52 managed capture, #53 lifecycle/cancel, history/replay; preserve stdout/exit compatibility |
| planforge/schemas.py | strict model candidate and trusted PlanResult | keep compact trace and candidate contract; new journal schemas separate |
| planforge/rendering.py | deterministic escaped Markdown | preserve accepted/incomplete semantics; UI renders safe journal separately |
| planforge/planning_analysis.py, planforge/validation.py | pure DAG/capacity/scope | reuse existing calculations in advisory schedule tool #54; no new final acceptance path |
| planforge/critic.py, planforge/risks.py | strict review and rule-based risk screening | journal safe findings and actual review outcome, keep validation/analysis unchanged |
| scripts/provider_diagnostics.py, scripts/smoke_test.py, scripts/__init__.py | isolated provider probes | maintain sanitized diagnostic output; no fake managed journal evidence |
| tests/test_agents.py, test_orchestration.py, test_critic.py | actual synthetic SDK wire/delegation/evidence, caps | extend with new native hooks/tools, lifecycle and retry regressions |
| tests/test_clarification.py, test_cli.py, test_config.py | CLI and input/config tests | extend managed session/cancel/capture settings and compatibility |
| tests/test_alternatives.py, test_planning_analysis.py, test_risks.py, test_schemas.py, test_validation.py | pure contract/algorithm regressions | preserve; reuse for advisory tool safety tests |
| tests/test_provider_diagnostics.py | sanitized provider diagnostics | preserve separate probe tests |
| .github/workflows/ci.yml, pyproject.toml, uv.lock, .python-version | pinned SDK/uv and locked offline checks | unchanged in plan; future scoped new dependencies/tests only |
| .gitignore, data/.gitkeep, knowledge_base/.gitkeep, prompts/.gitkeep | ignored generated DB/log/export dirs and placeholder dirs | already excludes both databases/logs/outputs; add any new paths only with implementation |
| README, AGENTS, CONTRIBUTING, all docs, examples, templates | current contract/evidence and old minimal future UI plan | updated active roadmap, links, planned interfaces, acceptance gates; historical measurements preserved |

## Decisions
- ADR-033/034 introduce approved Phase 01.7 and expanded Phase 04; no claims of new working features.
- Keep four native roles (Critic opt-in), no new LLM role or raw model orchestration. Add three read-only advisory tools; actual usage dynamic and evidence observed.
- Separate project DB and execution journal; detailed default, safe redaction/omission, no hidden reasoning or raw transport dump; persistent run/session lifecycle.
- Existing code/test baseline remains 187 passing tests as of prior PR #50 CI 48185448610; main push CI 48185572625 also succeeded; this plan PR must pass same CI. No local or campus run in planning session.
- Prior dates were proposed; expanded scope requires team re-estimation and official deadline confirmation. Do not assign B/C without coordination. Work item #51 is next; no new code started.

## Follow-up audit (01.7.1)
Remote main unchanged since roadmap merge 8e9e73b5; actual main push CI 48189218214 passed. No open PRs or active feature branch conflicts at session start. Re-read active requirements, code/config/test inventory and issue dependencies. Fixed stale next-RAG statement and minor AGENTS list punctuation; historical evidence retained. Current dependency pin unchanged. Implement #51 as separate SQLite journal, no overlap with #8 project repository. Local checkout and team assignments not accessible; no secret inspection.

## Phase 01.7.1/2 implementation reconciliation
Phase 01.7.1 PR #58 merged at d17a503702aebc202a7d35a7b88bdd84dc61dd21; original source tip 61dee68000996a34124b69babd6ff9dd87325dc3 verified second parent and retained feat/p01-07-01-journal. Initial CI 48255519640 failed on missing MAX_EVENTS import; corrected, added cross-connection alias regression. Final CI 48255702067/job 148136754399 passed 199 tests in 3.127s, locked sync/compile/import/unchanged lock; issue #51 closed.
#52 introduces journal_capture.py/observed.py and scoped hooks in runtime, orchestration, agents and CLI; tests use temporary journal and actual native synthetic SDK. Existing candidate/tool/trace contracts unchanged. No project memory or UI yet. CI and live evidence pending for #52.

Corrected #52 CI 48257614538/job 148143131628 passed 211 tests (6.233s), locked sync, syntax, SDK imports and unchanged lock. Actual native synthetic HTTP/SSE verified four agent starts/ends, eight logical model requests/responses matching wire calls, four native tools with parent spans, role instructions from actual options.instructions matching wire headings, linked review/candidate alias, real rejected/revised artifacts including two rejected Critic reviews followed by approval, secret/hidden-content exclusion, complete/partial usage accounting (null totals with observed subtotals), preflight and cancelled terminal rows, metadata mode, quota fail-closed and offline CLI replay. No campus run performed; actual provider usage availability, complete live capture and reliability remain separate gates. #51 merged-main CI 48255821674 passed. Final handover PR revision CI must pass before merge.
Phase 01.7.1 is integrated/accepted; 01.7.2 native capture implemented and offline-verified (integration PR #59). Next #53 business-grade run lifecycle after #59 merge. Full live observable sample is still required by Phase 01.7 acceptance; Phase 02 waits for #54. Run a real --sample --critic with default detailed journal and inspect safe summary/coverage; no new live result claimed.
No direct main push or dependency change; current docs distinguish implementation from planned controls. Final integration CI pending at this entry.

### Final journal implementation handover
PR #59 integrated at e4fa6735379297db0a0abd782117a3a557563781; source b90974d276539b5ccb222bca18c5c24294754828 verified second parent and retained feat/p01-07-02-native-journal. Final PR CI 48258056697/job 148144602085 passed 212 tests (8.561s), locked sync/compile/import/unchanged lock; merged-main push CI 48258181566 succeeded. Active cursor regression passed. Issues #51 and #52 closed on offline acceptance; full campus capture remains pending. Next #53 business-grade run lifecycle, then #54 advisory native tools; RAG integration remains gated by Phase 01.7 acceptance. No live execution by assistant, no dependency change.
No local checkout or complete line-by-line security audit claimed; the repository audit is a consistency and implementation-boundary review.
