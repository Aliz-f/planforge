# Product requirements

## Purpose and audience

PlanForge supports a developer or student who needs to turn a software idea into an engineering plan. The user supplies the goal, mandatory and optional work, constraints and available effort. The application returns a structured plan or a truthful explanation of why it could not complete one.

This is a local planning tool, not a software generator, project execution service or multi-user SaaS. Design for one trusted operator; avoid infrastructure unnecessary for that scope.

## Functional requirements

| Area | Expected behavior | Reason / boundary |
|---|---|---|
| Request intake | Accept a bounded request and trusted positive effort capacity | Prevent model-assigned capacity or unlimited input |
| Requirements | Extract priorities, assumptions, explicit mandatory coverage | Keep desired product scope distinct from optional work |
| Agent collaboration | Native Supervisor delegates to separate Architect and Planner | Real agent tool participation, not fixed raw LLM sequence |
| Architecture | Selected pattern, components, mappings, stack and comparison of alternatives | Make decisions explainable and tied to requirements |
| Planning | Tasks, positive hours, dependency graph, acceptance criteria | Actionable work rather than a prose-only plan |
| Retrieval | Local Architect tool and exact observed source membership | Attributable evidence without fabricated references |
| Scoped memory tools | Native selected-project reads; host-authorized creation and save | Limit model access and prevent unsafe writes |
| Outcome | Complete, incomplete, infeasible or error with safe reason | Do not hide uncertainty or failed execution |
| Persistent continuation | Immutable saved revisions, additive planning after restart | Preserve accepted history and permit review |
| Trace | Actual observed agent and tool spans | Inspect real collaboration rather than invented steps |
| Export | Consistent Markdown/JSON, task CSV, separate diagnostic export | Usable planning artifacts without additional authority |
| Safety | Bounded calls, secret redaction, strict schemas and failure handling | Treat external/model content as untrusted |
| Clarification | Opt-in focused questions with bounded rounds | Clarify uncertainty without an endless interview |
| Architecture alternatives | Explain tradeoffs and rejected options | Show why the selected pattern fits the constraints |
| Schedule and scope | Compute critical path, protect mandatory work and prerequisites | Keep effort constraints explicit |
| Risks | Advisory risk register with relevant references | Support human judgment without invented probabilities |
| Critic | Opt-in exact candidate review, revision and revalidation | Detect semantic omissions beyond structural validation |
| Journal | Redacted persisted observable records and actual reported usage | Inspect evidence and distinguish missing usage from zero |
| History and retention | Exact readback, replay and bounded diagnostic retention | Preserve evidence without rerunning agents |
| Managed execution | Single owner, bounded admission, deadline/retry/cancel/restart policy | Prevent duplicate work and unbounded execution |
| Advisory tools | Read-only coverage, schedule and run-status diagnostics | Help agents correct drafts without bypassing validation |
| User interface | Dashboard, execution inspection, roadmap, explicit save/export and comparisons | Make the same backend usable through browser and CLI |

## Non-functional requirements

- **Reproducibility:** Python 3.12 and locked uv dependencies; separate locked frontend build; pinned Docker images.
- **Reliability:** bounded execution; no automatic replay after a started provider response or an ambiguous write. Truthful status even on interruption.
- **Privacy:** credentials stay local, diagnostic payloads are redacted or omitted, no hidden reasoning capture; private archives require review.
- **Maintainability:** modular monolith, documented typed interfaces, deterministic validation and isolated regression tests.
- **Usability:** clear status, explicit consent, read-only history, understandable errors and documented launch options.
- **Security:** trusted local service only, fixed native tool ownership, scoped data access and no arbitrary code or external writes.

## Acceptance and evidence

A complete plan requires actual native specialist participation, exact validated publication and, when requested, exact approving Critic review. A saved revision additionally requires trusted authorization and the current expected revision. Structural validation is not human semantic ground truth. Evaluation includes functional tests, a reproducible retrieval benchmark, historical live evidence and a proposed independent rubric. Current live/human gaps are documented in [evaluation](EVALUATION.md); they are not waived by software integration.

The detailed original requirement matrix and chronological decisions are retained in the [historical engineering snapshot](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs). See [architecture](ARCHITECTURE.md), [contracts](CONTRACTS.md) and [security](SECURITY.md) for the corresponding current design.
