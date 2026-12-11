# Examples — practical planning workflows

Use these examples to learn what PlanForge accepts and returns. They are example inputs, not recorded successful outputs. Run from the repository root after `uv sync --locked`. A new plan needs a local Lehmus key and working university network/VPN. The CLI uses the same native agents, validation and SQLite storage as the web app. The current [live evaluation stop rule](../docs/EVALUATION.md) still applies to repeating evaluation experiments.

[Home](../README.md) · [Sample guide](../docs/DEMO_SAMPLES.md) · [Agent reference](../docs/AGENT_REFERENCE.md)

**Contents**

- [1. Choose an example mode](#section-1)
  - [1.1. Browse recorded sample projects](#section-1-1)
- [2. Generate a standalone plan](#section-2)
- [3. Choose optional planning modes](#section-3)
- [4. Create and continue a saved project](#section-4)
  - [4.1. Example revision progression](#section-4-1)
- [5. Export and inspect history](#section-5)
- [6. Understand the result](#section-6)
- [7. Check missing input offline](#section-7)
- [8. Download recorded sample assets](#section-8)

---

<a name="section-1"></a>

## 1. Choose an example mode

| Mode | Provider key? | What happens |
|---|---|---|
| Historical Docker demo | No for browsing | Open an approved existing seed and read recorded plans |
| CLI `--sample` | Yes | Start a new native planning request |
| CLI explicit request | Yes | Generate a new plan with your stated effort capacity |
| Offline history/preflight | No | Inspect existing records or check a missing-input path |

<a name="section-1-1"></a>
<a name="existing-sample-workspace"></a>

### 1.1. Browse recorded sample projects

For offline browsing of actual historical projects, see [the five recorded sample projects and demo Docker mode](../docs/DEMO_SAMPLES.md). Use bash start.sh --demo to prepare the pinned archive from a local cache/file or the published private GitHub Release (authorized access required). The original sample seed is not tracked in the repository. The CLI --sample option below is a new live planning request, not a load of this historical sample workspace.

---

<a name="section-2"></a>
<a name="basic-planning"></a>

## 2. Generate a standalone plan

~~~bash
uv run --locked python -m planforge.cli --sample
uv run --locked python -m planforge.cli --request "Plan a local inventory app with product CRUD, CSV export and basic tests. Charts are optional." --capacity-hours 20
~~~

The sample is a solo task manager with 30h default effort. Specify mandatory work and constraints clearly. Optional requirements may be deferred if the actual candidate exceeds capacity. The result includes a computed dependency schedule and a risk register; these are advisory.

---

<a name="section-3"></a>
<a name="optional-critic-and-clarification"></a>

## 3. Choose optional planning modes

~~~bash
uv run --locked python -m planforge.cli --sample --critic
uv run --locked python -m planforge.cli --interactive --request "Plan an online store" --capacity-hours 60
~~~

Clarification is opt-in, at most two answered rounds for eligible standalone requests. Blank answer or EOF stops. The Critic must approve the exact final validated candidate for completion in that mode. It is not a guarantee of quality of the proposed plan.

---

<a name="section-4"></a>
<a name="persistent-project"></a>

## 4. Create and continue a saved project

~~~bash
uv run --locked --offline python -m planforge.cli --project-create example --project-name "Example"
uv run --locked --offline python -m planforge.cli --project-list
uv run --locked python -m planforge.cli --project example --sample --critic --save
uv run --locked --offline python -m planforge.cli --project-show example --revision 1
~~~

Use an unused ID. If an eligible result completes, review it and type SAVE. A new accepted revision does not overwrite the old version. Use --project example with a new request to continue the latest revision; preserve prior requirements and architecture. Do not combine selected-project planning with unsupported interactive/automatic recovery.

<a name="section-4-1"></a>
<a name="example-progression-through-saved-project-revisions"></a>

### 4.1. Example revision progression

~~~mermaid
flowchart LR
    A["Revision 0: empty"] --> B["Revision 1: create/list tasks"]
    B --> C["Revision 2: mandatory keyword search"]
    C --> D["Compare exact snapshots"]
~~~

This is the Task manager sample's requested progression. It demonstrates how earlier requirements remain while new work is added. A real accepted revision still depends on actual model output and validation; the diagram is not a guarantee of success. The original seed additionally contains library, inventory and support-desk projects with longer revision histories.

---

<a name="section-5"></a>
<a name="export-and-history"></a>

## 5. Export and inspect history

~~~bash
mkdir -p outputs
uv run --locked python -m planforge.cli --sample --format json --output outputs/task-manager.json
uv run --locked --offline python -m planforge.cli --journal-list
uv run --locked --offline python -m planforge.cli --journal-show RUN_ID --output outputs/run.json
~~~

Choose a new filename; generated exports stay private and ignored. JSON includes rendered Markdown. History inspection is offline and does not restore save authority.

---

<a name="section-6"></a>
<a name="reading-a-result"></a>

## 6. Understand the result

| Field / view | What to check |
|---|---|
| status | complete, incomplete, infeasible or error |
| requirements | All explicit musts and optional scope recorded |
| architecture | Selected design, rationale, alternatives and actual references |
| tasks | IDs, dependencies, estimates and concrete acceptance criteria |
| validation | Application-owned structural consistency and capacity |
| critic_review | Exact optional review; not a guarantee |
| reason / next_action | Truthful noncomplete explanation and suggested action |

For a failed run, do not treat empty final arrays as proof no native work occurred. Inspect the diagnostic run. For a public user who has no provider access, offline tests and any separately approved demo release are the appropriate ways to inspect behavior.

---

<a name="section-7"></a>
<a name="offline-preflight"></a>

## 7. Check missing input offline

~~~bash
uv run --locked --offline python -m planforge.cli --request "Build a task manager"
~~~

Missing explicit capacity yields a controlled incomplete result without a provider call. To test real operational behavior offline, use the [test suite](../tests/README.md), not a live failing request. Fixed semantic evaluation inputs and reference methodology are in [evaluation cases](../docs/EVALUATION_CASES.md).

---

<a name="section-8"></a>
<a name="obtain-samples-when-published"></a>

## 8. Download recorded sample assets

The normal checkout works without private data. Authorized readers can use the existing pinned sample release. Follow [release download](../docs/PUBLIC_RELEASE.md#5-reader-workflow-after-an-approved-asset-is-published) and [demo setup](../docs/DEMO_SAMPLES.md); authenticate gh for the private repository. Public redistribution remains subject to review.
