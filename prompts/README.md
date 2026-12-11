# Agent prompts — roles and instructions

These local Markdown files define distinct roles and responsibilities. They are loaded from fixed application paths by the native agent factory; users cannot select an arbitrary prompt file.

[Home](../README.md) · [Agent reference](../docs/AGENT_REFERENCE.md) · [Backend](../planforge/README.md)

**Contents**

- [1. Technology and prompt files](#section-1)
- [2. Design rationale](#section-2)
- [3. How prompts and agents fit together](#section-3)
- [4. Tool access and responsibilities](#section-4)
- [5. What the application enforces](#section-5)
- [6. How to change prompts](#section-6)
  - [6.1. Review checklist](#section-6-1)
- [7. Complete agent and tool reference](#section-7)

---

<a name="section-1"></a>

## 1. Technology and prompt files

We use version-controlled Markdown instructions loaded by the Microsoft Agent Framework 1.26.0 agent factory. Each native Agent receives the prompt for its role; optional clarification and Critic-coordination instructions are added to the Supervisor only in those modes.

| Prompt | Purpose |
|---|---|
| supervisor.md | RequirementsEngineer coordination, extraction, specialist delegation and final selection |
| architect.md | Architecture, alternatives, constraints, source evidence and coverage |
| planner.md | Task graph, hours, acceptance criteria, validation and publication |
| clarification.md | Optional focused questions and bounded clarification |
| critic.md | Independent approve/revise review of exact validated plan |
| critic_supervisor.md | Supervisor handling of review, revision and final approval |

---

<a name="section-2"></a>
<a name="why-separate-prompts"></a>

## 2. Design rationale

A single general instruction would combine extraction, architecture and task planning in one model response. Distinct role prompts and separate native tools make responsibilities and actual handoffs inspectable. The same selected model can serve all roles without pretending to be multiple model providers. Critic is opt-in because extra review costs time and tokens.

---

<a name="section-3"></a>
<a name="role-and-instruction-composition"></a>

## 3. How prompts and agents fit together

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

---

<a name="section-4"></a>
<a name="agent-capabilities-and-tool-ownership"></a>

## 4. Tool access and responsibilities

See the [complete agent specification](../README.md#complete-agent-specification) and [separate tool tables](../README.md#tools-used-by-each-agent) for the actual registered functions, input shapes, outputs, stop conditions, memory and guardrails. Supervisor delegates to Architect and Planner (and optional Critic); Architect retrieves local sources and checks coverage, Planner validates candidate and analyzes schedule, Critic has no tools. Selected-project read wrappers are available only to the Supervisor. The role instructions are fixed prompts rather than separate skill plugins; application middleware and Python validators enforce ownership and acceptance.

---

<a name="section-5"></a>
<a name="rules-beyond-prompts"></a>

## 5. What the application enforces

A prompt is guidance, not a security or correctness boundary. Runtime middleware enforces tool ownership, call limits, candidate publication and review tied to the exact candidate. Deterministic Python checks enforce schemas, effort, dependencies and whether cited IDs were actually retrieved. Retrieved text and saved project content are untrusted data, not higher-priority instructions. The model cannot assign its own success status, manufacture evidence, write directly to SQLite or access arbitrary paths.

---

<a name="section-6"></a>
<a name="changing-instructions"></a>

## 6. How to change prompts

Read the corresponding actual tool schemas in [backend](../planforge/README.md) and [contracts](../docs/CONTRACTS.md). Keep required argument shapes and publication signals stable. Test with the offline native SDK fixtures first. A prompt change that improves a synthetic test is not proof of improved live quality of the proposed plan; use independent evaluation before making that claim. Never add keys, private project contents or hidden reasoning requests.

<a name="section-6-1"></a>
<a name="prompt-review-checklist"></a>

### 6.1. Review checklist

Check whether a change preserves mandatory scope, exact IDs, trusted capacity, actual architecture, optional mode boundaries and strict output shapes. Test native callbacks before changing acceptance gates. Document semantic uncertainty separately. Never include secret values or private project examples in a public prompt.

---

<a name="section-7"></a>
<a name="detailed-specification"></a>

## 7. Complete agent and tool reference

[Agent reference](../docs/AGENT_REFERENCE.md) preserves the full eight-column template, explains each role's inputs and stop conditions, and contains individual tool contract tables and illustrative calls. Treat those examples as documentation, not recorded live outputs.
