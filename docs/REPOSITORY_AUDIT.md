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
