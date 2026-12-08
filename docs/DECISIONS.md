# Architecture decision log

Status: proposed baseline until foundation integrated. Record date, status, context, alternatives, decision, consequences and affected contracts for new ADRs.

| ID | Decision | Rationale / tradeoff |
|---|---|---|
| ADR-001 | Three native agents; supervisor/hierarchical | Meets course pattern; dynamic delegation and bounded revision; avoids needless fourth agent |
| ADR-002 | Microsoft Agent Framework 1.26.0, Lehmus, one model (API selection superseded by ADR-013) | Native agents/tools/MCP; native compatibility passed with Chat Completions; MCP pending separate testing |
| ADR-003 | TF-IDF over curated Markdown | Small corpus, offline retrieval, no vector service; semantic recall tradeoff |
| ADR-004 | SQLite via local stdio MCP | Real protocol, durable state, low infrastructure; single local user |
| ADR-005 | Streamlit, CLI, single Docker container | UI outside course marking; minimal app; reproducible with volume |
| ADR-006 | GitHub Flow, one issue/branch per work item, validated PR and history-preserving merge (ADR-015 supersedes prior merge method) | Parallel team work, reproducible handovers; no long-lived develop |
| ADR-007 | Central typed env config, read-only knowledge and explicit scoped writes | Consistency, security; future settings enforced only when consumer exists |
| ADR-008 | Private development; source ZIP or public repo at submission | Avoid accidental publication; public visibility and license require team agreement |
| ADR-009 | Required core before optional integration | Protect deadline; B/C can build offline components after contract coordination |
| ADR-010 | Actual verification evidence distinct from targets | No false pass claims; campus-only live tests run by team |
| ADR-011 | uv project management, Python 3.12 minor pinned, committed uv.lock | User requested uv; one manifest and reproducible transitive resolution. Use locked sync/run in CI, local development and Docker. No dual requirements file; dependency changes validated with lock. |
| ADR-012 | Explicit configurable API mode, shared provider factory | Responses text works, tool stage failed. Lehmus also documents Chat Completions; test both with actual local callbacks and nested agent delegation. Framework and model retained following successful live diagnostics. No silent fallback; raw probes are diagnostics only. |
| ADR-013 | Select Chat Completions as default (2026-12-08) | User's live diagnostics on Python 3.12.13, agent-framework 1.26.0, GPT OSS 120B: both raw stages and all native checks PASS with Chat Completions. Responses raw stages/text pass, native continuation HTTP 501 after one local callback. Retain Responses only as explicit alternative for diagnostics; no automatic fallback. Normal smoke rerun checks local configuration, not a new provider-selection decision. |
| ADR-014 | No mandatory teammate review or formal PR approval (2026-12-08) | Repository owner explicitly removed this gate. Retain issue-based feature branches, PRs, successful CI, relevant acceptance evidence, documentation and merge (merge method governed by ADR-015). Authors or authorized integration owner can merge without peer approval. Optional reviews are welcome but never blocking; do not require code-owner approval or approving-review counts in future protection rules. |
| ADR-015 | Preserve all development branches and original commit history (2026-12-08) | Owner requires completed branches to remain and every accepted source commit to appear in main with its original SHA. Use GitHub merge commits only; disable squash/rebase merging and automatic branch deletion. No history rewrites or force pushes; merge main into work branches when needed, then validate. Retain integrated branches unchanged, branch new work from main, verify accepted tip ancestry and remote ref after merge. No teammate approval required. GitHub settings initially still allow only squash and auto-delete branches; owner CLI change required because connector exposes no settings mutation. |
