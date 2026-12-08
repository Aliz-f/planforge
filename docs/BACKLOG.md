# Work items

GitHub Issues are live ownership and discussion records; IDs below are stable design references. Proposed streams A/B/C, confirm with team. Each item requires a validated PR, evidence and handover; no mandatory peer approval. All accepted PRs use a history-preserving merge commit, retain the source branch and verify its original tip is reachable from main (ADR-015).

| ID | Item | Owner | Depends on | Acceptance |
|---|---|---|---|---|
| [P00-01](https://github.com/Aliz-f/planforge/issues/1) | Foundation and contract baseline | A/all | none | validated foundation, uv lock/sync/CI, merge settings and ancestry/branch retention checks; coordinate team access separately |
| [P00-02](https://github.com/Aliz-f/planforge/issues/3) | Provider compatibility | A | foundation | text, function, nested delegation PASS |
| [P01-01](https://github.com/Aliz-f/planforge/issues/4) | Three native agents + prompts | A | P00-02 | full request calls architect and planner |
| [P01-02](https://github.com/Aliz-f/planforge/issues/5) | Validator / core CLI | A | P00-02 | actual tool call, errors handled, bounded run |
| [P02-01](https://github.com/Aliz-f/planforge/issues/6) | Knowledge base + retriever | B | foundation contracts available and coordinated | offline retrieval tests, source IDs |
| [P02-02](https://github.com/Aliz-f/planforge/issues/7) | RAG integration | B/A | P01-01,P02-01 | real retrieval trace and grounded answer |
| [P03-01](https://github.com/Aliz-f/planforge/issues/8) | SQLite repository | C | foundation contracts available and coordinated | CRUD, restart and revision conflict tests |
| [P03-02](https://github.com/Aliz-f/planforge/issues/9) | MCP server | C | P03-01 | actual stdio discovery and invocation |
| [P03-03](https://github.com/Aliz-f/planforge/issues/10) | Memory integration | C/A | P01-01,P03-02 | authorized save/load and continuation |
| [P04-01](https://github.com/Aliz-f/planforge/issues/11) | Streamlit + export | B | core contract | minimal UI and redacted real trace |
| [P05-01](https://github.com/Aliz-f/planforge/issues/12) | Docker + volume | C | P04-01 | clean uv-locked build and persisted data |
| [P06-01](https://github.com/Aliz-f/planforge/issues/13) | Integration, security, evaluation | all | P01–05 | real evidence and acceptance matrix |
| [P07-01](https://github.com/Aliz-f/planforge/issues/14) | Report and agent table | all | P06-01 | templates, declaration, own reflection |
| [P07-02](https://github.com/Aliz-f/planforge/issues/15) | Release/submission | A/all | P07-01 | clean ZIP including pyproject.toml/uv.lock, public URL only if applicable |

Core must work if optional integrations delayed. No teammate claims another's work without coordination.
