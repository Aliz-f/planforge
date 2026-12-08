# PlanForge development tracker

Team of three. Proposed dates only; verify official Moodle deadline (prior planning used Dec 18, 18:00). Tick only when validated, merged with original source commits reachable from main and retained branch, and accepted; teammate review is optional.

| Phase | Target | Main deliverable | State |
|---|---|---|---|
| 00 | Dec 8–9 | Shared repo, design/contracts, live compatibility | In progress |
| 01 | Dec 9–10 | Three native agents, tools, CLI | Not started |
| 02 | Dec 9–11 | RAG knowledge and retrieval | Not started |
| 03 | Dec 9–12 | MCP + SQLite durable memory | Not started |
| 04 | Dec 12–13 | Minimal Streamlit UI | Not started |
| 05 | Dec 13–14 | Docker and volume | Not started |
| 06 | Dec 14–15 | Integration tests, security, evaluation plan | Not started |
| 07 | Dec 16–17 | Report, agent table, submission | Not started |

## Phase 00
- [x] Create GitHub repo.
- [ ] Configure merge commits only and disable automatic branch deletion (ADR-015).
- [ ] Integrate foundation PR after CI; verify accepted source SHA is ancestor of main and branch remains; invite teammates and coordinate roles/contracts independently.
- [x] Verify uv lock, locked sync and CI on Python 3.12 (implementation CI passed; latest PR check still required).
- [x] Pass text, native function and nested agent delegation diagnostics (Chat Completions, 2026-12-08).
- [ ] Verify local .env uses chat_completions with normal smoke; merge foundation after CI (no mandatory review).
## Phase 01
- [ ] Implement supervisor, architect, planner using native framework.
- [ ] Integrate validation tools and CLI; demonstrate dynamic delegation and bounded execution.
## Phase 02
- [ ] Attributed knowledge docs, TF-IDF, retrieval tests.
- [ ] Architect actually calls retriever; citations traceable to chunks.
## Phase 03
- [ ] SQLite + MCP stdio tools, selected-project authorization.
- [ ] Save and retrieve plan/decisions after restart.
## Phase 04
- [ ] Streamlit selector, input, output, actual trace and Markdown export.
## Phase 05
- [ ] Dockerfile using uv locked sync, Compose, localhost port, volume.
- [ ] Fresh build, VPN connectivity, restart/recreate persistence.
## Phase 06
- [ ] Offline/live functional and safety tests; record actual results.
- [ ] Confirm requirements and evaluation plan; freeze features.
## Phase 07
- [ ] README setup, sample data, dependency versions, final clean run.
- [ ] Fill report and PPTX, actual AI declaration; each student writes reflection without AI.
- [ ] Secret-free ZIP with code or public repo URL, report and agent table.

Parallel A core, B RAG/UI, C MCP/memory/Docker after contracts are available and coordinated. Integrate via validated PRs with merge commits only; retain completed branches and original commit SHAs. Peer feedback optional. Optional features must not block mandatory core. Dates are planning targets, not verified deadlines.
