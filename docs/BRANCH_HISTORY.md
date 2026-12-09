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
