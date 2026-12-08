# Work items

GitHub Issues are live ownership and discussion records; IDs below are stable design references. Proposed streams A/B/C, confirm with team. Each item requires a validated PR, evidence and handover; no mandatory peer approval. All accepted PRs use a history-preserving merge commit, retain the source branch and verify its original tip is reachable from main (ADR-015).

| ID | Item | Owner | Depends on | Acceptance |
|---|---|---|---|---|
| [P00-01](https://github.com/Aliz-f/planforge/issues/1) | Foundation and contract baseline | A/all | none | validated foundation, uv lock/sync/CI, merge settings and ancestry/branch retention checks; coordinate team access separately |
| [P00-02](https://github.com/Aliz-f/planforge/issues/3) | Provider compatibility | A | foundation | text, function, nested delegation PASS |
| [P01-01](https://github.com/Aliz-f/planforge/issues/16) | Shared schemas and deterministic validation | A | foundation | draft shape, coverage, capacity, DAG, source tests |
| [P01-02](https://github.com/Aliz-f/planforge/issues/4) | Three native agents and prompts | A | P01-01 | distinct native roles and actual tool wiring |
| [P01-03](https://github.com/Aliz-f/planforge/issues/17) | Supervisor orchestration and runtime | A | P01-02 | bounded dynamic delegation and real trace |
| [P01-04](https://github.com/Aliz-f/planforge/issues/5) | CLI and deterministic output | A | P01-03 | user-facing runnable CLI and tests |
| [P01-05](https://github.com/Aliz-f/planforge/issues/18) | Live core acceptance | A | P01-04 | campus live evidence and course requirement matrix |
| [P01-06-01](https://github.com/Aliz-f/planforge/issues/24) | Interactive clarification | A | P01-05 | bounded questions/answers, no change to default workflow |
| [P01-06-02](https://github.com/Aliz-f/planforge/issues/25) | Architecture comparison | A | P01-06-01 | viable alternatives and reasoned selection |
| [P01-06-03](https://github.com/Aliz-f/planforge/issues/26) | Critical path and scope optimization | A | P01-06-02 | deterministic DAG analysis, mandatory coverage |
| [P01-06-04](https://github.com/Aliz-f/planforge/issues/27) | Risk register | A | P01-06-03 | structured risks/mitigations |
| [P01-06-05](https://github.com/Aliz-f/planforge/issues/28) | Optional native Critic | A | P01-06-04 | actual review trace and bounded revisions |
| [P02-01](https://github.com/Aliz-f/planforge/issues/6) | Knowledge base + retriever | B | foundation contracts available and coordinated | offline retrieval tests, source IDs |
| [P02-02](https://github.com/Aliz-f/planforge/issues/7) | RAG integration | B/A | P01-06-05,P02-01 | real retrieval trace and grounded answer |
| [P03-01](https://github.com/Aliz-f/planforge/issues/8) | SQLite repository | C | foundation contracts available and coordinated | CRUD, restart and revision conflict tests |
| [P03-02](https://github.com/Aliz-f/planforge/issues/9) | MCP server | C | P03-01 | actual stdio discovery and invocation |
| [P03-03](https://github.com/Aliz-f/planforge/issues/10) | Memory integration | C/A | P01-06-05,P03-02 | authorized save/load and continuation |
| [P04-01](https://github.com/Aliz-f/planforge/issues/11) | Streamlit + export | B | P01-06-05 core contract | minimal UI and redacted real trace |
| [P05-01](https://github.com/Aliz-f/planforge/issues/12) | Docker + volume | C | P04-01 | clean uv-locked build and persisted data |
| [P06-01](https://github.com/Aliz-f/planforge/issues/13) | Integration, security, evaluation | all | P01–05 | real evidence and acceptance matrix |
| [P07-01](https://github.com/Aliz-f/planforge/issues/14) | Report and agent table | all | P06-01 | templates, declaration, own reflection |
| [P07-02](https://github.com/Aliz-f/planforge/issues/15) | Release/submission | A/all | P07-01 | clean ZIP including pyproject.toml/uv.lock, public URL only if applicable |

Core must work if optional integrations delayed. No teammate claims another's work without coordination.
