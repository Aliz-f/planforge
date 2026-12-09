# Phase 04 — Interactive PlanForge workspace and execution inspector

**Approved target, not implemented.** Business-style local dashboard inspired by the earlier assignment's Activity/Feedback/Logs/Metrics layout, built from scratch (no copied assignment code). Use Streamlit as the existing selected UI technology, shared Python run manager, journal and project repository. No separate frontend/backend service or multi-user hosting. UI shell can be designed earlier, but integrated acceptance depends on Phase 01.7, RAG and MCP.

| Work item | Owner (proposed) | Acceptance |
|---|---|---|
| 04.1 [#11](https://github.com/Aliz-f/planforge/issues/11) | B/A | App shell, controls, clarification/cancel/retry, truthful run status and final result |
| 04.2 [#55](https://github.com/Aliz-f/planforge/issues/55) | B/A | Real-time activity, agent graph, conversation/tool inspector, metrics, replay |
| 04.3 [#56](https://github.com/Aliz-f/planforge/issues/56) | B/C | Project and plan workspace, run history, compare, save/continue, exports and history controls |

## Screen design

- Sidebar: Projects (create/select/load), runs/history, settings, documentation/help. Show current project revision and selected run. Local-only, no passwords or API key entry; provider status safe and masked.
- Main header: PlanForge, current project/run ID, state, elapsed time, capacity and remaining budget, Start/Cancel/Retry actions. Form: goal, requirements/constraints, capacity, interactive clarification, Critic mode, permitted settings profile, detailed/metadata-only capture choice. Explicit save authorization separate from Start. Disable conflicting actions while active; user cancellation and queued/failed states visible.
- Overview: actual workflow graph of supervisor/architect/planner/optional Critic with native tool nodes as observed; live statuses, elapsed time, actual calls, progress events (no invented percent). RAG and MCP nodes only when used. Summary cards for effort, capacity, run status, usage, error count, actual review verdict.
- Activity: chronological timeline, nested spans, timestamps, actual statuses, agent/tool filters, search; expand individual events. Show blocked/skipped vs executed; live updates by seq, no duplicate events on rerun.
- Conversations & Tools: readable role-to-role/system/user/assistant/tool messages, expandable JSON arguments, visible results before/after safe application envelope, validation errors and budget feedback. Inspect accepted/rejected artifacts, revisions and before/after differences; explicit redaction/truncation and unavailable markers. Never show private model reasoning or credentials.
- Feedback & revisions: actual architecture/planner/critic artifacts, major/minor findings, revise/approve and correction feedback, candidate association; show review not requested or unavailable correctly. Human clarification question form and answer history. No manual orchestration required.
- Plan: requirements/priorities/coverage matrix, assumptions and decisions, selected architecture and alternatives, attributed sources, task table and dependency DAG/Gantt/critical path, deferrals and scope optimization, risk register, accepted Critic review. Incomplete runs show reason and rejected draft inspector only; never render rejected artifacts as accepted plan.
- Metrics: wall duration, actual per-agent/tool spans, model turns and observable provider attempts, success/failure/blocked counts, revisions, validation attempts, token usage when provided (null = unavailable), capture completeness and budget consumption; aggregate histories and comparisons based on stored actual runs, no double count or invented cost.
- Run history: persistent list with status/date/project/mode filters, open and replay after restart, linked retry and clarification session, compare two runs (plan/task/requirement diffs and measured metrics). Project revisions and explicit save/load/continue use real MCP integration and trusted selected-project authorization; show optimistic conflicts with reload/retry choice, no automatic overwrite.
- Export: existing Markdown and JSON plan plus redacted journal JSON/JSONL and summary, explicit download action; confirm before deleting run history or changing retention. Do not export secrets; warn of remaining project text. Keep project deletion out of existing MCP scope. No automatic external writes.

## Implementation boundary

app.py and optional planforge/ui/ views use only shared run manager, journal query service and scoped project operations. Streamlit reruns must not start duplicate jobs: stable submission ID, process-local worker and atomic run registry; bounded queue, explicit start/cancel, poll by cursor with supported Streamlit APIs, safe session state, no background promise outside current process. SQLite journal remains source of truth for replay. If app restarts, mark interrupted and permit explicitly linked new run, not automatic resume. No agent construction in view layer; no model-supplied settings, raw HTML unsafe mode, arbitrary paths or UI shell commands. Bind localhost; trusted local user only, no production authentication or SLA claims.

## Acceptance and tests

Use Streamlit AppTest or validated equivalent, synthetic gateway and journal fixtures, plus actual campus run. Test start/status/cancel, waiting for clarification and answer, duplicate submit, full event replay, filters/expansion, malformed/unsafe text redaction, missing metrics, rejected vs accepted artifacts, JSON/Markdown/journal exports, selected project save and conflict, restart persistence, responsive readable layout and keyboard access. Demonstrate real four-agent execution with live events, not precomputed timeline, then reopen same run offline. Phase 05 mounts both databases; Phase 06 evaluates reliability and semantic quality. Keep UI functional with clear errors when provider or optional services unavailable.

### Shared manager integration (ADR-041)
Use RunManager and RunOptions from planforge/run_manager.py; one process-local owner asyncio loop per local journal workspace, commands marshalled to that loop, stable app-generated submission IDs across reruns, status/read-only cursor polling, answer exact current questions and explicit retry with resupplied input. Never create a manager per Streamlit rerun or call low-level run_plan in UI. Session status lives in managed_status/control, separate from terminal provider turn. Read-only replay after restart, no automatic resumed execution. PR #68 implementation; UI itself remains planned.

## Current execution contract for future UI (ADR-045)
Consume shared RunManager and redacted journal; do not implement a separate recovery engine or acceptance. Display native agent_errors (SDK execution failures), tool_error and specialist_artifact_rejections (rejected raw specialist artifacts) separately; metric absent in older journals is unavailable, not zero. Show current result/validation vs historical rejected attempts and follow linked recovery IDs. Six native tools default/seven with Critic; actual optional usage may be zero. Show computed effort reserve, not a model's asserted percentage. Phase 04 remains planned.
