# Post-Phase 01 repository audit — 2026-12-09

Scope: [#79](https://github.com/Aliz-f/planforge/issues/79) / [PR #80](https://github.com/Aliz-f/planforge/pull/80), baseline 79f760f91dd2f8238125bbe097e01e5b3a5928fd. Reviewed current recursive tree, native core boundaries, deterministic planning, journal/store/capture, transport, lifecycle, CLI, configuration/pins/CI, prompts, tests, current documentation, issue/PR and branch history. Previous planning audit is preserved at [immutable baseline](https://github.com/Aliz-f/planforge/blob/79f760f91dd2f8238125bbe097e01e5b3a5928fd/docs/REPOSITORY_AUDIT.md).

| Finding | Resolution |
|---|---|
| ADR-046 status envelope overwrote full per-tool remaining-attempt inventory | Preserve existing scalar and add trusted advisory_attempts_remaining_by_tool map on all advisory envelopes. Limits unchanged. |
| JSON-escaped configured credential could evade a raw string match | Shared literal/escaped configured-secret guard at advisory, specialist, review, candidate and final-response boundaries; no general secret-detector claim. |
| CLI explicit export inherited default umask | Exclusive owner-only file creation (POSIX); honest partial-write diagnostic, no overwrite. |
| Root diagnostic JSON exports not ignored | Ignore journal-*.json and fresh-run.json at root; use ignored outputs/ for other generated reports. |
| Redundant prompts/.gitkeep | Remove; real prompt files keep the directory tracked. Retain placeholders for intentionally empty data/ and knowledge_base/. |
| README/status/contracts and old validation instructions mixed completed and pending claims | Current documents reconciled; chronological evidence preserved in immutable baseline; concise report evidence index. |
| 44 historical branch refs cluttered navigation | All matched exact second parent of merged PR and reachable in main's 157-commit history; manifest and dry-run operator cleanup. ADR-047 permits explicit verified deletion, no rewrite. |

Initial corrective code CI [48338587609](https://github.com/Aliz-f/planforge/actions/runs/48338587609): 307 tests in 25.090s, locked sync, compile and SDK imports, unchanged dependency lock. Final PR CI and merged status recorded on #80. No new dependency or runtime feature; no weakened acceptance or increased limits. No live provider invocation by assistant.

## Remaining risks and audit limits

- No local authenticated clone: direct GitHub DNS unavailable; reviewed through connected repository tools and actual Actions. The locked generated dependency file is validated via CI, not a fresh CVE/advisory or exhaustive dependency audit. No claim all possible bugs/security flaws have been found.
- Native nested termination may still emit sanitized SDK AttributeError on forced no-progress stop; existing fail-closed behavior verified. Broader diagnostics and reliability evaluation remain #13. Do not enable detailed provider errors with sensitive data.
- Phase 02 must explicitly pass only observed source IDs throughout final validation, scope fitting, risk screening and coverage advice. Current empty-source restriction is correct for Phase 01; not a current functional defect. Coordinate #6/#7.
- Semantic requirement extraction, real effort accuracy, test quality and independent Critic fallibility remain Phase 06 evaluation. No fabricated live tests, RAG, UI, project memory, deployment or provider fault induction.
- GitHub connector cannot delete remote refs and direct network failed; 44 old branch references are eligible, not actually removed by assistant. Operator utility performs guarded cleanup from authenticated clone. See BRANCH_HISTORY.

## Pre-Phase 03 consistency audit — #88 (2026-12-09)

Baseline `edaf65784c5cc0c0eeec20d922fc26462ab0293e`, including #87 docs acceptance. Inspected full tracked recursive tree, current issue/PR/CI state, module inventory and relevant implementation boundaries (configuration, CLI, schemas/validation, planning, agent factory/orchestration/runtime, journal/store/capture, transport, RunManager, retrieval/import/evaluation), prompts and test contracts. Compared current docs and milestone labels; checked relative links in current/historical docs, all 15 bundled Source-IDs and exact 733-file manifest counts, 40 benchmark anchors and config/CI contracts. Direct git ls-remote failed DNS; connected GitHub reads and Actions are authoritative. This is a targeted repository-wide consistency audit, not line-by-line formal verification, exhaustive vulnerability assessment, dependency advisory scan or live semantic evaluation.

| Confirmed discrepancy | Correction |
|---|---|
| Current architecture diagram, top-level README, specification, config, UI and validation guidance still described RAG as pending or used six/seven registered tools | Reconcile Phases 00–02 status, diagram and 7/8 current inventory; separate accepted local retrieval from planned project memory/UI/Docker; preserve historical evidence. |
| Backlog omitted #85; current handover did not gate #8 on audit | Add accepted P02-03 and #88 prerequisite, preserve ownership. |
| Current factory signature omitted retrieval providers; manager description skipped observed wrapper | Correct public composition table and current local snapshot contract. |
| Settings resolved symlinked knowledge paths before retriever could reject them | Reject redirects/parent traversal in knowledge config before normalization; no new DB-path behavior. |
| Nonstring error code and huge integer score could raise low-level errors in retrieval helper | Controlled invalid_knowledge_result/arguments; retain credential checks, exact row schema, finite score bounds. |
| Benchmark used ID-prefix matching and omitted negative-hit details | Retain exact document identity internally; report negative result IDs/URLs/scores. Existing corpus and labels unchanged. |
| Offline verification trusted locally updated notice hashes and source metadata, aggregate limit checked only after staging | Recheck unchanged notice Git blob/length, normalized document identity and pinned URL, exact staged count and normalized byte budget. Local normalized content still relies on trusted sidecar; no hostile-filesystem guarantee. |
| Live R7 planning instruction became deferred product requirement; combined query retrieved weak evidence; Critic found missing health endpoint | Refine supervisor/architect/Critic instructions; add targeted evaluation cases. Offline tests verify mechanics, not future LLM behavior. |

Regression tests cover redirect handling, malformed native values, exact anchor identity, negative details, import notice/metadata and size enforcement, and repository config/defaults/relative links. CI required on exact audit head; no claim of completion before merge. No dependency or lock edit, no external write capability, no model/tool limit or result schema change, no automatic data replacement and no raw imported corpus/journal inspected or committed. Individual upstream content/licensing review, retrieval semantic accuracy, actual prompt effectiveness, broader live/restart/security checks remain #13. No Phase 03 code added.

Initial audit CI 48395895277 ran 367 tests, with one new fixture error: the prefix-collision test accidentally reused the existing fixture's `alpha` document ID, correctly rejected by corpus duplicate protection. Correct the synthetic IDs without weakening validation; add explicit redirected-root alternate-path regression. Final exact CI required.

Final audit acceptance: source `fix/pre-p03-consistency` at `b946de3b6ccd3a053fcd4561dd478e644acfbdb6`, standard merge `79b07a3ccc48304b2a6277fd685da57729da7fa4` (#89), exact second parent and retained remote source verified. Initial CI 48395895277: 367 tests, one fixture error; fixed duplicate synthetic ID and added redirected-root alternate-path test. [Exact final PR CI](https://github.com/Aliz-f/planforge/actions/runs/48396246214) 368 tests in 23.769s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48396492417) 368 tests in 23.638s; locked Python 3.12, compilation, SDK imports and unchanged lock passed. 35 changed files, 11 added tests. #88 closed. No Phase 03 implementation or new provider call; full import and historical metrics unchanged. Actual prompt effectiveness and semantic correctness remain #13 evaluation. Direct git DNS unavailable; no exhaustive security or formal verification claim.
