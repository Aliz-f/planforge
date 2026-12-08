# Phase 01 — Core multi-agent implementation

Purpose: deliver the minimum runnable, genuinely agentic PlanForge core before optional integrations. Target Dec 9–10 (planning target, not official deadline). Owner A; other streams can implement independent offline modules against CONTRACTS.md after coordination. No mandatory teammate review. Every subphase uses a PR with passing CI, standard merge commit and retained branch, plus actual local evidence when relevant.

| Subphase | Issue | Branch | Deliverable | Gate |
|---|---|---|---|---|
| 01.1 | [#16](https://github.com/Aliz-f/planforge/issues/16) | feat/p01-01-schemas | Typed payloads, strict parsing, coverage/effort/DAG/source validation, audit reconciliation | Offline tests and CI |
| 01.2 | [#4](https://github.com/Aliz-f/planforge/issues/4) | feat/p01-02-native-agents | Three native agents, role prompts, tool wiring and extension points | Construction and role/tool tests |
| 01.3 | [#17](https://github.com/Aliz-f/planforge/issues/17) | feat/p01-03-orchestration | Dynamic native delegation, trusted runtime result, deadline, aggregate tool budget, per-specialist revisions, actual trace | Mocked offline end-to-end/negative tests |
| 01.4 | [#5](https://github.com/Aliz-f/planforge/issues/5) | feat/p01-04-cli | Shared CLI, deterministic Markdown, clear exit codes and sample request | Offline CLI/render tests |
| 01.5 | [#18](https://github.com/Aliz-f/planforge/issues/18) | test/p01-05-acceptance | Real provider integration and acceptance evidence | Campus/VPN live run and offline regression |

## 01.1 — implemented and CI-validated
Files: planforge/schemas.py, tests/test_schemas.py, relevant design and status docs. Strict JSON candidate, no model-supplied result fields; explicit trusted capacity; deterministic structural coverage and source membership; no new dependencies. No LLM required. Acceptance: tests for malformed inputs, forged fields, unknown IDs, duplicates, deferrals, missing mappings, cycles, capacity and source IDs. See LOCAL_VALIDATION.md. CI 48061087040 at 9cd38fd1 passed 37 tests (14 schema tests), locked sync, compilation and SDK imports. PR #19 integration is the acceptance gate. On main containing this PR, start 01.2; confirm the merge and retained branch. Integrated status is determined by the issue/PR and branch ancestry, not by an unmerged checklist.

## 01.2 — roles and tools
Supervisor: extracts requirements/assumptions, asks clarifying questions or delegates to architect/planner, proposes candidate. Architect: components mapped to requirements, technology choices, rationale and tradeoffs, no invented source IDs; retrieval extension in Phase 02. Planner: task IDs/dependencies/effort/acceptance criteria, explicit deferrals; native tool computes deterministic validation. Supervisor uses native specialist agent-as-tool wrappers; no raw Python sequence of LLM calls. Separate prompts and responsibilities. Verify API signatures against installed locked SDK before assuming methods.

## 01.3 — run boundary
Implement async run_plan(request, project_id, allow_save, settings, *, capacity_hours=None). Phase 01 new-project only, no saving or lookup. Validate request length and capacity before provider access; if capacity absent, return incomplete with a clarification request. App controls status, project_id, validation and trace; draft accepted only after schema and coverage checks plus observed delegation/validation. Actual tool invocation count is shared across nested calls; count agent-as-tool and validation callbacks, not just prompt directions. Each specialist may be invoked at most 1 + max_revisions; bound retries and total wall time. Trace fixed names, events, status and durations only. If budget/deadline exceeded, controlled incomplete/error, not forged completion. No arbitrary shell/code/network tools, no raw provider errors. Test actual framework construction and mocked callbacks separately from live provider tests. If SDK behavior requires changes, record ADR before changing contracts.

## 01.4 — CLI
Planned command: uv run --locked python -m planforge.cli --request "Build a task manager..." --capacity-hours 30. CLI calls shared run_plan and renders trusted result, no duplicate orchestration. Provide Markdown export, meaningful exit codes and synthetic sample. Without capacity, ask clarification; no fabricated source/trace or persistence. UI later calls same function.

## 01.5 — acceptance
Normal provider smoke from campus/VPN; representative feasible 30h task manager, impossible scope, missing capacity, invalid output/dependencies, tool budget and timeout negative cases (record which tests are offline vs live). For complete plans require observed participation of all three native agents and actual local tool invocation, deterministic validation success, capacity and requirement coverage. Record sanitized output/trace, actual command, runtime environment and limitations. Course requirement matrix cross-referenced to SPECIFICATION. RAG/MCP/UI/Docker are explicitly not part of this core acceptance; later phases validate those independently. Do not claim semantic extraction correctness merely because coverage IDs are valid.

## Handover
Read AGENTS, STATUS, CONTRACTS, DECISIONS and current issue before each task. Update issue/PR with changed files, actual tests, untested paths and next action. Integrate with preserved commit history, verify source tip ancestry and retained remote branch. Update shared status at integration, not in competing parallel branches.
