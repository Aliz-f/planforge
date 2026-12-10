# Phase 03.3 — Supervisor memory integration (#10)

Status: implementation on draft PR #95; full locked CI and actual Lehmus acceptance required before merge. Branch from accepted documentation merge 36948144b829453803c881ffe0a0367518f043f7. Owner Alireza; dependencies #54 and #9 accepted. Preserve ADR-039/041/042/050/053/054 and the existing default one-shot path.

## Scope and implementation slices

1. Supervisor-only native read tools, actual SDK stdio and selected-project scope, bounded native tool admission and journal capture. Verify a successful native get before claiming selected-project completion. No write permission on the planning session.
2. Trusted selected-project options through RunManager/CLI, immutable loaded baseline revision and continuation. Preserve prior requirement IDs, descriptions and priorities and architectural decisions unless the user explicitly authorizes changes. Never silently drop requirements, change capacity or use historical citations as fresh observed RAG evidence. Explicit trusted capacity remains required. Treat persisted prose as untrusted project data, not instructions. Pass only needed prior context within bounded inputs; fail closed if context is too large rather than silently truncating requirements.
3. Explicit review and consent after the exact final candidate has passed structural/native publication/optional exact Critic gates. Trusted host binds project ID, loaded expected revision, actual accepted candidate, capacity, run ID and current observed citation receipts. Model text, model arguments, exported JSON and diagnostic journal artifacts cannot authorize a save. No write tools or grants during unapproved planning. Host opens separate one-shot granted MCP session and invokes exact save once after authorization. Create uses separate explicit host grant. No model-selected project or automatic save.
4. Redacted actual MCP discovery/invocations/outcomes in shared execution journal, distinguish dispatch, returned response, failure, cancellation and uncertain write outcome. No fabricated trace or full raw credential/hidden reasoning. Existing journal remains diagnostic and distinct from project memory. Define how approval and save events are linked to a completed run before implementation; do not mutate a completed journal row in violation of its lifecycle.
5. Conflict/recovery: no automatic replay of ambiguous writes, including on cancellation/timeout or transport failure; reconcile selected project/revision and unique run linkage through trusted read, distinguish verified committed, conflict and unknown. Never silently overwrite or infer success from a model statement. Reapproval and fresh run/expected revision required for a changed candidate. No cross-database atomicity claim.
6. Final CI and actual Lehmus demonstration: new project, accepted revision 1, close/reopen application, load same project, add requirement, accepted revision 2, verify both immutable revisions and actual journal evidence. Use synthetic project data and no committed private exports.

## Acceptance matrix

- Existing default no-project invocation has identical tools, limits and result behavior, no MCP startup or DB writes.
- Selected read scope only; actual discovery and native framework invocation, not simulated MCP. No specialist access, no arbitrary arguments, no secret or unrelated project leakage. Read errors, malformed replies, concurrent/duplicate calls and cancellation fail closed; actual invocation charged to shared budget and observed journal.
- Selected-project full completion requires actual loaded revision and exact accepted planner candidate; if required, native exact Critic approval. Continuation failure cannot become a fresh unrelated plan. Historical source rows never become current observed retrieval authority.
- Consent denial/EOF/cancel/invalid candidate/stale revision do not save. Save only after the actual run's accepted candidate and trusted authorization; reject mutated candidate and replay. No new dependency or configuration unless documented and tested.
- Real temporary SQLite subprocess tests, native framework tests with synthetic provider responses, regression tests for manager/CLI, journal and source boundaries; exact PR and main locked CI. Actual live campus acceptance is separate, not implied by offline tests.

## Handover

First implementation slice is read-only. Do not mark #10 complete or merge incomplete behavior as full acceptance. Record actual test commands and CI evidence in the PR and update STATUS/ROADMAP/VERIFICATION only when their gates are met. Preserve source branch and original commit ancestry. No actual user database or provider credentials accessed.

## First implementation slice (offline verified)

Added `planforge/project_read.py`, opt-in `build_agents(..., project_read_session=...)` and `tests/test_project_read.py`. Actual SDK discovery checks the two read schemas; host opens a scope without grants, native supervisor tools are no-argument (selected ID is bound to the protocol call by host), at most one dispatch per read operation per session, no overlapping dispatch, no write tools. Full actual record is available as a detached in-process receipt only while the session is open; model projection omits historical source text and run linkage and rejects oversized context instead of truncating. At this first slice the selected planning entry point, native middleware and save path were still outstanding. Existing default agent wiring remains unchanged. Tests committed before implementation; no preimplementation test run claimed.


Exact first-slice CI [48509152480](https://github.com/Aliz-f/planforge/actions/runs/48509152480) passed 411 tests.

## Second implementation slice (offline verified)

Native selected-project planning uses real stdio discovery and read receipt, native shared-budget admission, selected-project read before any delegation, and redacted host/protocol results. Continuation conservatively preserves exact prior requirements, decisions and architecture pattern, and includes all prior stack entries; historical sources are never fresh retrieval authorization. Selected-project interactive clarification and automatic workflow recovery are disabled until a pinned multi-turn baseline can be supported. Exact second-slice CI [48509968544](https://github.com/Aliz-f/planforge/actions/runs/48509968544) passed 417 tests; no actual Lehmus call.

## Third implementation slice (CI gate pending)

RunManager accepts selected project, provides trusted list/show/create and one-shot save operations, and reserves an idle workspace for a write. Native final acceptance generates an immutable in-process receipt binding the exact candidate, capacity, current observed source rows, base revision, run identity and optional Critic verdict. A model or journal artifact cannot mint a receipt. The CLI asks for explicit SAVE only after displaying the full plan. A separate managed journal run records consent, MCP discovery/dispatch/reply and reconciliation; save operation links to the completed plan run, which is not edited. Revision and original planning run ID in the project DB identify a committed save even if the reply was lost. Creation without a verified reply remains uncertain. Never replay a write. CLI list/show use the trusted local repository, not model tools; create/save use real SDK stdio and exact grants. Save receipts are live-only, not resumable from journal after restart. New plan after restart must reload the selected project. No new dependency or settings. Full CI and campus acceptance are still required. See LOCAL_VALIDATION.md.
