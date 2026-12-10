# Pre-Phase 04 repository audit — 2026-12-10

Issue [#97](https://github.com/Aliz-f/planforge/issues/97), [PR #98](https://github.com/Aliz-f/planforge/pull/98). Phase 04 remains unimplemented. This is a bounded repository consistency and runtime-boundary review, not certification or proof of absence of bugs.

## Baseline and scope

Documentation PR #96 merged with standard merge 9abdf15def827160d7c7c6fb0feee3d033ba835b (exact source 4f26bedddb78e289e2c026339100ddbefcf2e1a2 retained); main CI 48518429217 passed 428 tests in 59.385s. Reviewed recursive tracked inventory via GitHub: 133 blobs at first corrected code head, including 31 package modules, six scripts, 33 test modules, 24 docs, six prompts, curated corpus and source manifest/benchmark, workflow/templates, config and lock. Retrieved and scanned file contents across these groups; inspected relevant source flows and tests in depth, including native orchestration, MCP schemas/grants, SQLite stores, managed lifecycle, provider transport, RAG import and safety/validation. Static pattern scans and targeted review do not imply a line-by-line formal review of every file. Existing historical phase evidence is preserved, rather than rewriting the past.

Direct git/DNS access was unavailable in the assistant environment. All repository inspection/commits and CI verification used the authorized GitHub connector. No real user database, .env, private export, campus provider call or new imported-corpus download; no independent vulnerability scan, live fault injection or performance benchmark.

## Findings and corrections

| Boundary | Confirmed defect | Correction |
|---|---|---|
| Journal retention | Parent could be removed during linked child reservation/admission | Protect retained parent during reservation and active child; reject quota conflict; ordinary retention after terminal |
| Journal filesystem | Reopening missing/replaced file could create or address unintended DB; inconsistent redirect check | Reject redirected paths and linked files; verify regular file identity before transactions; existing-only SQLite mode; controlled error |
| Journal identifiers | Caller-supplied IDs could include configured credential outside payload redaction | Validate supplied IDs for credential before persistence |
| Project read | CLI list/show took mutation lease and initialized stores | Independent existing-only, read-only repository; no journal creation; empty list if no project DB |
| Capture policy | Create ignored explicit metadata selection | Shared trusted capture-mode validation; operator metadata cannot upgrade |
| State | Model notice containing timeout phrase could be classified timed out | Application-owned error classification; incomplete notice stays incomplete |
| MCP validation | Discovery and successful record validation were weaker than tool/record contracts | Check expected tool schemas, full record and summary values, operation-specific revision and exact candidate |
| Memory evidence | Supervisor projection could contain historical citation IDs | Remove historical source IDs and rows from model projection; preserve original host record |
| CLI | Unrelated options on nonplanning commands ignored | Reject incompatible flags |
| Docs | Current specification, config, architecture, development, validation, handover and README contained stale/inconsistent status | Reconcile accepted Phase 03 capabilities, clarify pinned transitives, record UI integration boundaries and maintain historical evidence |

Tests-first regression commit 6ef8daefa9947c3b7b410aa1932d9a837b641a63; storage correction f4a0ff2fa130042b68fdc46b6e142018731b4041; runtime correction a9b03bb58700121e7f952442cef9ae332aab71c7. The test-first commit was not independently executed; do not claim observed red state. Exact corrected code CI [48519960340](https://github.com/Aliz-f/planforge/actions/runs/48519960340) passed **439 tests in 77.029s**, including all 11 new tests in test_pre_ui_audit.py and strengthened historical-source assertions in existing project tests; SDK imports, locked sync, compilation and lock integrity passed. Final audit PR head and main verification are separate gates; see PR #98 and issue #97 for actual outcome.

## Limits and next step

No dependency/lock, DB schema migration, model, public candidate schema, agent count, tool budget or UI change. This audit preserves the prior actual Phase 03 live acceptance, but does not claim another provider run after corrections. Filesystem identity protection is local and not a sandbox against concurrent hostile filesystem changes. Retention is bounded; terminal historical link targets can expire. Existing accepted project revisions are not reconstructed from journal data. Model semantic quality, broader fault/load/reliability evaluation, complete provider smoke and deployment remain Phase 06/05 work. Optional selected-project clarification and auto-recovery remain disabled; no automatic replay of ambiguous saves.

After exact-head passing CI and standard merge, verify merged-main CI and retained source ancestry, close #97, then proceed to #11 using the corrected contracts. No UI implementation in this audit.
