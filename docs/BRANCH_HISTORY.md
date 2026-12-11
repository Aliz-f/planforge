# History-preserving Git maintenance

Use scoped PRs with passing exact CI, standard merge commits and retained source branches. Never squash, rebase or rewrite published history as a substitute for integration. Main must remain reachable from the accepted branch tip; verify both merge parents, tree equality and retained source. Automatic branch deletion is disabled.

The [historical integrated-ref inventory](integrated-branches.tsv) contains the original exact branch names, PR numbers, tips and merge IDs from the reviewed earlier cleanup. The names and SHAs are historical facts, not naming conventions for new work. The script only works on that bounded inventory and checks origin, exact current tips, full history, merge ancestry and original parents. It refuses unknown, changed or unmerged branches; already absent refs are skipped. It never edits local branches or working files.

~~~bash
uv run --locked --offline python -m scripts.prune_integrated_branches
~~~

This is a dry run. Apply deletion only with separately explicit owner authorization after reviewing the result. No automatic deletion or cleanup is part of documentation reorganization. Original decision records remain in the [historical archive](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs).
