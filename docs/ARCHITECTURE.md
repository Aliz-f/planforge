# Architecture v0.1

```mermaid
flowchart TD
 U[CLI / Streamlit] --> S[Requirements Engineer / Supervisor]
 S <-->|native agent-as-tool| A[Software Architect]
 S <-->|native agent-as-tool| P[Project Planner]
 A --> R[search_knowledge]
 R --> K[Local Markdown / TF-IDF]
 P --> V[Effort / dependency validator]
 S <-->|MCP stdio| M[Local MCP server]
 M --> D[(SQLite / persistent volume)]
 S --> O[Plan or explicit incomplete status]
 S -. selected API .-> L[Lehmus AI]
 A -. selected API .-> L
 P -. selected API .-> L
```

Three LLM agents, one model initially, one supervisor pattern. Expected full request calls architect then planner; supervisor selects steps and may request revision, not a fixed Python chain. Architect chooses retrieval, planner chooses deterministic validation. Supervisor checks real evidence and required artifacts, returns incomplete if necessary. Framework native limits plus application deadline. MCP stdio with minimal environment, never pass API key to subprocess. Local single user, one container, localhost port, persistent SQLite volume.

| Agent | Input | Responsibility | Tools | Success/stop and guardrails |
|---|---|---|---|---|
| Supervisor | User idea, constraints, project state | Requirements, delegation, review, final result | Specialist agents, scoped MCP tools | Valid plan or explicit infeasible/incomplete; bound revisions, selected project only |
| Architect | Requirements and constraints | Architecture and stack, evidence/tradeoffs | search_knowledge | Essential requirements addressed; cite returned chunks, no unsupported guarantees |
| Planner | Requirements and architecture | Tasks, effort, dependencies and priorities | calculate_effort, validate_plan | Feasible plan or explicit infeasibility; never hide omitted requirements |

External knowledge: architect uses curated Markdown; supervisor uses project-specific memory through MCP; planner uses current context. Session-only for specialists. No independent long-term memory except selected project record. All use separate role prompts; same LLM endpoint.

## Trust boundaries
User text, retrieval and MCP results are untrusted data. Fixed knowledge folder, no arbitrary path. Parameterized SQLite; validated IDs; trusted write authorization and optimistic version checks. Never include API key in prompt, logs or child env. Trace event type/tool name/status/time only (no hidden reasoning). Cap execution and no unrestricted shell/code or external actions. Local interface and synthetic samples.

## Dependency and deployment policy
Python 3.12 with uv project management; pyproject.toml and uv.lock define the reproducible environment. Future Docker builds must use uv sync --locked from the committed manifest/lock (no second dependency list). MCP child process should use the current environment's interpreter (sys.executable), not a globally installed Python; pass only the minimum required configuration without the Lehmus key. See docs/DEVELOPMENT.md.

## Provider feasibility
Candidate Microsoft Agent Framework 1.26.0, shared planforge/provider.py client factory. OpenAIChatClient targets Responses, OpenAIChatCompletionClient targets Chat Completions; both use the same /v1 base URL. Lehmus supports a documented subset of OpenAI-compatible parameters. Text succeeded on Responses, native function calling raised ChatClientException. Compare both modes; do not assume either is fully compatible. No silent fallback. Verify install, text, function call and agent-as-tool before further live integration. MCP SDK compatibility verified separately in P03. References: https://learn.microsoft.com/en-us/agent-framework/hosting/self-hosting/openai-endpoints and https://learn.microsoft.com/en-us/agent-framework/agents/tools/local-mcp-tools and https://pypi.org/project/agent-framework/1.26.0/ . Candidate SDK imports verified; complete native live gate not yet passed. Lehmus API reference: https://ict.oulu.fi/en/27503/ .
