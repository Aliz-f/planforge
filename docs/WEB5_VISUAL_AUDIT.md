# WEB.5B — Design comparison and correction record

2026-12-10, #116 / draft #117. Approved Figma file 1S8Q8q1ivYX6TQUTZ0x01y, handoff 13:53. All 17 original frames rendered and inspected via Figma connector; compared against 17 actual production-route viewport PNGs in [Actions artifact 16435580159](https://github.com/Aliz-f/planforge/actions/runs/48606788066/artifacts/16435580159), exact head 251bd7eb72152af20a13d8a30b6db97e08daacef. Artifact includes four mobile captures; 21 screenshots and JSON metadata were downloaded and inspected. Temporary fixture stores; execution screenshots at that head used an incomplete offline captured-evidence runner, roadmap used actual native agents/MCP with synthetic loopback gateway; not actual Lehmus. Content values and state are deliberately different from design samples. Vertical scrolling is allowed for variable data; no screenshot had horizontal viewport overflow. Do not equate capture success or 17 comparisons with pixel equality.

| Figma frame | Observed actual UI and discrepancy | Decision / correction |
|---|---|---|
| 01 3:12 | Actual graph, metrics, selected inspector, recent events; elapsed-time span chart absent, compact design table replaced by cards | Add exact observed interval chart; native completed run screenshot on follow-up |
| 02 3:211 | Relative-hour Gantt and summary; critical bar blue rather than amber; no color key | Correct critical token #D18B31, add legend; actual estimates and zero-slack flags only |
| 03 5:26 | Exact event search and filters, selected payload and parent ID; card list rather than sample table; no inferred chain | Preserve exact sequence and raw payload; compact table/parent-chain presentation remains a potential improvement |
| 04 5:377 | Visible message records, raw envelopes; selected panel empty when not selected | Do not infer speakers, recipients or conversation |
| 05 5:625 | Tool list and exact envelopes with knowledge/MCP evidence lower in scroll | Preserve complete recorded arguments/returns; design-only source excerpts not invented |
| 06 5:871 | Explicit before/after selectors and actual artifact/review references; unselected initial state, no invented lineage | Capture actual same-kind pair; preserve exact review links rather than chronology-implied acceptance |
| 07 6:26 | Recorded counters, usage table/chart; bars captured mid-animation; budgets displayed as exact JSON where unknown | Stack actual observed tokens and disable chart animation; no guessed charged budget |
| 08 6:340 | JSON/JSONL/summary export and capture status; compact controls rather than sample file cards | Preserve exact byte exports, partial capture labels and no memory authority |
| 09 6:576 | Dependency waves/table/graph, filters, task details; fixture one task | Keep exact schedule modes, variable content; no fictional work completed |
| 10 6:848 | List of task/component IDs rather than approved filled-cell matrix and selected requirement detail | Add paged accessible matrix, exact requirement detail and deferrals |
| 11 8:50 | Actual component cards, rationale, tradeoffs, alternatives and sources; no invented deployment topology | Preserve conceptual components and actual source evidence, variable card layout intentional |
| 12 8:305 | Actual Critic/validation and full risk records; counts listed in cards rather than matrix | Add numeric likelihood/impact heatmap; keep all recorded risk evidence |
| 13 8:555 | Exact live consent and exports, historical snapshots; compact actions, not sample pending revision | Preserve strict existing save authority, no pending snapshot invented |
| 14 8:783 | Request/steps/guidance; stale WEB.3/4 future copy visible in screenshot | Correct help to current behavior; explicit context, capture and review controls retained |
| 15 8:1005 | Three action links rendered white on white due conflicting utility classes; large paged fixture library | Fix contrast with mutually exclusive link styling; add computed-style regression; follow-up use selected actual saved project |
| 16 11:50 | Live state and controls, no role cards, captured fixture has no observed role spans at moment | Add observed-only role cards; missing start/end not an assertion of active/inactive role |
| 17 11:382 | Exact immutable revision comparison, JSON and source links; variable field-card diff and longer scroll | Keep exact before/after and stable-ID comparison, not semantic equivalence or synthesized unchanged records |

Shared shell: sidebar/palette and mode navigation present, production header intentionally exposes exact identity, status, provenance and explicit refresh not sample breadcrumb. Mobile screenshots confirmed no horizontal overflow; keyboard focus trap/Escape/settings navigation passed actual Chromium. Drawer captured mid-transition with left content clipped; remove nonessential transform animation, assert full onscreen bounds. Mobile layouts are responsive extrapolations; Figma supplies desktop frames only. Remaining visual differences are documented; owner must confirm usability in real-provider acceptance.

## Correction candidate

First scoped correction commit addresses CTA contrast, obsolete help, amber critical path, stable stacked usage, actual artifact selection and selected-project capture, drawer transition. Exact observed interval, role activity, requirement matrix and risk matrix remain next. New CI and PNG inspection required. No contract, provider, agent, storage, dependency or save changes. Keep Streamlit until WEB.5E.

Second scoped correction: exact elapsed-time timeline and observed-only live role cards. The timeline matches span IDs and timestamps; unknown/malformed end is not a measured duration. Native completed overview capture added. Exact CI required.

Third scoped correction: paged requirement-to-task matrix with explicit selection and deferral detail, numeric risk likelihood/impact heatmap; actual native fixture mapping and risk count assertions added. No synthesized mappings or risks, no new save authority. Exact new CI and screenshot inspection pending.

Final offline correction head d81bc2c32881e141ba30e9d319ce1649316f7f01: CI 48608619264/48608619289 passed 53 frontend and 478 Python (67.298s); artifact 16434876463 (21 captures) retrieved and reinspected. Known intentional differences and real-provider acceptance remain. WEB.5C adds compiled browser capture, not a redesign.
