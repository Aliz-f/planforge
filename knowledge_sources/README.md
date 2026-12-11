# Knowledge sources — optional upstream documentation

This folder records where optional external technical documents come from. It contains the pinned source inventory and license notices, not the downloaded corpus. A clean checkout still works with the bundled knowledge base.

[Home](../README.md) · [Bundled knowledge](../knowledge_base/README.md) · [Evaluation](../docs/EVALUATION.md)

**Contents**

- [1. Corpus inventory and licenses](#section-1)
- [2. Technology and import architecture](#section-2)
  - [2.1. Import pipeline](#section-2-1)
- [3. Install the optional corpus](#section-3)
  - [3.1. What the importer does](#section-3-1)
  - [3.2. Update an existing import](#section-3-2)
- [4. Verify and benchmark the corpus](#section-4)
  - [4.1. Integrity checks](#section-4-1)
- [5. Troubleshooting and redistribution](#section-5)

---

<a name="section-1"></a>

## 1. Corpus inventory and licenses

This is the pinned **source inventory**, not the downloaded corpus. The 733 selected source files contain 11,631,308 bytes in upstream Git tree metadata (plus 13 license/author notices; total 11,801,924 source bytes). 10 collections. The original 15 curated documents remain tracked. Owner's successful verified import on 2026-12-09 measured 748 indexed documents, 11,942 chunks, 11,751,746 indexed bytes, 90% document-anchor Hit@5, MRR .750833 and 1.819 ms median query latency. Native imported-source gate passed. See [evaluation](../docs/EVALUATION.md) for measurements and misses. A fresh clone still requires local import.

| Collection | Selected documents | License (upstream notice checked) |
|---|---:|---|
| OWASP Cheat Sheet Series | 138 | CC BY-SA 4.0 |
| Kubernetes English concepts | 121 | CC BY 4.0 |
| Docker Engine/Compose/build | 131 | Apache 2.0 |
| FastAPI tutorial/advanced/deployment | 89 | MIT |
| Flask guidance | 45 | BSD-3-Clause |
| SQLAlchemy ORM/Core/tutorial | 72 | MIT |
| Python 3.12 stdlib/how-to | 66 | PSF-2.0 plus upstream notices |
| Google engineering practices | 10 | CC BY 3.0 |
| OpenTelemetry docs | 50 | CC BY 4.0; code notice included |
| Microsoft API Guidelines | 11 | CC BY 4.0 |

Manifest entries are exact Git commits, document paths, Git blob IDs and sizes. These are selected repository snapshots; most are not pinned product releases. Paths are scoped to substantive technical documentation, excluding releases, installation marketing, most indexes and translations. The source inventory and upstream notices were checked during development. Microsoft Architecture Center and AWS Well-Architected snapshots were not imported. Coverage is biased toward Python, security and container infrastructure; architecture patterns, frontend, non-Python stacks, requirements/estimation and broader databases need additional reviewed collections. No individual review of all files or semantic accuracy is claimed.

---

<a name="section-2"></a>

## 2. Technology and import architecture

| Technology | Purpose | Why |
|---|---|---|
| Pinned Git commit/blob IDs | Identify exact upstream source | Reproduce and verify the same content |
| HTTPS | Explicit download by the operator | No runtime agent web access |
| Python importer | Bounded parallel fetch, normalize and verify | One reproducible process for all collections |
| SHA-256 and original notice bytes | Verify normalized local inventory and original notices | Detect accidental changes and retain attribution |
| Staged directory | Install the complete verified corpus atomically | Avoid publishing partially downloaded knowledge |

<a name="section-2-1"></a>
<a name="how-source-importing-differs-from-runtime-rag"></a>

### 2.1. Import pipeline

~~~mermaid
flowchart TD
    M["Pinned manifest + upstream notices"] --> D["Explicit operator HTTPS download"]
    D --> V["Git blob, size, source and license checks"]
    V --> N["Normalize headings and attribution"]
    N --> S["Validate entire staged corpus"]
    S --> A["Atomic installation into ignored imported/"]
    A --> I["New local runtime index"]
    I --> R["Architect search_knowledge"]
~~~

The operator controls source acquisition. The model cannot ask the importer to visit an arbitrary URL. A source change is a deliberate manifest review, not a dynamic web search. All normal planning uses local indexed text.

| File / location | Role |
|---|---|
| Tracked manifest and notices | Frozen upstream source identity and terms |
| knowledge_base/imported/ | Local ignored normalized documents and attribution sidecar |
| scripts/import_knowledge.py | Explicit fetch and verification |
| scripts/evaluate_retrieval.py | Reproducible fixed anchor benchmark |
| planforge/rag.py | Local index and ranking |

---

<a name="section-3"></a>
<a name="setup"></a>

## 3. Install the optional corpus

Run from the repository root, after syncing the locked Python 3.12 environment:

~~~bash
uv run --locked --offline python -m scripts.import_knowledge
~~~

Here `--offline` applies to uv dependency resolution. The importer itself needs HTTPS access to raw.githubusercontent.com. It does not need a Lehmus key, VPN or LLM.

<a name="section-3-1"></a>

### 3.1. What the importer does

| Step | Implementation |
|---|---|
| Download | At most eight workers; no redirects, ambient proxies or credentials |
| Verify | Check each pinned Git blob and byte size |
| Normalize | Convert UTF-8 source to attributed Markdown with section headings |
| Preserve rights | Copy original notices and record author, pinned URL, license and hashes in attribution.json |
| Validate | Build the complete staged index before publishing |
| Install | Atomically publish to ignored knowledge_base/imported/<collection>/ |

The normalized source is adapted for headings and chunking, not synthesized by a model. Images, includes and external code examples are not fetched. This is not a full rendered documentation mirror. The recorded date describes the inventory check, not an independent review of every document. All original notices are retained; CC BY-SA adaptations remain under CC BY-SA.

<a name="section-3-2"></a>

### 3.2. Update an existing import

The importer refuses to overwrite an installed corpus. For an authorized update:

1. Stop active runs.
2. Move the old imported directory to a private backup **outside** knowledge_base/.
3. Run the importer and verify the new corpus.
4. Start a new application process to build a fresh index.

Do not put the backup inside knowledge_base/ because its index is recursive. Failure leaves the bundled corpus intact and does not publish a partial import. After a crash, inspect any ignored staging directory/lock only after confirming that no import process is active. There is no automatic pruning or model-controlled download.

---

<a name="section-4"></a>
<a name="validation"></a>

## 4. Verify and benchmark the corpus

~~~bash
uv run --locked --offline python -m scripts.import_knowledge --check
uv run --locked --offline python -m scripts.evaluate_retrieval --top-k 5
~~~

The evaluator verifies the installed inventory and local hashes. It builds separate bundled-only and expanded indexes, using the fixed 40 topical queries and four negative probes.

| Measurement | What it tells you |
|---|---|
| Documents, chunks, bytes, vocabulary and postings | Index size and coverage |
| Build time and query p50/p95 | Local indexing and retrieval cost |
| Hit@K | Fraction of queries with at least one labelled document in the top K results |
| MRR | Mean reciprocal rank of the first matching labelled document; misses count as zero |
| Actual IDs, URLs and scores | Inspect matches, misses and irrelevant results |

The bundled-only dataset includes topics absent from the bundled corpus. Its labelled document anchors are non-exhaustive, not independent human relevance labels. These metrics are not exhaustive semantic precision/recall. An unrelated query may match incidental terms; investigate rather than changing the benchmark to hide the result. Import and evaluation make no provider calls. Use a fresh process after importing.

Retrieved text is always untrusted data. Query length, top_k, tool/model budgets and deadlines remain bounded. Sparse index limits permit the explicit expanded corpus, not arbitrary growth. Use actual native retrieved IDs before claiming live imported-source evidence. Raw imported documents and journals remain untracked.

<a name="section-4-1"></a>
<a name="import-integrity-checks"></a>

### 4.1. Integrity checks

Offline --check now compares the original unchanged notice bytes with the pinned Git object and verifies normalized Markdown source identity/URL against the manifest in addition to the local sidecar hash. Normalized prose checksums are generated locally, not independent signatures of upstream text; the filesystem and sidecar remain operator-owned. No re-download required for an intact snapshot. The evaluator uses exact source document identity, rather than a chunk-ID prefix heuristic, and includes actual negative result IDs, source URLs and scores. The earlier published benchmark remains historical evidence; later runs use the same fixed labels and ranking.

---

<a name="section-5"></a>
<a name="troubleshooting-and-release-boundary"></a>

## 5. Troubleshooting and redistribution

A failed download/check must not publish a partial corpus or change the curated index. On mismatch, inspect the pinned revision and exact bytes; do not remove integrity checks. After a successful import, start a new process to construct a fresh index. The default Docker build includes no imported content. A public repository does not automatically grant redistribution permission for third-party source files or retrieved text retained in a demo journal. Review attribution and license obligations separately before any asset release. See [public release](../docs/PUBLIC_RELEASE.md).
