# Knowledge sources — optional upstream documentation

This folder records where optional external technical documents come from. It contains the pinned source inventory and license notices, not the downloaded corpus. A clean checkout still works with the bundled knowledge base.

[Home](../README.md) · [Bundled knowledge](../knowledge_base/README.md) · [Evaluation](../docs/EVALUATION.md)

**Contents**

- [1. Corpus inventory and licenses](#section-1)
- [2. Technology and import architecture](#section-2)
  - [2.1. Import pipeline](#section-2-1)
- [3. Install the optional corpus](#section-3)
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

From the repository root, with the locked Python 3.12 environment synced:

    uv run --locked --offline python -m scripts.import_knowledge

The uv flag applies to dependency resolution, **not** to the explicit importer: this command needs HTTPS access to raw.githubusercontent.com. It does not need university VPN, a Lehmus key, or any LLM. No automatic import on CLI/UI/agent execution. Bounded eight-worker downloads, no redirects/proxies/credentials, exact Git blob/size verification, UTF-8 normalization, all notices, whole-corpus index validation and atomic installation. Files end up in git-ignored knowledge_base/imported/<collection>/; attribution.json maps each local document to original author, pinned URL, license, Git blob and normalized SHA-256. Local source text is adapted for headings/chunking, not synthesized by a model. Referenced images, includes and external code examples are not fetched. This is not a full rendered documentation mirror. The sidecar records the inventory check date, not independent review of every document. All original upstream license notices retained; CC BY-SA adaptations remain under CC BY-SA. Do not redistribute generated files without checking attribution, share-alike and other upstream requirements and third-party material.

The importer refuses to overwrite an installed corpus. For an authorized update, stop active runs, move the existing imported directory **outside** knowledge_base to a private backup, then rerun the importer and validate. Never place the backup inside knowledge_base, since it is a recursive index. A failure leaves the old curated corpus intact; no partial import is published. A crashed import may leave an ignored staging directory/lock; inspect after ensuring no import process is active before removing a stale lock. No auto-pruning, remote fetch from model or dynamic source URLs.

---

<a name="section-4"></a>
<a name="validation"></a>

## 4. Verify and benchmark the corpus

uv run --locked --offline python -m scripts.import_knowledge --check
    uv run --locked --offline python -m scripts.evaluate_retrieval --top-k 5

The evaluator verifies the installed inventory and local content digests first, then builds separate curated-only and combined indexes and records document/chunk/byte/vocabulary/posting counts, build time, query p50/p95, anchor Hit@K and MRR, actual returned IDs/URLs/scores for 40 topical queries and four negative probes. The curated-only benchmark excludes imported/; it intentionally contains topics absent from the demo corpus. Hand-selected expected document anchors are non-exhaustive and not a held-out human-labelled relevance dataset. Do not call them semantic precision or recall. The realistic unrelated negative probe may find incidental lexical overlap; investigate rather than forcing it to return empty. Compare results and inspect misses; choose ranking changes from evidence, not from volume alone. No provider calls for import/benchmark. Use a fresh process after importing, since indexes are immutable per run.

All retrieved content is untrusted data. The Architect's top_k, query and total tool/model/deadline limits are unchanged; local index limits increased with explicit bounds and sparse postings. Use actual native run evidence with imported IDs before accepting this expansion. No raw imported docs/journal files committed by default.

<a name="section-4-1"></a>
<a name="import-integrity-checks"></a>

### 4.1. Integrity checks

Offline --check now compares the original unchanged notice bytes with the pinned Git object and verifies normalized Markdown source identity/URL against the manifest in addition to the local sidecar hash. Normalized prose checksums are generated locally, not independent signatures of upstream text; the filesystem and sidecar remain operator-owned. No re-download required for an intact snapshot. The evaluator uses exact source document identity, rather than a chunk-ID prefix heuristic, and includes actual negative result IDs, source URLs and scores. The earlier published benchmark remains historical evidence; later runs use the same fixed labels and ranking.

---

<a name="section-5"></a>
<a name="troubleshooting-and-release-boundary"></a>

## 5. Troubleshooting and redistribution

A failed download/check must not publish a partial corpus or change the curated index. On mismatch, inspect the pinned revision and exact bytes; do not remove integrity checks. After a successful import, start a new process to construct a fresh index. The default Docker build includes no imported content. A public repository does not automatically grant redistribution permission for third-party source files or retrieved text retained in a demo journal. Review attribution and license obligations separately before any asset release. See [public release](../docs/PUBLIC_RELEASE.md).
