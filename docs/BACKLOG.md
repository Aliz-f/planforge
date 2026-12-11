# Work items

GitHub Issues are live ownership and discussion records; IDs below are stable design references. Proposed streams A/B/C describe original team coordination; Alireza owns all unclaimed implementation until explicitly delegated. Each item requires a validated PR, evidence and handover; no mandatory peer approval. All accepted PRs use a history-preserving merge commit, record the source branch and verify its original tip is reachable from main (ADR-015/047). Explicit verified cleanup of merged historical refs is allowed.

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
| [P01-07-01](https://github.com/Aliz-f/planforge/issues/51) | Journal schema + durable storage | A/C | P01-06-05 | Redaction, persistence, retention and export |
| [P01-07-02](https://github.com/Aliz-f/planforge/issues/52) | Observable native execution + metrics | A | P01-07-01 | Actual messages, tool I/O, artifacts, replay and metrics |
| [P01-07-03](https://github.com/Aliz-f/planforge/issues/53) | Operational lifecycle and safeguards | A/C | P01-07-02 | Cancellation, retries, model/session caps, recovery |
| [P01-07-03F](https://github.com/Aliz-f/planforge/issues/71) | Bounded automatic workflow recovery (ADR-042) | A/C | P01-07-03 | Opt-in linked retry; one extra session turn; offline acceptance before #54 |
| [P01-07-04](https://github.com/Aliz-f/planforge/issues/54) | Native planning tools | A | P01-07-03 | Accepted: #74/#75/#76 merged, 302 tests, standard and targeted live complete with all three advisory invocations and reviewed candidate; see PHASE_01_AUDIT |
| [P01-AUDIT](https://github.com/Aliz-f/planforge/issues/79) | Post-acceptance consistency audit | A | P01-07-04 | Correct confirmed boundary/hygiene issues, passing CI, current docs and exact merged-ref cleanup manifest |
| [P02-01](https://github.com/Aliz-f/planforge/issues/6) | Knowledge base + retriever | B | P01-07-04 (independent curation coordinated) | offline retrieval tests, source IDs |
| [P02-02](https://github.com/Aliz-f/planforge/issues/7) | RAG integration | B/A | P01-07-04,P02-01 | journaled native retrieval, grounded answer |
| [P02-03](https://github.com/Aliz-f/planforge/issues/85) | Large local corpus, import and evaluation | A | P02-02 | Accepted: 733 verified imports, 748 docs/11,942 chunks, 90% anchor Hit@5, native imported citations; PR #86 |
| [P02-AUDIT](https://github.com/Aliz-f/planforge/issues/88) | Pre-Phase 03 consistency audit | A | P02-03 | Accepted: PR #89, 368 tests, exact main CI and retained source |
| [P03-01](https://github.com/Aliz-f/planforge/issues/8) | SQLite repository | C | P01-07-01 storage boundary coordinated, P02-AUDIT | create/get/list/save/history, restart/isolation/revision conflicts, accepted source/run linkage; accepted PR #91, 395 tests |
| [P03-02](https://github.com/Aliz-f/planforge/issues/9) | MCP server | C | P03-01 | actual stdio discovery and invocation, selected scope and one-shot exact write grants; accepted PR #93, 407 tests |
| [P03-03](https://github.com/Aliz-f/planforge/issues/10) | Memory integration | C/A | P01-07-04,P03-02 | journaled authorized save/load and continuation; accepted PR #95, 428 tests, actual live revision history |
| [P03-AUDIT](https://github.com/Aliz-f/planforge/issues/97) | Pre-UI consistency audit | A | P03-03 | PR #98; verified code and final merge/main CI before UI |
| [P04-01](https://github.com/Aliz-f/planforge/issues/11) | Interactive Streamlit shell | B/A | P01-07-03,P02-02,P03-03,P03-AUDIT | shared run controls, clarification/cancel and result; #11 closed, PR #99 merged, 451 tests |
| [P04-02](https://github.com/Aliz-f/planforge/issues/55) | Live execution inspector | B/A | P04-01,P01-07-02/03 | actual timeline, messages, artifacts, metrics, replay; PR #100 historical, final combined acceptance in PR #117; closed |
| [P04-03](https://github.com/Aliz-f/planforge/issues/56) | Project workspace/history | B/C | P04-01/02,P03-03 | project/revision management, comparisons and exports; PR #101 historical, final combined acceptance in PR #117; closed |
| [P04-WEB](https://github.com/Aliz-f/planforge/issues/104) | Figma-approved custom frontend migration WEB.0–5 | A | P04-01/02/03 legacy baseline | staged API, React shell, Execution Studio, Project Roadmap, parity/cutover; accepted and merged PR #117; #104/#55/#56 closed; #102/#103 superseded |
| [P05-01](https://github.com/Aliz-f/planforge/issues/12) | Docker + volume | Aliz-f (confirmed) | P04-WEB.5,P03-03 | PR #119 merged; exact CI and supplementary owner readback passed; #12 closed; [evidence](PHASE_05.md) |
| [P06-01](https://github.com/Aliz-f/planforge/issues/13) | Integration, security, evaluation | Aliz-f | P01–05 including 01.7 and expanded UI | [Phase 06 gates](PHASE_06.md); real evidence, journal safety, operational and semantic evaluation |
| [P07-01](https://github.com/Aliz-f/planforge/issues/14) | Report and agent table | all | Verified Phase 06 baseline; #13 open follow-up | templates, declaration, own reflection; [handover](PRE_PHASE_07_HANDOVER.md) |
| [P07-02](https://github.com/Aliz-f/planforge/issues/15) | Release/submission | A/all | P07-01 | clean ZIP including pyproject.toml/uv.lock, public URL only if applicable |

Core must work if optional integrations delayed. No teammate claims another's work without coordination.

## Pre-WEB.2 audit gate

| ID | Deliverable | Owner | Dependencies | Acceptance |
|---|---|---|---|---|
| [P04-WEB-AUDIT](https://github.com/Aliz-f/planforge/issues/108) | Repository consistency, backend contract hardening, Figma copy and documentation | Alireza | Accepted WEB.1 | PR #109, full tests and generated schema equality on exact PR/main, preserved source history; then WEB.2 |

## WEB.2 frontend foundation

| Issue | Scope | Owner | Dependency | Gate |
|---|---|---|---|---|
| [#110](https://github.com/Aliz-f/planforge/issues/110) | Owner-generated Figma Make export import, clean preview isolation, locked build, generated API client, secure proxy and functional Workspace | Alireza | Accepted #108/#109 | Accepted #111; exact PR/main CI, 26 frontend/478 Python, actual Chromium; #110 closed |

## WEB.3 Execution Studio

| Issue | Scope | Owner | Dependency | Gate |
|---|---|---|---|---|
| [#112](https://github.com/Aliz-f/planforge/issues/112) | Eight real execution views, exact live/replay, explicit clarification/cancel/retry and terminal export | Alireza | Accepted WEB.2 #111 | Accepted #113; exact PR/main CI, 38 frontend/478 Python, actual Chromium; #112 closed |

## WEB.4 Project Roadmap

| Issue | Scope | Owner | Dependency | Gate |
|---|---|---|---|---|
| [#114](https://github.com/Aliz-f/planforge/issues/114) | Seven real roadmap/revision views, exact live save, immutable comparison and safe plan exports | Alireza | Accepted WEB.3 #113 | Accepted #115; exact PR and main frontend/native loopback browser/Python CI passed |

## WEB.5 Final Frontend Acceptance

| Issue | Scope | Owner | Dependency | Status |
|---|---|---|---|---|
| [#116](https://github.com/Aliz-f/planforge/issues/116) | Functional parity, design comparison, static serving, security/accessibility, owner live acceptance, legacy retirement and integration | Alireza | Accepted WEB.4 #115 | Accepted; PR #117 merged, exact PR/main CI passed; #116 closed; see [WEB5_ACCEPTANCE.md](WEB5_ACCEPTANCE.md) |
