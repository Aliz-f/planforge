# Scripts — operator and maintenance commands

The scripts in this folder are local maintenance tools. Run them from the repository root using the locked uv environment. They are not available to the AI agents. Most are offline; provider diagnostics and the explicit knowledge importer require network access.

[Home](../README.md) · [Tests](../tests/README.md) · [Deployment](../docs/DEPLOYMENT.md)

**Contents**

- [1. Technology and execution model](#section-1)
  - [1.1. Maintenance workflow and command map](#section-1-1)
- [2. Knowledge and provider utilities](#section-2)
- [3. Build and integration checks](#section-3)
- [4. Demo seed tools](#section-4)
- [5. History-preserving Git maintenance](#section-5)
- [6. Common offline commands](#section-6)
- [7. Release and privacy rules](#section-7)

---

<a name="section-1"></a>

## 1. Technology and execution model

| Technology | Responsibility |
|---|---|
| Python 3.12 / uv | Run maintenance commands in the same locked environment as the application |
| SQLite | Read and verify isolated demo copies |
| Native SDK fixtures | Exercise real callbacks against controlled provider responses |
| Git | Inspect tracked paths, history and exact integration references |
| Docker / Compose | Verify images, containers, volumes and restart behavior |
| npm / Chromium | Check the actual frontend and browser boundary |

These tools run only when an operator or CI calls them. They do not give an agent arbitrary filesystem or network access.

<a name="section-1-1"></a>
<a name="operator-workflow-map"></a>

### 1.1. Maintenance workflow and command map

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

---

<a name="section-2"></a>
<a name="knowledge-and-provider"></a>

## 2. Knowledge and provider utilities

| Script | Purpose | Network / write behavior |
|---|---|---|
| smoke_test.py | Native text, function and nested agent compatibility | Real provider; requires key/VPN |
| provider_diagnostics.py | Safe classified provider probes | Real provider when invoked; sanitized summaries |
| import_knowledge.py | Download and verify pinned upstream documents | Explicit public HTTPS; installs ignored corpus atomically; --check verifies existing |
| evaluate_retrieval.py | Fixed document-anchor benchmark | Local only; --curated-only needs no import |

Do not repeat blocked live experiments to obtain a successful result. Current live limitations are in [evaluation](../docs/EVALUATION.md).

---

<a name="section-3"></a>
<a name="build-and-verification"></a>

## 3. Build and integration checks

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

---

<a name="section-4"></a>
<a name="private-demo-data"></a>

## 4. Demo seed tools

`prepare_demo_seed.py` is called by `bash start.sh --demo` before Docker startup. It uses host Python 3.11+ and setfacl, prefers an explicit seed or verified cache, then the pinned local archive or fixed GitHub Release. It checks hashes and safely extracts only the three known files; the container independently verifies the recorded evidence. Normal startup does not invoke it.

generate_demo_samples.py creates real provider samples only with explicit operator approval. It also installs an existing reviewed seed in a fresh isolated workspace. verify_demo_seed.py validates a completed seed without generating plans. verify_demo_readback.py compares an existing local demo against the original reviewed seed using GET only. browser_acceptance.py guides a human through real UI actions and checks evidence; it never submits a write or model request itself. These are not required to start a new empty application.

Read [demo samples](../docs/DEMO_SAMPLES.md) before using any seed. Do not redistribute raw databases or rerun successful generation merely for evidence.

---

<a name="section-5"></a>
<a name="git-maintenance"></a>

## 5. History-preserving Git maintenance

`prune_integrated_branches.py` is a dry-run tool for the operator. It checks a fixed list of historical branches against the expected remote, exact commit tips and merge ancestry. Actual deletion requires separate approval. This is not a general branch cleanup command. See [branch history](../docs/BRANCH_HISTORY.md).

---

<a name="section-6"></a>
<a name="common-commands"></a>

## 6. Common offline commands

~~~bash
uv run --locked --offline python -m scripts.audit_repository
uv run --locked --offline python -m scripts.export_web_openapi --check
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
~~~

---

<a name="section-7"></a>
<a name="release-and-maintenance"></a>

## 7. Release and privacy rules

Release is manual: verify the exact commit, review history and sample privacy/licensing, package approved files, attach them to a draft release and test the download. See [public release](../docs/PUBLIC_RELEASE.md). The existing sample verifier does not approve redistribution or generate a new public-safe seed. Never upload raw diagnostic output in an issue. Only the operator or CI may call maintenance scripts.
