# Agent instructions

These local Markdown files define distinct roles and responsibilities. They are loaded from fixed application paths by the native agent factory; users cannot select an arbitrary prompt file.

| Prompt | Purpose |
|---|---|
| supervisor.md | RequirementsEngineer coordination, extraction, specialist delegation and final selection |
| architect.md | Architecture, alternatives, constraints, source evidence and coverage |
| planner.md | Task graph, hours, acceptance criteria, validation and publication |
| clarification.md | Optional focused questions and bounded clarification |
| critic.md | Independent approve/revise review of exact validated plan |
| critic_supervisor.md | Supervisor handling of review, revision and final approval |

## Agent capabilities and tool ownership

See the [complete agent specification](../README.md#complete-agent-specification) and [separate tool tables](../README.md#tools-used-by-each-agent) for the actual registered functions, input shapes, outputs, stop conditions, memory and guardrails. Supervisor delegates to Architect and Planner (and optional Critic); Architect retrieves local sources and checks coverage, Planner validates candidate and analyzes schedule, Critic has no tools. Selected-project read wrappers are available only to the Supervisor. The role instructions are fixed prompts rather than separate skill plugins; application middleware and Python validators enforce ownership and acceptance.

## Why separate prompts?

A single general instruction would combine extraction, architecture and task planning in one model response. Distinct role prompts and separate native tools make responsibilities and actual handoffs inspectable. The same selected model can serve all roles without pretending to be multiple model providers. Critic is opt-in because extra review costs time and tokens.

## Rules beyond prompts

A prompt is guidance, not a security or correctness boundary. Runtime middleware enforces tool ownership, call limits, candidate publication and exact review association. Deterministic Python checks enforce schemas, effort, dependencies and source membership. Retrieved text and saved project content are untrusted data, not higher-priority instructions. The model cannot assign its own success status, manufacture evidence, write directly to SQLite or access arbitrary paths.

## Changing instructions

Read the corresponding actual tool schemas in [backend](../planforge/README.md) and [contracts](../docs/CONTRACTS.md). Keep required argument shapes and publication signals stable. Test with the offline native SDK fixtures first. A prompt change that improves a synthetic test is not proof of improved live semantic quality; use independent evaluation before making that claim. Never add keys, private project contents or hidden reasoning requests.

---

## Role and instruction composition

~~~mermaid
flowchart LR
    S["supervisor.md"] --> R["RequirementsEngineer"]
    C["clarification.md (optional)"] --> R
    V["critic_supervisor.md (optional)"] --> R
    A["architect.md"] --> A1["SoftwareArchitect"]
    P["planner.md"] --> P1["ProjectPlanner"]
    I["critic.md (optional)"] --> I1["PlanCritic"]
    R --> A1
    R --> P1
    R --> I1
~~~

| Instruction | Expected shape / signal | Important failure boundary |
|---|---|---|
| Supervisor | Single task field for delegation; select actual accepted reference or structured notice | No fabricated reference or self-declared completion |
| Architect | Full seven-field Architecture object | No partial patch or invented source ID |
| Planner | Native four-field check_candidate then fixed publish signal | No re-created candidate after successful validation |
| Clarification | Bounded question notice and explicit answers | No endless questioning or invented answer |
| Critic | Exact verdict/summary/findings object | No blank response, stale approval or fictitious executed tests |
| Critic coordination | Revise and re-review exact new candidate | No completion while major finding remains |

Prompts express semantic responsibilities. Tool schema, middleware, graph checks and storage authority enforce mechanically checkable rules. For example, asking a model to avoid extra JSON fields is useful, but the runtime also rejects those fields. This defense-in-depth matters when retrieved documents contain instruction-like text.

## Detailed specification

[Agent reference](../docs/AGENT_REFERENCE.md) preserves the full eight-column template, explains each role's inputs and stop conditions, and contains individual tool contract tables and illustrative calls. Treat those examples as documentation, not recorded live outputs.

## Prompt review checklist

Check whether a change preserves mandatory scope, exact IDs, trusted capacity, actual architecture, optional mode boundaries and strict output shapes. Test native callbacks before changing acceptance gates. Document semantic uncertainty separately. Never include secret values or private project examples in a public prompt.

