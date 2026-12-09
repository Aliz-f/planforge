# Synthetic example requests

Run from the repo root after uv sync --locked. These are sample INPUTS, not precomputed answers or proof of a successful live run. Full runs require the University of Oulu network/VPN and a locally configured Lehmus key. The sample flag uses the actual native workflow.

## Default sample — solo task manager (30 hours)

    uv run --locked python -m planforge.cli --sample

Must: authentication, task CRUD, input validation, basic tests. Notifications optional. Prefer a simple architecture. Estimates are advisory. A complete result requires actual native specialist and validation evidence.

## Custom request

    uv run --locked python -m planforge.cli --request "Plan a local inventory app with product CRUD and CSV export, basic tests, optional charts." --capacity-hours 20

## Export (explicit new file)

    mkdir -p outputs
    uv run --locked python -m planforge.cli --sample --output outputs/task-manager.md
    uv run --locked python -m planforge.cli --sample --format json --output outputs/task-manager.json

Choose a new filename if repeating. These are two separate live runs; use one JSON run if both Markdown and trace are needed. JSON includes markdown. Generated outputs/ is gitignored; do not commit real user data.

## Missing capacity (no provider call)

    uv run --locked python -m planforge.cli --request "Build a task manager"

Expect incomplete, exit 2, no trace. This is a safe preflight check, not a live provider test.

## Difficult scope (live)

    uv run --locked python -m planforge.cli --request "Build a production-grade multi-tenant payment system with mandatory compliance, complete automated testing and high availability in one hour. All features mandatory." --capacity-hours 1

Expected controlled incomplete/infeasible, not fabricated successful coverage. Actual result must be inspected; this is a target, not verified evidence.

## Interactive clarification (opt-in)

    uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60 --format json

If the supervisor needs clarification, answer with synthetic project details, such as a single vendor, catalog/cart/orders, mocked payments only and local development. Do not enter credentials or sensitive data. Blank answer or EOF stops, two answered rounds maximum. Clear requests may proceed without questions. Output reports clarification_rounds and pending questions; the final trace covers only its own run. This is a live scenario to verify in Phase 06, not precomputed evidence.

## Architecture comparison (default complete plans, Phase 01.6.2)
Run --sample or any feasible request with explicit capacity. A complete plan shows selected pattern, concrete stack, tradeoffs and two or three alternative patterns with advantages/disadvantages/rejection reasons. The alternatives are considered, not additional development work; do not infer empirical performance or cost from qualitative comparisons. A functional live demonstration passed; see VERIFICATION.

## Critical path and capacity-aware scope (Phase 01.6.3)
Ordinary --sample with explicit/default capacity shows computed critical path, tied-path count, slack and parallel start opportunities if complete. Ideal duration assumes unlimited parallel resources, not a calendar promise. If the proposed tasks already fit, no automatic removal is recorded. If only capacity is exceeded, the existing planner tool may select optional bundles within capacity, preserve protected work, and report actual removal/deferred IDs. Try --sample --capacity-hours 20 as an optional live evaluation; outcome depends on actual proposed estimates and dependencies, not fixed fixture. Incomplete is acceptable when no valid selection is available; never claim infeasibility solely from malformed output.

## Risk register (Phase 01.6.4)
Complete plans show Risk register and mitigation with qualitative risk ratings, evidence, assumptions and links to accepted tasks and requirements. Risk screening is rule-based and advisory; not a measured probability or security audit. Deferred-only features and rejected architecture alternatives are excluded from feature-specific checks. No extra work scheduled automatically. No new CLI flag. A functional live demonstration passed; see VERIFICATION.

## Optional independent Critic (Phase 01.6.5)

    uv run --locked python -m planforge.cli --sample --critic

    uv run --locked python -m planforge.cli --interactive --critic --request 'Plan an online store' --capacity-hours 60

The supervisor delegates actual native review of the latest validated candidate. If material findings require revision, it may delegate corrections within existing budgets, then revalidate and re-review. Complete output requires approving review of the exact selected plan; an incomplete run is not an approved plan. Advisory minor findings are shown in the accepted review. Default --sample retains three-agent behavior. Third live opt-in demonstration passed; see VERIFICATION. Actual live revise/re-review later passed under #70; broader semantic quality remains a Phase 06 target.

## Implemented observable execution and planned dashboard examples
Phase 01.7 is accepted; use the same synthetic task-manager input for detailed journal capture; inspect the actual persisted run and replay offline, not a precomputed conversation. Later UI (#11/#55/#56) shows real Activity, Conversations, Feedback, Plan, Metrics and history, with user clarification/cancellation and project save/continue. No new command or screenshot until implemented. See docs/PHASE_01_7.md and docs/PHASE_04.md. Never enter real secrets in example requests.

## Execution journal examples (Phase 01.7.2)
    uv run --locked python -m planforge.cli --sample --critic
    uv run --locked python -m planforge.cli --journal-list
    uv run --locked python -m planforge.cli --journal-show RUN_ID
    uv run --locked python -m planforge.cli --sample --journal-mode metadata

Use actual printed run ID for offline replay. Metadata mode omits observable messages and artifacts but keeps safe counters. Live results not precomputed; see docs/VERIFICATION.md. All three native advisory diagnostics were observed successfully in the final targeted run. Never share unreviewed private journal exports.

## Native local knowledge retrieval (Phase 02, accepted)
Use the bundled curated corpus or explicitly install the larger corpus once (see ../knowledge_sources/README.md). For a real provider example, keep requests for technical search as planning guidance, not product features:

    uv run --locked python -m planforge.cli --request 'Plan a small Python FastAPI task API with authentication, per-user CRUD, validation, tests and Docker Compose. Ask the Architect to search for dependency overrides, ownership authorization and startup health checks, as planning guidance only.' --capacity-hours 30 --critic

This is a sample input, not a claim that the model will retrieve every topic or that every citation supports its claim. Inspect native results and actual final source records; the previously accepted run and its semantic caveats are in PHASE_02.md.
