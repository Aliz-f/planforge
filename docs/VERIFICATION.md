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


## Phase 02.2 native RAG acceptance (2026-12-09)

PR #83 merged at 01c3e78e9b9feda78863c052b0c4438e0e4df73f. Exact source tip 6567ef9f9026ca94504c1094545de41b7c219a12 retained as second merge parent; merge commits only, auto-deletion disabled. Exact PR CI [48366006477](https://github.com/Aliz-f/planforge/actions/runs/48366006477) and main CI [48368561400](https://github.com/Aliz-f/planforge/actions/runs/48368561400) passed the 343-method suite, locked Python 3.12, compilation, SDK imports and unchanged lock. 15 new integration tests beyond 328 baseline. Initial 338-method CI had one metadata test lookup error; corrected without weakening privacy.

User-run campus functional gate: run 39f8c6e6ac3d484a985bf0ef9076940c, COMPLETE, 30/30 estimated hours (27 mandatory, 3 optional), four agents, nine logical model turns and nine HTTP 200 transport attempts, zero errors/retries, auto recovery disabled. 30.399s, 33,298 tokens (28,185 input, 5,113 output), all five native tools dispatched/returned/accepted. Original request specifies Python, authentication, per-user CRUD, input validation and automated tests with notifications optional; Flask MVC architecture and six tasks preserve these. RAG call event 17–20: query "SQLite concurrent writes handling multiple processes web application simple architecture tradeoffs", explicit top_k=5, 3 chunks returned, 2 cited, 15ms runtime/18ms journal. Returned/cited database-sqlite-concurrency (0.39692597709262256) and database-sqlite-fit (0.2208803550384703); returned/uncited database-sqlite-persistence (0.17106428712827337); all from https://www.sqlite.org/whentouse.html. No fake citations; exact cited rows equal native records, including text/source/score. The SQLite fit and write serialization claims are supported by the retrieved summaries.

Offline Python comparisons of both user exports: accepted plan_result artifact exactly equals plan.json, accepted planner candidate equals the final candidate, Critic input has the exact candidate and cited records, accepted review references the same published candidate alias (candidate-91643d53cbf0ba0c33e3f0e3); actual approve. Final structural/native gates events 76–77 OK; 80 contiguous events, 6 artifacts, zero omissions, 14 reference alias substitutions across events/artifacts. The user was instructed to check out exact passing source SHA; actual terminal HEAD/exit-code transcript not supplied, checkout identity not independently established. No raw export committed, no new assistant provider execution, no direct local clone/full suite execution. This is functional acceptance, not independent evidence of semantic accuracy or security. Zero reserve, notification test not explicit, WAL recommendation extends beyond retrieved text, and a historical Phase 01 empty-source sentence remains in supervisor instructions (current native source acceptance and actual live behavior are correct). Follow-up prompt clarity and broader quality/semantic review under #13; no new model call or source/runtime changes in this documentation handover. Human corpus review remains open. Next #8 project repository, #9 MCP server and #10 memory integration, distinct from diagnostic journal.
