# Phase 04 frontend quality enhancement

Issue #102 / PR #103; branch feat/p04-frontend-quality, base main 8f60b0ab595ab52000fa3e92d48adb193ab40a80. Owner requested broad visual and usability enhancement. Prior #101 main CI 48534278164 failed one AppTest after actual save, because the test observed committed revision before the pending command settled. Native create/save/conflict/restart tests passed. The test now waits for the committed operation notice and destination panel. Preserve this failure history.

## Implemented

- Workspace Overview with bounded recent activity, project list, status and local charged quota/retention. Quick navigation to Planner, Projects and Inspector. Planner remains default for existing workflow compatibility.
- Local static CSS, spacing, native theme controls, rounded cards, responsive rules, visible labels and focus behavior; no external fonts/images or dynamic HTML. Actual browser verification remains required.
- Four explicit draft templates and capacity presets; no implicit dispatch, save or provider call.
- Plan summary of task counts, structural requirement mapping, capacity reserve, effort by priority and requirement counts; search/filter and individual task detail, architecture components and alternatives, full dependency graph and ideal parallel schedule with critical path metrics, risk-count matrix, readable Critic and source panels. Saved snapshots still lack live risk/review evidence.
- Styled observed agent graph, matched span interval chart, reported token values by response and recorded budget bars; missing information remains unavailable. Terminal result displayed before detailed inspector; inspector stays accessible.
- Project/run ID and text search, revision metric comparison, outcome distributions, local storage overview and dismissible operation notice.
- CSV task export neutralizes formula-like text; JSON retains exact fields. Existing Markdown/JSON/JSONL/summary exports remain. No new mutation or external calls.

## Verification and limits

Tests include deterministic stats, CSV safety, matched observed intervals, number formatting, dashboard/template no-dispatch AppTest and existing native/Streamlit regression coverage. Exact PR/main CI is the integration gate. No new dependencies, DB schema, model or acceptance logic. Local browser graphics, responsive layout, keyboard access, and actual #55/#56 live inspector/save workflow need owner verification. No screenshot or provider test claimed by assistant. Follow LOCAL_VALIDATION.md; do not start Phase 05 until combined owner acceptance or explicit direction.

## Owner screenshot feedback — workflow redesign

The owner inspected six actual screenshots and rejected the first visual hierarchy: disconnected technical pages, no clear path from project creation to planning/review/save, an opaque agent graph with literal newline escapes, self-comparison of one run, and long administrative history. The first enhanced PR exact head 0dd674a7a17c3e2fc7df9866f74a814baa8d627d passed 468 tests (CI 48551187689, 88.913s); no merge before redesign.

The updated interface keeps the same backend but organizes it around Describe → Generate → Review → Keep. The journey is navigation guidance, not fake percentage or proof of acceptance. Agent role cards explain responsibilities and report actual observed span state, not predicted execution. A roadmap is the first result tab for live, saved and visible retained plans: Gantt from actual deterministic schedule, critical path and grouped work packages with estimates, dependencies, requirements and acceptance criteria. No calendar dates or implementation completion invented. Retained result remains diagnostic, cannot acquire save authority. Project revisions link to originating execution, and replay can open associated project; missing retained records are not silently replaced. Planning request and diagnostic details are collapsible, technical span table and destructive retention controls are secondary, no self-comparison when only one run exists. Native theme and accessible labels retained; local CSS only. New tests cover grouping/partial data, optional role status, retained visual result and no dispatch/save permission. Actual browser UX still requires owner verification; screenshots of prior implementation are not proof of new layout.

Additional visual/context pass: navy sidebar with native theme colors; friendly navigation labels, explicit fresh-request action (never deletes or cancels an earlier run), reset view when continuing a saved project, and wrapped text. Native selectbox values and command contracts retained. No actual browser screenshot of this new implementation yet.

Redesign CI 48554065720 ran 471 tests; 470 passed, including historical roadmap AppTest and observed role status. One new partial-schedule assertion used a single-task fixture; corrected to a two-task dependency fixture. Added fresh-request regression verifying no prior journal mutation or provider invocation. Exact final CI pending.
