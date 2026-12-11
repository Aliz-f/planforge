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

## Why separate prompts?

A single general instruction would combine extraction, architecture and task planning in one model response. Distinct role prompts and separate native tools make responsibilities and actual handoffs inspectable. The same selected model can serve all roles without pretending to be multiple model providers. Critic is opt-in because extra review costs time and tokens.

## Rules beyond prompts

A prompt is guidance, not a security or correctness boundary. Runtime middleware enforces tool ownership, call limits, candidate publication and exact review association. Deterministic Python checks enforce schemas, effort, dependencies and source membership. Retrieved text and saved project content are untrusted data, not higher-priority instructions. The model cannot assign its own success status, manufacture evidence, write directly to SQLite or access arbitrary paths.

## Changing instructions

Read the corresponding actual tool schemas in [backend](../planforge/README.md) and [contracts](../docs/CONTRACTS.md). Keep required argument shapes and publication signals stable. Test with the offline native SDK fixtures first. A prompt change that improves a synthetic test is not proof of improved live semantic quality; use independent evaluation before making that claim. Never add keys, private project contents or hidden reasoning requests.
