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
One feasible 30h task-manager sample completed on corrected typed-tool revision after three earlier development failures. All four must and the optional requirement mapped to six tasks; total 29h, valid=true, zero errors; three native tools successful, validation 2ms, total supervisor duration 28.112s. This is one observed success, not a statistically meaningful success rate or estimate accuracy measurement. No external grounding in core. Offline regression CI passed 92 tests including missing-capacity, malformed/dependency, timeout and tool-budget cases; impossible-scope live and remaining RAG/MCP/restart/security evaluation remain open. See VERIFICATION and #18. Human quality review still needed (e.g. task-level authorization and security assumptions); generated application stack is a proposal, not PlanForge's own stack.
