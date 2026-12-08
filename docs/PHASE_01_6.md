# Phase 01.6 — Advanced planning capabilities

Approved by user 2026-12-08. Starting baseline: original Phase 01 core integrated in PR #23 at aaede0c1, 92 offline tests and one actual complete 30-hour sample. All five enhancements are required development work; optional invocation does not mean optional implementation. No new framework or unnecessary model calls on the proven default path. Dates in ROADMAP are planning targets; recheck deadline and coordinate with team.

| Subphase | Issue | Branch | Deliverable |
|---|---|---|---|
| 01.6.1 | [#24](https://github.com/Aliz-f/planforge/issues/24) | feat/p01-06-01-clarification | Bounded opt-in interactive requirements clarification |
| 01.6.2 | [#25](https://github.com/Aliz-f/planforge/issues/25) | feat/p01-06-02-alternatives | Architecture alternatives and explicit selection |
| 01.6.3 | [#26](https://github.com/Aliz-f/planforge/issues/26) | feat/p01-06-03-planning-analysis | Critical path, parallel opportunities and scope optimization |
| 01.6.4 | [#27](https://github.com/Aliz-f/planforge/issues/27) | feat/p01-06-04-risks | Concise structured risk register and mitigation |
| 01.6.5 | [#28](https://github.com/Aliz-f/planforge/issues/28) | feat/p01-06-05-critic | Optional independent native Critic with generator–critic review |

## 01.6.1 — integrated, offline and live demonstration passed
Use the existing supervisor to decide whether materially missing information warrants a focused question before delegation. No separate clarification agent or mandatory preflight LLM call. Explicit capacity still supplied by user; no model override. Add opt-in CLI mode and a shared UI-compatible structured question/answer contract. Limit clarification to two answered rounds, 1–3 questions per round; cap aggregate input and each answer, stop on EOF/cancel/errors/round exhaustion. No retries on ordinary validation failure. Fresh bounded planning run per answered round, preserve original request and answers as untrusted data; no long-term storage. One final Markdown/JSON report, prompts on stderr, trace explicitly scoped to final run. Existing noninteractive sample and full completion gates unchanged. Test actual native SDK with synthetic gateway and CLI lifecycle including cancel, malformed output, secret/input bounds and ordinary one-shot behavior. Live opt-in verification during Phase 06 if unavailable; distinguish from offline success.

## 01.6.2
Architect should compare at least two plausible alternatives against actual requirements/capacity, explain selection and tradeoffs without made-up precision. Design additive typed artifact and matching evidence before changing schemas. Keep selected architecture canonical, no unnecessary second LLM chain. Test malformed alternatives and appropriate selection. RAG later supports evidence.

## 01.6.3
Add deterministic DAG analysis for critical path, earliest times and parallelism, distinguishing total effort from ideal parallel duration without resource scheduling claims. Scope optimization should preserve all mandatory requirements and their dependency closure; optional work can be deferred with reasons. Use actual native planner tool if appropriate, independently verify result. Test known graphs and infeasible mandatory scope. No automatic arbitrary reduction of estimates.

## 01.6.4
Add risk register with specific technical/delivery risks, qualitative likelihood and impact, actionable mitigations. Existing specialists own this output initially. No false numeric probabilities or guarantee of security. Keep concise and validated.

## 01.6.5
Implement distinct native Critic agent, selectable by trusted opt-in mode. Supervisor invokes Critic for semantic review of actual candidate, including gaps, estimates, security and risks. Bound revisions and record actual evidence; never label a plan reviewed if not called. Critic may recommend changes, cannot bypass deterministic validation or execute work. Default three-agent flow remains available. Add course agent table entry and tests; compare added latency/quality during evaluation.

## Workflow
Follow AGENTS.md. Scoped branch per issue, successful CI and relevant acceptance before standard merge commit. Retain every branch and original commit, verify ancestry. No mandatory teammate review. Record observed evidence, limitations, AI usage, handover. Phase 02 integration follows 01.6.5; independent knowledge/storage work may proceed after coordination.

### 01.6.1 implementation and evidence
Files: planforge/clarification.py (pure boundary), planforge/schemas.py (ClarificationAnswer/ClarificationNotice, additive result fields), prompts/clarification.md (only loaded for opt-in), planforge/agents.py, orchestration.py, rendering.py, cli.py, tests/test_clarification.py and synthetic gateway extensions. No new dependency or settings. run_plan clarification_history=None preserves original path; [] enables mode; subsequent calls carry at most two rounds of 1–3 question/answer pairs. A valid notice must be returned by an observed supervisor before any tools. The application rejects malformed/late notices, questions at the cap, and input containing the configured key. The CLI does not repeat ordinary failures. Questions are displayed on stderr; raw answers not stored in trace or separately exported. The final result reports clarification_rounds and pending clarification_questions, trace scoped to the current turn. Every complete plan still requires the three native roles, real validation and all original evidence checks. Each turn has its own existing deadline and tool budget; at most three turns per CLI interaction, human wait outside model deadline.

Actual implementation CI 48108943032 passed 106 tests (14 new); initial CI 48108821109 failed because result-construction fields were absent, fixed in 88048c12. Tests use actual locked SDK and synthetic HTTP/SSE; user-reported live opt-in demonstration subsequently passed. PR #29 integrated at 9c31e227, final PR/main CI passed, source a1612629 retained. Two rounds and six answers produced a complete plan with six requirements, twelve tasks, no deferrals, 60/60 hours. First planner delegation failed, supervisor recovered with successful second delegation and actual validation. Final planning turn 54.906s; total interaction latency unmeasured. Next #25. Example: uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60
