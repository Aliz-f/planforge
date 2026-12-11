# Example requests and CLI workflows

These are synthetic inputs, not prerecorded outputs. Run from the repository root after uv sync --locked. Real planning requires a local Lehmus key and working university network/VPN. A complete run is not guaranteed. The current live evaluation stop rule is documented in [evaluation](../docs/EVALUATION.md); the following are usage examples, not required repeat experiments.

## Existing sample workspace

For offline browsing of actual historical projects, see [the five recorded sample projects and demo Docker mode](../docs/DEMO_SAMPLES.md). The original sample seed requires an authorized local copy and is not distributed in the repository. The CLI --sample option below is a new live planning request, not a load of this historical sample workspace.

## Basic planning

~~~bash
uv run --locked python -m planforge.cli --sample
uv run --locked python -m planforge.cli --request "Plan a local inventory app with product CRUD, CSV export and basic tests. Charts are optional." --capacity-hours 20
~~~

The sample is a solo task manager with 30h default effort. Specify mandatory work and constraints clearly. Optional requirements may be deferred if the actual candidate exceeds capacity. The result includes a computed dependency schedule and a risk register; these are advisory.

## Optional Critic and clarification

~~~bash
uv run --locked python -m planforge.cli --sample --critic
uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60
~~~

Clarification is opt-in, at most two answered rounds for eligible standalone requests. Blank answer or EOF stops. The Critic must approve the exact final validated candidate for completion in that mode. It is not a guarantee of semantic quality.

## Export and history

~~~bash
mkdir -p outputs
uv run --locked python -m planforge.cli --sample --format json --output outputs/task-manager.json
uv run --locked --offline python -m planforge.cli --journal-list
uv run --locked --offline python -m planforge.cli --journal-show RUN_ID --output outputs/run.json
~~~

Choose a new filename; generated exports stay private and ignored. JSON includes rendered Markdown. History inspection is offline and does not restore save authority.

## Persistent project

~~~bash
uv run --locked --offline python -m planforge.cli --project-create example --project-name "Example"
uv run --locked --offline python -m planforge.cli --project-list
uv run --locked python -m planforge.cli --project example --sample --critic --save
uv run --locked --offline python -m planforge.cli --project-show example --revision 1
~~~

Use an unused ID. If an eligible result completes, review it and type SAVE. A new accepted revision does not overwrite the old version. Use --project example with a new request to continue the latest revision; preserve prior requirements and architecture. Do not combine selected-project planning with unsupported interactive/automatic recovery.

## Offline preflight

~~~bash
uv run --locked --offline python -m planforge.cli --request "Build a task manager"
~~~

Missing explicit capacity yields a controlled incomplete result without a provider call. To test real operational behavior offline, use the [test suite](../tests/README.md), not a live failing request. Fixed semantic evaluation inputs and reference methodology are in [evaluation cases](../docs/EVALUATION_CASES.md).
