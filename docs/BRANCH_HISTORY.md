# Phase 01 branch history and cleanup

Owner requested a clean repository after Phase 01 acceptance on 2026-12-09.
ADR-047 permits explicit cleanup of fully integrated historical refs, superseding
only ADR-015's indefinite ref-retention rule. Merge commits, original commit SHAs,
PR records and actual evidence remain permanent. Automatic deletion stays disabled;
never delete main, protected branches, open work, unknown refs or changed tips.

Baseline [79f760f9](https://github.com/Aliz-f/planforge/commit/79f760f91dd2f8238125bbe097e01e5b3a5928fd): all 44 non-main branches (18 docs, 16 feat, 9 fix, 1 test) were matched to their merged PR, exact second merge parent and reachable SHA in main's 157-commit history. See [manifest](PHASE_01_BRANCH_HISTORY.tsv), including full tips and merge IDs. No unmerged or protected historical branches found. This records the state **before** cleanup, not a deletion claim. New audit branch and any later teammate work are excluded.

## Explicit operator cleanup

From an authenticated, full local clone, pull latest main and run:

```bash
git switch main
git pull --ff-only origin main
uv run --locked --offline python -m scripts.prune_integrated_branches
# After inspecting the dry-run list:
uv run --locked --offline python -m scripts.prune_integrated_branches --apply
git branch -r
```

The operator utility fetches only Git refs, verifies the expected GitHub origin
(fetch and push), exact current remote tips, baseline/main ancestry and original
merge parents. It refuses the whole operation on any changed recorded ref or
failed check; already absent refs are skipped. The atomic deletion push uses
an explicit expected-SHA lease for each ref, not a force push of commits. It
then verifies all selected refs are absent. Local branches and working files
are not deleted. A failure is not a successful cleanup; check GitHub before
recording deletion. No raw journals or credentials are committed. The connected
GitHub tools expose no remote-ref deletion operation; direct git network access
from the assistant's environment failed DNS. Run the operator command locally.

To recover an old branch if useful: `git branch <name> <tip-from-manifest>`.
The old tip is reachable from main regardless of whether its branch exists.
Historical PR/CI links and the archived evidence remain available.

## Phase 02 retained integration refs

| Source branch | Exact retained tip | Merge commit / PR |
|---|---|---|
| feat/p02-01-knowledge-retriever | 774da40ccce9df0240a446a43b045582d9f56a39 | ea3d1cf863d227255d17d48cb029fa1dab9143b1 / #81 |
| docs/p02-01-acceptance | 409d7b16dd3fcdae4f25e6a90643d7f9c5651263 | c72b8dd2694434f6d743d09ee7b6dc24e214ce32 / #82 |
| feat/p02-02-native-rag | 6567ef9f9026ca94504c1094545de41b7c219a12 | 01c3e78e9b9feda78863c052b0c4438e0e4df73f / #83 |

#83 verified exact second parent, retained remote source and green main CI 48368561400. No new cleanup authorized or executed.

Phase 02.3 source `feat/p02-03-document-corpus` retained at `41d9a46bff4eec4f6db67c5d72528f102f2febdb`, exact second parent of `0c711f56067002ab9bf2946f2f6bcade15619687` (#86); main CI 48389911399 passed 357 tests. No branch deletion.

- #84: docs/p02-02-acceptance retained source `7cdb25f02e93209f070bc154232bba533c0dbc9c`, merged `8ea92d0b261f3c704642a3e09a790b178a6a29ff`; main CI 48380070117 passed.
- #87: docs/p02-03-acceptance retained source `270f8fec3b2fa528447897fd442c115290e27858`, exact second parent of `edaf65784c5cc0c0eeec20d922fc26462ab0293e`; exact PR CI 48390375777 and main CI 48393917490 passed. No source deletion.

## Pre-Phase 03 audit retained integration
Final audit acceptance: source `fix/pre-p03-consistency` at `b946de3b6ccd3a053fcd4561dd478e644acfbdb6`, standard merge `79b07a3ccc48304b2a6277fd685da57729da7fa4` (#89), exact second parent and retained remote source verified. Initial CI 48395895277: 367 tests, one fixture error; fixed duplicate synthetic ID and added redirected-root alternate-path test. [Exact final PR CI](https://github.com/Aliz-f/planforge/actions/runs/48396246214) 368 tests in 23.769s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48396492417) 368 tests in 23.638s; locked Python 3.12, compilation, SDK imports and unchanged lock passed. 35 changed files, 11 added tests. #88 closed. No Phase 03 implementation or new provider call; full import and historical metrics unchanged. Actual prompt effectiveness and semantic correctness remain #13 evaluation. Direct git DNS unavailable; no exhaustive security or formal verification claim.

## Phase 03.1 retained source
## Phase 03.1 acceptance — 2026-12-10

#8 closed after standard merge `140e27050af22f390f87d89fbcc515f0ce11f234` (#91). Source `feat/p03-01-project-repository` at `11cf9483a2a600a6abee065db526265a9ee6dd77`, exact second parent and retained remote branch verified. [Final PR CI](https://github.com/Aliz-f/planforge/actions/runs/48504842034) passed 395 tests in 29.591s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48505065093) passed 395 in 30.932s, locked Python 3.12, compile/SDK/unchanged lock checks. 27 new tests, 17 changed files, no dependencies. Initial CI 48504279628 ran 392 tests with one escaped-name credential guard failure; intermediate 48504486410 ran 394 with credential and subprocess comparison failures; 48504615571 ran 395 with only subprocess shallow-copy fixture error. Corrected decoded-string credential checks and detached fixture decisions list; exact final CI passes. Actual separate Python process reopens a temporary SQLite DB, saves revision 2 and parent verifies unchanged revision 1. Competing writers, rollback, busy, duplicate run, schema/path, journal separation, source membership and escaped credential tests passed. Trusted application-only structural acceptance, not independent proof of native acceptance/consent. No actual user DB or live provider call, no journal/agent/CLI/MCP runtime integration. Immutable revision history, historical exact citations and unique run linkage are documented design decisions. No auto-pruning, cryptographic tamper guarantee or generalized secret detector. #9 actual MCP stdio next; #10 owns selected-project native save/load authorization and continuation.

## Phase 03.2 acceptance — 2026-12-10

#9 closed after standard merge `d04fada348d19b20315c0a4a2cacabbc999dd3cc` (#93). Source `feat/p03-02-mcp-stdio` at `7b5a64074b0d9a80b60d52726dda69155a6380fc`, exact second parent and retained remote branch verified. [Final PR CI](https://github.com/Aliz-f/planforge/actions/runs/48507062553) passed 407 tests in 28.804s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48507298131) passed 407 in 41.107s; locked Python 3.12, compile/SDK/unchanged lock checks. 12 new tests, 16 changed files, zero dependency changes. Initial CI 48506756315 ran 405 tests, nine new cases passed and one lifecycle error: SDK AnyIO task-group exit wrapped caller exception. Fixed ordinary cleanup before re-raising caller exception, added invalid scope file and path/unobserved-evidence tests; final exact CI passed. Real SDK 2.3.0 stdio subprocess discovery/invocation; four tools, selected-only read, exact one-shot host write grants, independent raw SDK scope/alteration denial, authorized create/save, restart, duplicate run/revision conflict, no provider key or unrelated parent environment, private scope cleanup and structured errors verified. Scope is trusted local same-user boundary, not OS sandbox; interrupted parent can leave private scope file; caller cancellation follows SDK path and is not independently exhaustively tested. No actual user DB or live provider call, no agent/CLI/journal changes. #10 must establish consent, exact native accepted candidate, current capacity and observed source receipts, journal linkage, managed cancellation/ambiguous-write reconciliation, and actual continuation. No live acceptance claim for agent memory yet.

## Phase 03.3 acceptance — 2026-12-10

#10 closed; [PR #95](https://github.com/Aliz-f/planforge/pull/95) standard merge `dcf519149d5acd2c2a43bacaa6fc16cf08bcc8a5`, exact second parent and retained remote source `feat/p03-03-supervisor-memory` at `f50eb67b9c43a65629565d5420ace00a05e58ff8`. [Exact PR CI](https://github.com/Aliz-f/planforge/actions/runs/48515508375) 428 tests in 75.316s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48517233877) 428 tests in 71.398s; locked Python 3.12, compilation, SDK imports and unchanged lock verified. 21 added tests since 407-test Phase 03.2 baseline; zero dependency changes.

Owner-run actual Lehmus CLI: initial sample incomplete (missing approval of revised digest), no save; second run 451984b60d654bb597b7e1dfd3ebc1ce complete, revision 1 committed via 30834e63cb494bacbfea58cc8d5bbe2d; third 24381eb2015649ad8357c5d9ad4206b9 incomplete (prior baseline preservation), no save. ADR-056 repaired specialist baseline handoff, early gates and bounded current-digest review. Fourth 898fde2e2f8040a7aa4f1e6c33a2306e complete, actual MCP read revision 1, all specialists got exact baseline projection, 37.847s, 9 model turns, 50,180 tokens, 5/5 native tools, zero errors/blocked/retries, exact Critic approval. Preserved original requirement, four decisions, eight tasks/estimates, pattern and full stack; added mandatory R2 status management and five tasks, total 60h. Actual save 0244eab1d2414ac09d2b18d59315e66e committed revision 2 from expected revision 1. Detailed save journal: 12 contiguous events, explicit approved consent (4), discovery (5–6), exact six candidate fields (7), single admitted dispatch (8), native response (9) and application envelope (10) both exactly matching revision 2, committed outcome (11), completed run (12), no redactions/omissions. Planning journal 83 contiguous events, 12 event redactions, 0 omissions; exact publication/review association verified. Original vs final post-save revision 1 exports equal in every field, including timestamp/run linkage; canonical SHA256 7e441510eebd103d3e32b88cb49338caaecb28b5d966ec7578d16aa86611ad0c. Owner supplied matching local HEAD. No raw exports committed, no assistant provider call or direct DB access; exact shell exit codes not independently supplied. No fresh RAG citation in this live case, zero contingency (minor Critic finding), no statistical reliability or implementation correctness proof. Combined current-RAG/Critic/metadata policy and recovery/replay denials covered offline. Selected-project continuation additive only; no selected-project interactive clarification/automatic recovery; no cross-DB atomic transaction or OS sandbox claim. Phase 04 #11 next, then #55/#56; broader evaluation #13 remains open.

## Phase 03 documentation integration

PR #96 merged with standard merge `9abdf15def827160d7c7c6fb0feee3d033ba835b`; second parent `4f26bedddb78e289e2c026339100ddbefcf2e1a2` and remote `docs/p03-03-acceptance` retained. PR CI 48518003116 and main CI 48518429217 passed 428 tests. No branch deletion. Pre-UI audit #97 is separate; see PR #98 and PRE_PHASE_04_AUDIT.md for evidence.

## Phase 04.1 integration

PR #99 standard merge 98898191e493931cf8c31a302ae2fb557facb85a; exact retained source feat/p04-01-streamlit-shell at aa20bfeef988b90f3fd558a027cd48b378b38979 is the second parent. PR CI 48527219526 and main CI 48528793079 passed 451 tests. #11 closed. No branch deletion. Phase 04.2 #55 starts on feat/p04-02-execution-inspector from that exact main.

## Phase 04.2 integration

PR #100 standard merge 924dfa5e4f7a83109bc6a6bd68bf277529313ab3; exact retained source feat/p04-02-execution-inspector at 83bf989b2885877ffc624ed00dc001630fa8130b is the second parent. PR CI 48530336138 and main CI 48532114269 passed 459 tests. #55 remains open for combined owner browser acceptance. Phase 04.3 starts from this exact main; no source branch deleted.

## Phase 04 replacement preparation
PR #101 merge 8f60b0ab595ab52000fa3e92d48adb193ab40a80, source second parent a3971bcd1b107482a8958dea3b9aa63dc8ef6890. Exact PR CI 463 passed; main CI 48534278164 failed one UI test. Draft #103 branch feat/p04-frontend-quality at 476abd5da3cd30ecabe70952cb8316f9bfe16ecc passed 472 tests (48554564438) but presentation superseded by approved Figma redesign; not merged. Preserve original branch and commits, no deletion or rewrite. New #104 branch feat/p04-web-foundation from exact main, independent small readiness correction and shared boundary extraction. Integration evidence recorded in PR when available.

WEB.0 accepted via PR #105 standard merge `f95d7021657de5fd973c1239c15b82a6d968a61b`; retained exact source `f7af5a0f4bd4b6a8c2562ca182ee491b05f01b00` is second parent and tree identical (`6af9c0d66a850ff10ee6f01fea91a4b52aa33292`). [PR CI](https://github.com/Aliz-f/planforge/actions/runs/48560857608) 465 tests in 84.134s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48562510492) 465 tests in 89.048s, compilation, SDK and unchanged lock passed. No live/browser claim.

## Phase 04 WEB.1 API acceptance
WEB.1 accepted via [PR #106](https://github.com/Aliz-f/planforge/pull/106) standard merge `003925e08af62d8cd36e80f1a5bde3f8ae343612`; source `83caa1bcbd00d4b6834a2c3f837c4a1af3abd1ca` retained as exact second parent, identical tree `49afad97d2a84f6a2c92ca6228bed5a3d978011a`. [Final PR CI](https://github.com/Aliz-f/planforge/actions/runs/48566495283) passed 472 tests in 88.922s; [main CI](https://github.com/Aliz-f/planforge/actions/runs/48567038515) passed 472 in 81.926s; compilation, SDK imports, locked dependency and generated OpenAPI equality passed. Seven new HTTP tests vs 465-test baseline. Actual Uvicorn local HTTP lost-response reconciliation, native framework/MCP save and restart, clarification/retry/cancel, multi-page exact cursor/export, metadata omission, strict local security. No campus provider, private database or actual browser run. Next WEB.2 React foundation; #104/#55/#56 remain open through WEB.5.

## WEB.4 retained integration — 2026-12-10

WEB.4 accepted on 2026-12-10: [PR #115](https://github.com/Aliz-f/planforge/pull/115) standard merge `e9a1873c94240c01faba212d134a0c0b8987441b`, exact second parent and retained remote source `688ee33d4a35487bb6464ab14137e13533346fa1`, identical tree `2816fd8e2227883e232599416577c2728675fb52`. Exact PR [frontend](https://github.com/Aliz-f/planforge/actions/runs/48599817911) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48599816742), merged-main [frontend](https://github.com/Aliz-f/planforge/actions/runs/48603040757) and [Python](https://github.com/Aliz-f/planforge/actions/runs/48603040525) all passed. Main logs: 47/47 frontend, 478/478 Python in 84.535s, real Chromium Workspace/Execution Studio/native Roadmap, actual MCP save revision 1/restart/additive revision 2/unchanged revision 1. Native agents used a synthetic loopback model gateway, not Lehmus; no real provider or private DB acceptance. #114 closed completed. #104/#55/#56 stay open through WEB.5.

`feat/web4-project-roadmap` retained at the exact source SHA. New #116 branch starts from this accepted merge.


### Final WEB.5 integration — 2026-12-11

WEB.5 accepted on 2026-12-11: [PR #117](https://github.com/Aliz-f/planforge/pull/117) standard merge `4d325bf6300fec4f9344d594090b12a9dd5fb3b5`, exact retained second parent `9c66e273f6e5861c317a61b220163d472fd68aa1`, identical tree `1733f132a0db13cd3027f99763f5521832c40186`. Exact PR [Python 48675733371](https://github.com/Aliz-f/planforge/actions/runs/48675733371), [frontend 48675733047](https://github.com/Aliz-f/planforge/actions/runs/48675733047), [advisories 48675733015](https://github.com/Aliz-f/planforge/actions/runs/48675733015) and merged-main [Python 48676148184](https://github.com/Aliz-f/planforge/actions/runs/48676148184), [frontend 48676148241](https://github.com/Aliz-f/planforge/actions/runs/48676148241), [advisories 48676148247](https://github.com/Aliz-f/planforge/actions/runs/48676148247) all passed: 489 Python (main 80.425s), 67 JS tests, actual Vite/compiled Chromium, native loopback MCP and restart, lock/OpenAPI/import checks. Owner real Lehmus browser R1/R2 and recorded-pair verification, exact consent and save, immutable R1, additive R2, CLI parity, historical authority absent, browser inspection and 15 exports separately verified. Second pre-save helper observation was missed and remains explicitly false. Streamlit retired; 10 packages removed by uv, no retained version changes; 7 obsolete AppTests removed and shared tests retained. #116/#104/#55/#56 closed completed. Source branch `feat/web5-frontend-acceptance` retained unchanged. No private data committed. Phase 05 #12 is next; no Docker implementation yet.
