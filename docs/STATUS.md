# Current project state — 2026-12-08

Phase 00 foundation integrated into main through PR #2. Main at the start of Phase 01: 7d92514b5e6c8a948479215b82d2b11c60d11dea (merge parents original main and 612ea3c04303b7fce368ae51ec147f84c22e3c5a, the retained docs/p00-foundation tip). GitHub metadata verified merge commits enabled, squash/rebase disabled, automatic branch deletion disabled. Main CI run 48059031663 succeeded. No mandatory teammate review. See VERIFICATION for evidence.

## Current deliverables
Foundation contracts, design, uv lock, typed environment settings, provider factory, deterministic effort and DAG checks, diagnostic scripts and 23 offline tests integrated. User-reported live diagnostics passed text, native function and nested native delegation on Lehmus GPT OSS 120B via Chat Completions, Python 3.12.13, agent-framework 1.26.0. Responses native continuation returned HTTP 501; not selected. Normal selected-mode smoke has not been separately reported (issue #3), but provider feasibility is established.

Phase 01.1 (#16 / PR #19) merged at 7b044c99ba565e5ad4d5366b4f129e8233636758; accepted source adfd40a46bee32d0b6a7660583eac46bdf7e3647 is its second parent and feat/p01-01-schemas remains. Merged main CI run 48061545383 passed; 37 tests on prior PR CI. Phase 01.2 (#4 / PR #20) integrated at ffe5cb257a5902c3d1bdc3edef42cf0bb7d9dcd1 with retained source 6786b3fc8aab42e3a6525983993d7dd485bf99b3 as second parent. Merged main CI 48065103890 passed; 48 offline tests in PR. Phase 01.3 (#17 / PR #21) integrated at d38fdbceb703f272bb6231d96762a9de270dd56c with retained source 0afa001be3fab6ef3801285a960dfca8ef4e5bf5 as second parent. Merged main CI 48069786772 passed; 64 tests on PR CI. Phase 01.4 (#5 / PR #22) adds deterministic Markdown to shared run_plan results and a user-facing CLI with sample/custom requests, explicit capacity, Markdown/JSON, safe export and exit codes. Initial implementation CI 48075454111 passed 78 tests, including 14 new CLI/renderer tests. Final revision adds escaped-credential and precision regression tests; check latest PR CI before merge. If PR #22 is merged and retained source ancestry verified, P01-04 is integrated; proceed to P01-05. Live core acceptance, RAG, MCP, memory, UI and Docker remain pending.

## Next actions
1. Confirm PR #22 integration and final CI (initial implementation passed). Run normal smoke with LEHMUS_API_MODE=chat_completions if not already done; record only safe PASS/FAIL lines.
2. After PR #22 integration, start P01-05 (#18) live core acceptance: run normal provider smoke and CLI sample from campus/VPN, inspect status and actual trace, test negative cases and document evidence.
3. No live core success claimed until actual user-run results. Later RAG and memory integration depends on core orchestration.
4. Coordinate B/C roles and contracts before parallel implementation; no mandatory peer approval.

## Open considerations
Team role assignments, license and official submission deadline are not yet confirmed. No full production live run or MCP validation. Optional features must not block a runnable core. No provider/merge-settings blocker for Phase 01.

## Handover
Read AGENTS.md, STATUS, PHASE_01, ROADMAP, CONTRACTS, DECISIONS and current issue/PR/CI. GitHub evidence supersedes stale snapshots. Preserve all branches and original commit SHAs, no direct pushes, squash, rebase or deletions.
