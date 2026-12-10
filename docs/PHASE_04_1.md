# Phase 04.1 — Local Streamlit application shell

Issue #11 / draft PR #99, branch feat/p04-01-streamlit-shell. Base 539511753c1606dc49b2b45744ef39a2136bb52f, 439 exact main tests. Pre-UI audit #97 closed after 48521502363. The approved target is PHASE_04.md. Scope: local shell, request/capacity/options, existing project selection, explicit start/cancel/retry/clarification, truthful run status and safe final result. No detailed event inspector or project create/save/history comparison/export yet.

## Implemented

- app.py and planforge/ui/app.py: wide local Planner and Help & settings, existing-project picker, request form, bounded explicit capacity/capture choices, independent Critic, unselected clarification, actual active/final status, accepted Markdown only, retained-run selection and no automatic restart replay.
- planforge/ui/workspace.py: single module-level process owner, dedicated asyncio thread, shared RunManager; explicit commands marshalled to owner loop; one unresolved command future per browser session, unique submission ID per user action, no resubmit on poll. Independent existing-only project reads; status-only retained runs; never expose raw errors or configured secret. No model or save authority.
- RunManager.inspect_live: detached nonblocking status and live result, follows actual recovery successors, exposes pending settlement and elapsed. Does not change core run or persistence gates.
- planforge/ui/launch.py and .streamlit/config.toml: localhost, trusted existing port setting, telemetry disabled. No network hosting or authentication guarantee.
- Dependency via actual uv resolver in temporary read-only Actions run 48523287556; pinned Streamlit 1.68.0; generated lock and manifest committed in fd728a00143062975f1e00d48ffed050c5072f9e; no existing package versions changed. Temporary workflow removed. Local network access unavailable to assistant.
- tests/test_ui_workspace.py and tests/test_ui_app.py: shared lifecycle/duplicate prevention/metadata/clarification/cancel/retry/close, actual native loopback, AppTest interactions. CI compiles app.py and tests Streamlit imports.

## Acceptance

Exact final PR CI required. Actual owner-run campus UI demonstration and manual layout/keyboard verification required before functional acceptance; use LOCAL_VALIDATION.md. No live provider access by assistant, no UI screenshot or visual acceptance claim yet. Scope boundaries: no replay of historic live result, no automatic save, no selected-project clarification/recovery, no cancellation guarantee at remote provider, no remote access or multi-user guarantee. Closing a tab does not cancel the managed run; reconnect via retained-run selection. The app process owns the journal lease and cannot share it with another CLI manager. Browser tabs share local trust and the bounded queue; restart explicitly to change operator settings. #55 and #56 remain separate.

Initial code CI 48524170666 executed 448 tests, 447 passed including all three AppTest cases; the single new loopback test failed because it incorrectly asserted one Planner model request rather than actual delegated execution plus native validation round-trip. Corrected test uses the real managed transport path with synthetic gateway, exact native Critic approval, observed transport counts and charged model/tool counts. UI final metrics now read the actual runtime_counters and observed request/turn metrics, not invented or misnamed fields. Final CI pending.

Additional regressions cover selected-project native read-only execution (existing record remains unchanged) and a second AppTest session opening a retained run, resupplying fresh input and explicitly retrying without replay. The Streamlit file watcher is disabled to keep the process owner stable; restart after code or operator settings changes.
