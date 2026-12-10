# Phase 04.2 — Live execution inspector and retained replay

Issue #55 / draft PR #100; branch feat/p04-02-execution-inspector. Base main 98898191e493931cf8c31a302ae2fb557facb85a, accepted #11 PR #99, 451 tests in merged-main CI 48528793079. Manual post-fix elapsed, resize and keyboard checks carried into this phase, not independently verified.

## Implementation (ADR-059)

- Bounded journal cursor query: one SQLite read transaction for run/control, up to 100 events, associated artifacts, cursor and more flag. No schema migration. Missing run returns None. Existing export shape unchanged.
- Single owner Workspace inspection/journal_runs/journal_export commands are read-only, guard configured credential, export terminal records only. One per-browser selected run cache; up to four cursor pages per refresh, ordered/deduplicated, clear on expiry.
- Inline live inspector with existing Planner controls; standalone Execution inspector opens exact retained IDs (including CLI runs and predecessors) without replaying execution. All activity and graph nodes derived from stored agent/tool span starts/ends and actual parent links, no mock data. Missing ends and blocked calls shown truthfully.
- Nine sections: Overview, Activity, Conversations, Tools, Feedback & revisions, RAG evidence, Metrics, Recorded result, Export. Search/filter by actor/kind/status/text; paginated expandable safe JSON/text; artifact diff for same kind visible non-omitted snapshots; explicit redaction/omission flags; recorded citations and actual retrieval results. No hidden reasoning recovery. No accepted plan reconstruction or save grant.
- Metrics: final recorded summary authoritative; observed live request/response counts, latest reported tool charge, usage coverage and subtotals; missing data unavailable, not zero. Exact live charged model turns and remaining budget not inferred; final recorded charges and limits shown when available. Run state/control separate. No fake percentage or cost.
- Historical recorded plan result is the actual summary-linked artifact, inert Markdown/text and JSON; only labelled complete if durable completed state, accepted artifact, complete result, valid and no artifact omissions. Diagnostic only, never live acceptance.
- Explicit terminal redacted journal JSON download. Privacy warning; no server-side path writes. JSONL and plan/project exports remain later work.
- No new dependencies, lock changes, environment variables, model/agent/runtime budgets or save authority. No provider call from assistant.

## Verification

New offline tests cover cursor batching, atomic artifact association, deduplication/expiry, observed graph and blocked/open spans, filtering, missing/partial metrics, metadata and redaction, same-kind diffs, actual native four-agent loopback and exact replay/export after worker restart without new transport, live cursor read and active export rejection. Streamlit AppTest covers retained-run navigation, activity search, artifact diff, unavailable metrics, download preparation and incremental live events. Exact PR CI and actual owner browser acceptance pending; see LOCAL_VALIDATION.md. Tests use synthetic fixtures/temporary DB only.

Manual: offline replay of existing #11 journal, compare exported JSON, verify exact prior timing and accessibility; one new actual Lehmus execution with observed live updates and final replay. No requirement to re-save projects. Full project workspace/history comparison, consent-bound create/save and plan exports remain #56.

## Integration

Owner requested consolidated local acceptance after Phase 04.3. Exact final head 83bf989b2885877ffc624ed00dc001630fa8130b CI 48530336138 passed 459 tests in 72.764s; PR #100 standard merge 924dfa5e4f7a83109bc6a6bd68bf277529313ab3, exact source second parent retained, main CI 48532114269 passed. #55 remains open until actual combined browser acceptance; no fresh provider call or manual timing/layout/accessibility claim. #56 starts from this merged main.
