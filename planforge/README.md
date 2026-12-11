# Backend

The Python package contains the real application. Both the CLI and the web API call the same planning, persistence and execution services. There is no separate mock implementation in production.

## 1. Directory map

| Modules | Responsibility |
|---|---|
| config.py | Load validated immutable settings; no secrets in representations |
| provider.py, provider_transport.py | Native framework client, absolute deadlines, classified retry |
| agents.py, orchestration.py, runtime.py | Native agents, tool registration, middleware, candidate gates |
| schemas.py, validation.py | Strict proposal shapes, requirement coverage, graph and effort checks |
| planning_analysis.py, planning_tools.py, risks.py | Critical path, optional scope fitting, advisory diagnostics |
| clarification.py, critic.py, revision_quality.py | Bounded questions, exact candidate review, estimate revision checks |
| rag.py, rag_native.py | Local index and native retrieval evidence |
| run_manager.py, workspace.py, observed.py | Single owner, execution sessions, cancellation and recovery |
| journal.py, journal_capture.py, journal_store.py, inspection.py | Redacted observations, SQLite journal, projections |
| memory.py, mcp_contract.py, mcp_client.py, mcp_server.py | Immutable project snapshots and scoped native MCP |
| project_read.py, project_actions.py | Selected-project read capability and trusted save/create |
| demo_seed.py, demo_bootstrap.py, demo_samples.py, demo_evidence.py | Private verified demo lifecycle |
| rendering.py, safety.py, cli.py, api/ | Output, secret handling and user entry points |

## 2. Planning flow

The manager admits an explicit request and capacity. The native Supervisor extracts requirements and can delegate to specialists, rather than executing a scripted chain of provider calls. The Architect selects a design and explains alternatives. Its tools retrieve local knowledge and check draft coverage. The Planner receives requirements and the successful architecture, proposes tasks with estimates and tests, and calls the actual check_candidate tool. Python attaches trusted context, derives optional deferrals, validates the graph and publishes an exact invocation-bound candidate.

A candidate must pass both deterministic checks and native evidence gates. An unknown, forged or stale reference does not establish acceptance. If Critic mode is enabled, approval must refer to the same latest candidate; revisions require new validation and review. Failure returns an explicit status and safe next action without promoting partial artifacts to accepted results.

~~~mermaid
flowchart TD
    A["Native planner proposal"] --> B["Decode and validate"]
    B --> C["Fit optional scope if appropriate"]
    C --> D{"Valid?"}
    D -->|No| E["Bounded repair or incomplete"]
    D -->|Yes| F["Publish exact candidate"]
    F --> G{"Critic requested?"}
    G -->|No| H["Supervisor selects; final gates"]
    G -->|Yes| I["Review exact candidate"]
    I -->|Revise| E
    I -->|Approve| H
    H --> J["Application-owned PlanResult"]
~~~

### Effort and dependencies

Capacity is trusted user input, not a number invented by the model. Task estimates are finite positive hours. The validator rejects cycles and unknown references, verifies mandatory coverage and total effort. Critical path computes the longest dependency chain under ideal parallel execution. Risk screening is advisory. Optional work may be deferred only when protected work and prerequisites remain intact. A revision's reduced estimate needs fresh task-specific justification under the Critic-driven revision rule; this does not prove that the rationale is realistic.

### Why use separate tools?

Native tool receipts demonstrate actual behavior. Read-only schedule/coverage/status tools help the agents repair proposals without granting publication authority. Deterministic calculations are more reliable in Python than asking the model to perform arithmetic. A semantic review is still useful for requirements the structural checker cannot infer.

## 3. Provider and managed execution

Settings select the native Chat Completions client. The SDK and HTTP transport have bounded retry policy; no ambient proxy credentials, redirect or uncontrolled retries. A run has a total deadline, per-attempt limit, model-turn cap, native tool budget and specialist revision cap. Eligible buffered pre-header failures may retry; started responses are not replayed. A cooperative cancel or process restart does not reconstruct a model execution. Explicit linked recovery uses a fresh bounded attempt. Default recovery is disabled.

The RunManager owns one active operation and a bounded queue under a stable workspace lease. Do not launch two managers against one journal. CLI and HTTP admission share this boundary. A status read or journal replay never launches a new plan.

## 4. Local retrieval

The index parses reviewed Markdown into stable chunks, creates sparse normalized TF-IDF postings and returns deterministic ranked matches. Runtime indexing does not fetch remote URLs. The Architect's native search invocation records exact sources; the final candidate can cite only observed IDs. Files and tool output are untrusted data. Optional imports use a separate operator script, not a model tool. See [knowledge base](../knowledge_base/README.md).

## 5. Data and observability

The project repository stores immutable accepted snapshots. The scoped MCP process exposes only selected read functions to the model; trusted host actions grant exact creation/save rights after validation and human consent. A stale base revision conflicts. Historical readback never restores a save receipt.

The journal captures actual observable model messages, agent spans, native tool events, artifacts, validation and provider usage after redaction. Metadata capture omits payloads. Metrics distinguish actual missing usage from zero; overlapping nested spans cannot be summed as total duration. Journal completeness describes capture, not plan validity. See [data and recovery](../docs/DATA.md) and [security](../docs/SECURITY.md).

## 6. Run and develop

From the repository root, synchronize dependencies with uv sync --locked. Run CLI with uv run --locked python -m planforge.cli --help or API with uv run --locked python -m planforge.api. The compiled UI uses --serve-ui. No API key is needed for offline tests.

~~~bash
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m compileall -q planforge scripts
~~~

Shared proposal shapes, settings and API schema are contracts, not arbitrary JSON passed between modules. Preserve native acceptance, journal and write ownership when refactoring. See [contracts](../docs/CONTRACTS.md) and [API](api/README.md).
