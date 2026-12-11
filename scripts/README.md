# Operator and maintenance scripts

Run these utilities from the repository root with the locked uv environment. They are trusted local operator commands, not functions an AI agent can invoke. Some need Docker, npm or an explicitly configured provider; most are offline.

## Knowledge and provider

| Script | Purpose | Network / write behavior |
|---|---|---|
| smoke_test.py | Native text, function and nested agent compatibility | Real provider; requires key/VPN |
| provider_diagnostics.py | Safe classified provider probes | Real provider when invoked; sanitized summaries |
| import_knowledge.py | Download and verify pinned upstream documents | Explicit public HTTPS; installs ignored corpus atomically; --check verifies existing |
| evaluate_retrieval.py | Fixed document-anchor benchmark | Local only; --curated-only needs no import |

Do not repeat blocked live experiments to obtain a successful result. Current live limitations are in [evaluation](../docs/EVALUATION.md).

## Build and verification

| Script | Purpose |
|---|---|
| audit_repository.py | Tracked-path hygiene, package allowlist, compile and startup syntax |
| export_web_openapi.py | Generate/check the machine-readable API contract |
| test_web_frontend_transport.py | Actual isolated local HTTP transport and compiled UI boundary |
| docker_image_smoke.py | Image and runtime allowlist checks |
| docker_compose_smoke.py | Disposable Compose workspace/volume checks |
| docker_lifecycle_smoke.py | Native execution, save and signal/recovery acceptance |
| docker_native_fixture.py | Offline native test provider fixture used by container acceptance |

The offline fixture tests exercise the real application against controlled responses, not a real Lehmus model. Do not run disposable cleanup against your normal workspace.

## Private demo data

generate_demo_samples.py creates real provider samples only with explicit operator approval. It also installs an existing reviewed seed in a fresh isolated workspace. verify_demo_seed.py validates a completed seed without generating plans. verify_demo_readback.py compares an existing local demo against the original reviewed seed using GET only. browser_acceptance.py guides a human through real UI actions and checks evidence; it never submits a write or model request itself. These are not required to start a new empty application.

Read [demo samples](../docs/DEMO_SAMPLES.md) before using any seed. Do not redistribute raw databases or rerun successful generation merely for evidence.

## Git maintenance

prune_integrated_branches.py is an operator-only dry-run tool for an explicitly recorded historical ref inventory. It validates expected remote, exact tips and merge ancestry before any separately authorized deletion. It is not a general branch cleanup command. See [branch history](../docs/BRANCH_HISTORY.md).

## Common commands

~~~bash
uv run --locked --offline python -m scripts.audit_repository
uv run --locked --offline python -m scripts.export_web_openapi --check
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
~~~

---

## Operator workflow map

~~~mermaid
flowchart TD
    A["Clean clone + locked install"] --> B["Repository audit and offline tests"]
    B --> C["Build / schema / browser checks"]
    B --> R["Curated retrieval benchmark"]
    A --> I["Optional explicit knowledge import"]
    I --> R
    A --> S["Optional provider smoke (real calls)"]
    A --> D["Existing reviewed sample"]
    D --> V["Offline seed verifier"]
    V --> M["Separate demo Docker workspace"]
    M --> G["GET-only readback"]
~~~

| Goal | Command from repository root | Side effects |
|---|---|---|
| Inspect package hygiene | uv run --locked --offline python -m scripts.audit_repository | Reads tracked source and checks compile/shell syntax |
| Verify API snapshot | uv run --locked --offline python -m scripts.export_web_openapi --check | Reads and compares generated contract |
| Measure bundled retrieval | uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3 | Local benchmark output only |
| Verify an existing import | uv run --locked --offline python -m scripts.import_knowledge --check | Local inventory checks |
| Verify existing samples | uv run --locked --offline python -m scripts.verify_demo_seed --seed PATH | Disposable private verification copies; source unchanged |
| Compare running demo | uv run --locked --offline python -m scripts.verify_demo_readback --seed PATH | GET-only; requires original unmodified initialized demo |
| Check launcher options | bash start.sh --help | Prints usage |

Replace PATH with an actual authorized local seed. No real provider call is required for these checks. Do not confuse the CLI uv --offline dependency flag with an explicitly networked importer or smoke script.

## Release and maintenance

The public release workflow is intentionally manual: verify exact candidate, review historical content and sample privacy/licensing, package only approved files, attach to draft release and test download. See [public release](../docs/PUBLIC_RELEASE.md). The existing sample verifier does not approve redistribution or generate a new public-safe seed. Never upload raw diagnostic output in an issue. Keep all maintenance scripts operator-only.

