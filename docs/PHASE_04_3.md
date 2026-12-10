# Phase 04.3 — Project workspace, history and plan management

Issue #56 / PR #101, branch feat/p04-03-project-workspace. Base main 924dfa5e4f7a83109bc6a6bd68bf277529313ab3; #100 integrated, 459 exact PR/main tests. Owner requested all Phase 04 implementation before local acceptance. #55 and #56 remain open for consolidated local verification.

## Implemented

- Projects: explicit trusted create (capture policy enforced), existing-only current/historical revision reads, immutable revision comparison by ID and exact visible fields, continue current revision in Planner. Revision zero empty; no rollback or arbitrary edits.
- Planner: structured requirements coverage, architecture, tasks, dependency DAG, ideal parallel Gantt and critical path, risk/Critic, sources/decisions, exact live Markdown/JSON exports. Saved revision uses deterministic schedule and clearly unavailable risk/review; linked run if retained. Distinguish effort vs ideal parallel time.
- Save: only a live exact accepted selected-project result receives an eligibility hint; explicit per-run checkbox and button; existing trusted actual MCP operation rechecks receipt, idle, consent, expected revision, one-shot attempt. Show operation status, revision and separate linked journal ID; conflicts require fresh replan, no overwrite or retry of uncertain writes. No permission after restart.
- History: most recent 100 retained runs, filters by state/project/mode/UTC date, open exact inspector, terminal metric and redacted plan comparison, recorded plan exports only when complete visible artifact. Explicit terminal journal JSON, lossless typed JSONL and run summary downloads in inspector.
- Retention: display existing policy/health, explicitly apply policy or delete exact terminal record with typed ID confirmation, idle guard and existing store protections. No project revision deletion, retention setting mutation, automatic overwrite, arbitrary file paths or new dependency.
- Navigation uses deferred full-rerun state updates, one pending command future. Existing shared run manager, selected-project read and consent boundaries unchanged.

## Verification

New offline regression tests exercise actual local MCP create/save, declined consent, immutable revision 1 → 2 after restart, exact conflict and no replay, idle and confirmation guard, structured diff/exports and actual browser consent/creation/navigation through Streamlit AppTest and synthetic native gateway. Exact CI required before integration. Actual campus UI acceptance deferred to combined local procedure. No new provider invocation by assistant, no access to actual user databases; no new model, dependency or schema. JSONL and summary added alongside the existing journal JSON export. Existing bounded history (latest 100) and additive-only continuation; no project deletion or arbitrary change of historical records.

See docs/LOCAL_VALIDATION.md consolidated Phase 04 procedure; no Phase 05 start until owner acceptance or explicit decision documenting remaining checks.

Initial code CI 48533246354 ran 463 tests; 462 passed, including all three native/MCP workspace tests. One AppTest used a positional radio selector after the Inspector view was also present; fixed to target Navigation by label. The first run did not establish browser test success. Exact corrected CI required.

## Integration

PR #101 standard merge 8f60b0ab595ab52000fa3e92d48adb193ab40a80, source a3971bcd1b107482a8958dea3b9aa63dc8ef6890 retained. Exact PR CI 48533905346 passed 463 tests in 67.463s. Main CI 48534278164 ran 463 and failed one UI AppTest: navigation was asserted before save command completion settled, despite actual revision committed. All native persistence regressions passed. #102/PR #103 adds an explicit wait for the committed operation notice and comparison panel, plus owner-requested visual enhancement. Do not mark the original main CI successful. #55/#56 actual local acceptance remains pending.
