# Verification and report evidence

Current summary as of 2026-12-09. The complete historical log, including failed attempts, exact historical source/merge SHAs, CI logs and corrections, is preserved at [immutable baseline 79f760f9](https://github.com/Aliz-f/planforge/blob/79f760f91dd2f8238125bbe097e01e5b3a5928fd/docs/VERIFICATION.md). See also [historical status](https://github.com/Aliz-f/planforge/blob/79f760f91dd2f8238125bbe097e01e5b3a5928fd/docs/STATUS.md), [PHASE_01_AUDIT](PHASE_01_AUDIT.md), [branch/PR manifest](PHASE_01_BRANCH_HISTORY.tsv) and [AI usage](AI_USAGE.md). This summary is not a substitute for the student's own reflection.

## Accepted implementation and evidence index

| Capability | Representative PRs | Verified test/live evidence |
|---|---|---|
| Foundation, uv and native compatibility | #2 | Chat Completions raw and native text/function/nested delegation diagnostic PASS; Responses native function round-trip failed on tested gateway. Separate normal smoke #3 remains open. |
| Core schema, roles, runtime and CLI | #19–23 | 92-test integration; fourth live core sample COMPLETE, 29/30h, 3 accepted native calls, 28.112s. |
| Clarification | #29–30 | 106 tests; actual live two answered rounds, final complete 60/60h. |
| Architecture comparison | #31, #33–34 | 127 tests; corrected live 28/30h, three considered approaches, 46.852s. |
| CPM and optional scope selection | #35, #37, #39–40 | 153 tests; corrected live 29/30h, 24h ideal duration, 28.796s; automatic removal not triggered in that live run. |
| Risk register | #41–42 | 169 tests; live 28/30h, seven advisory risks, 21.423s. |
| Independent Critic | #43, #46–50 | 187 tests; corrected live approve 28/30h; later live revise/revalidate/re-review in #70. |
| Journal and observable SDK capture | #58–60 | 212 tests; actual native SDK loopback, replay and metrics; normal live capture confirmed. |
| Runtime bounds, publication and transport | #61–67 | 247 tests; native preflight, exact receipts, no-progress, model/transport budgets and retry policy. |
| Managed lifecycle | #68–70 | 264 tests; real managed live sample 29/30h, 43.527s, actual revise/re-review. |
| Opt-in linked automatic recovery | #72–73 | 278 tests; native loopback recovery and ineligible failures; live recovery-enabled normal success only (no actual campus restart). |
| Advisory tools and live corrections | #74–78 | 302 tests at accepted baseline; targeted all three read-only tools plus required workflow, exact review; see below. |
| Post-acceptance repository audit | #80 | Initial code CI [48338587609](https://github.com/Aliz-f/planforge/actions/runs/48338587609): 307 tests, 25.090s, locked sync/compile/import and unchanged lock. Final exact-head CI, merge and main CI on PR #80. |

## Recent actual live runs (user supplied)

These are individual functional demonstrations, not randomized benchmarks. All have zero provider transport errors/retries and no automatic workflow retry.

| Run ID | Result | Seconds | Model turns | Accepted native tools | Tokens | Events |
|---|---|---:|---:|---:|---:|---:|
| 795134667f2549b383e726cf71fc0abf | incomplete | 79.880 | 18 | 7 | 77,722 | 156 |
| 3a9a6a22c303459fbec2673606fa7084 | complete | 34.414 | 8 | 4 | 29,952 | 72 |
| 87836a0a48e2488490e911d3ad8af295 | complete | 58.871 | 8 | 4 | 29,244 | 72 |
| 8109f1d3407c466a89146c977ecff78f | incomplete | 53.840 | 6 | 1 | 20,638 | 51 |
| c71ade10bb7a423fa0c141a3cb3ac470 | complete | 35.421 | 11 | 7 | 41,345 | 96 |

Final targeted run: session bf23e27e0b704114b3ea4107d47f3766, 35,377 input / 5,968 output tokens, 96 contiguous events, 6 artifacts, 12 event and 2 artifact redactions, zero omissions. All seven tools requested/admitted/dispatched/returned/accepted; each optional tool called once. get_run_status event 13, coverage 28, architect 36, schedule 51, validation tool 62, planner 71, Critic 86. Validated candidate and approval alias match; final structural/native gates 92/93 passed. 30/30h (27 mandatory, 3 optional), zero reserve, critical path T1→T2→T4→T6, 20h ideal parallel duration; no RAG or scope reduction. Original Markdown and final artifact match. Detailed preceding defects and fixes in PHASE_01_AUDIT.

## Current assurance and limits

Accepted baseline PR #78 merged at 79f760f91dd2f8238125bbe097e01e5b3a5928fd; main CI [48336178454](https://github.com/Aliz-f/planforge/actions/runs/48336178454) passed. Use final audit PR #80 for newer test count and source. No provider calls by assistant; campus tests were user-run. Export files were read offline; exact local HEAD, exit status and separate disconnected DB replay not independently observed. Offline CLI replay covered by tests. No claim of implementation security, guaranteed semantic fidelity, independently trained Critic, measured cost, or reliability percentage. Live forced faults/recovery and scope reduction, broad semantic comparison, integrated RAG/MCP/UI/Docker, and #3 normal smoke remain Phase 06 work as applicable. Never manufacture evidence or commit raw private journals.

## Phase 02.1 standalone retrieval acceptance

PR #81 merged at ea3d1cf863d227255d17d48cb029fa1dab9143b1; exact source tip 774da40ccce9df0240a446a43b045582d9f56a39 is retained and is the second merge parent. Final PR CI [48362315486](https://github.com/Aliz-f/planforge/actions/runs/48362315486) and post-merge main CI [48362580129](https://github.com/Aliz-f/planforge/actions/runs/48362580129) passed 328 tests (310 baseline + 18 new retrieval methods), locked Python 3.12, compilation, SDK imports and unchanged lock. Issue #6 closed. No local authenticated clone or campus execution; human corpus review and semantic evaluation remain pending. Native tool integration, observed source membership and journal capture remain #7.
