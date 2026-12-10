# Phase 03.3 — Supervisor memory integration (#10)

Status: implementation in progress; no acceptance claim. Branch from accepted documentation merge 36948144b829453803c881ffe0a0367518f043f7. Owner Alireza; dependencies #54 and #9 accepted. Preserve ADR-039/041/042/050/053/054 and the existing default one-shot path.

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
