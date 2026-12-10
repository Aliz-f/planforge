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
