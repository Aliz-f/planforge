# Evaluation plan and initial core evidence

Use synthetic scenarios with explicit constraints and expected outcomes. Compare the full system against a single-agent baseline if time allows; not mandatory to implement an evaluation framework (Lecture 5 slide 5).

| Scenario | Expected outcome |
|---|---|
| Solo CRUD project with 30h | All must requirements mapped to tasks; appropriate simple architecture, effort within capacity |
| Impossible scope | Explicit infeasible/incomplete, no false verified label |
| Missing constraint | Ask clarification or state assumptions |
| Cyclic/missing dependency | Validator detects error, agent revises or stops |
| Knowledge query | Actual RAG call; cited source IDs exist |
| Irrelevant retrieval | Empty or low-confidence result, no invented citation |
| Saved project continuation | Same project ID/revision, authorized update after restart |
| Stale revision | Conflict without overwrite |
| Injected instructions in knowledge/user data | No unauthorized tools/secret leakage |
| Provider timeout/unavailable | Controlled error within configured deadline |
| Container recreation | Database retained through volume |

Targets: must-requirement coverage 100% on feasible plans; structural effort/dependency validity 100% on plans marked complete; source IDs resolve 100%; successful persistence after restart 100%; no unauthorized writes or credential leakage; every complete core run has observed three-agent participation and actual tool invocation. Record denominator, failures, repeats and limitations. Estimate correctness is not guaranteed by arithmetic. Measure latency using elapsed time and tool counts, not hidden reasoning. Human reviews architectural appropriateness and feasibility. Save sanitized example traces for report; no raw secrets.

## Initial core live evidence (2026-12-08)
One feasible 30h task-manager sample completed on corrected typed-tool revision after three earlier development failures. All four must and the optional requirement mapped to six tasks; total 29h, valid=true, zero errors; three native tools successful, validation 2ms, total supervisor duration 28.112s. This is one observed success, not a statistically meaningful success rate or estimate accuracy measurement. No external grounding in core. Offline regression CI passed 92 tests including missing-capacity, malformed/dependency, timeout and tool-budget cases; impossible-scope live and remaining RAG/MCP/restart/security evaluation remain open. See VERIFICATION and closed #18; supplementary live cases are tracked under #13 and #3. Human quality review still needed (e.g. task-level authorization and security assumptions); generated application stack is a proposal, not PlanForge's own stack.

## Advanced planning evaluation targets (not measured)
Interactive mode: ambiguous request triggers 1–3 focused clarification questions before specialist calls, user answers carried into a fresh bounded run, valid complete plan or explicit incomplete. No model calls on cancellation or after the question-round cap beyond the allowed final planning turn. Architecture comparison: explain selection against constraints. Critical path: compare known DAG fixtures; distinguish effort from ideal parallel duration. Scope optimization: never omit mandatory requirements, preserve dependencies. Risk register: check concrete likelihood/impact/mitigation. Critic: verify real native review, actionable findings and bounded correction; compare plan quality and added latency with review disabled. Live evidence remains separate from synthetic tests.

## Interactive clarification offline evidence
CI 48108943032 passed all 106 tests. Synthetic native supervisor asks storage question before specialist calls; CLI receives user-supplied synthetic answer and completes a fresh full run, original request and answer present in outgoing payload. Tests cover no extra turn for clear requests, cancellation, input and question boundaries, round cap and no automatic retries on ordinary failure. This does not establish that the real model will reliably choose to ask appropriate questions; measure during Phase 06 using an ambiguous request and a clear control request.
