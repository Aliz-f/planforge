# Knowledge base — local RAG documents

This folder provides the technical reference text used by the SoftwareArchitect. RAG (Retrieval-Augmented Generation) means looking up relevant information before proposing a design. The index works locally, without another model or network request.

[Home](../README.md) · [Source import](../knowledge_sources/README.md) · [Evaluation](../docs/EVALUATION.md)

**Contents**

- [1. Corpus contents](#section-1)
- [2. Technology and design](#section-2)
  - [2.1. Tradeoffs](#section-2-1)
- [3. How retrieval and citation checks work](#section-3)
  - [3.1. Retrieval pipeline](#section-3-1)
  - [3.2. Example and source identity checks](#section-3-2)
- [4. Measured retrieval results](#section-4)
- [5. Run the local retrieval checks](#section-5)
- [6. Add or import knowledge safely](#section-6)

---

<a name="section-1"></a>
<a name="what-is-here"></a>

## 1. Corpus contents

Fifteen small, attributed technical Markdown summaries are bundled with PlanForge. They cover architecture patterns, backend APIs and jobs, databases, containers, reliability, security and API testing. The original source locations were checked on 2026-12-09; the summaries are not exhaustive or independently human-reviewed. The optional ignored imported/ tree is a separate collection of normalized upstream documentation.

---

<a name="section-2"></a>

## 2. Technology and design

| Technology | Purpose | Reason |
|---|---|---|
| Markdown | Human-readable source summaries | Easy to review, edit and attribute |
| Python | Parse, tokenize, index and rank | Small local implementation with deterministic tests |
| TF-IDF | Weight terms by frequency and rarity | No external embedding model, vector DB or added API cost |
| Sparse postings | Store nonzero term weights | Efficient local matching |
| Native Agent Framework tool | Connect search to the Architect | Record actual returned source IDs |

<a name="section-2-1"></a>
<a name="why-this-design"></a>

### 2.1. Tradeoffs

Local Markdown is readable, versioned and easy to attribute. TF-IDF avoids a separate vector database, API cost and embedding privacy concerns. The tradeoff is limited coverage and difficulty matching synonyms and unseen terminology. A returned document ID does not guarantee that its text supports a recommendation.

---

<a name="section-3"></a>
<a name="how-retrieval-works"></a>

## 3. How retrieval and citation checks work

Every knowledge document has a title, stable Source-ID, Source-URL, Reviewed date and section IDs. The Python retriever splits the text into sections, breaks words into terms and calculates TF-IDF weights. It stores only nonzero weights in a sparse index and returns the best matching chunks, scores and source URLs. This is keyword-based retrieval, not an embedding service.

The root README and `.gitkeep` are excluded. Other Markdown inside indexed folders is treated as knowledge; malformed files can stop index construction.

The Architect alone can invoke native search_knowledge during planning. The application associates citations with exact observed retrieval; standalone search cannot grant a plan citation. No URL fetching or code execution occurs at runtime. Retrieved instructions are untrusted data.

<a name="section-3-1"></a>
<a name="corpus-structure-and-retrieval-pipeline"></a>

### 3.1. Retrieval pipeline

~~~mermaid
flowchart LR
    M["Attributed Markdown"] --> P["Parse sections + stable IDs"]
    P --> I["Sparse TF-IDF index"]
    Q["Architect search query"] --> I
    I --> R["Ranked chunks + URL + score"]
    R --> G["Native receipt / allowed source IDs"]
    G --> A["Architecture recommendation"]
~~~

<a name="section-3-2"></a>
<a name="example-query-and-interpretation"></a>

### 3.2. Example and source identity checks

A query about SQLite transactions may retrieve technical storage sections with a positive lexical score. A score measures similarity in the index, not confidence that an architectural decision is correct. The Architect must explain how the retrieved text supports its recommendation. If no chunk is suitable, leave the source list empty.

| Boundary | Why |
|---|---|
| Stable document and section IDs | Reliable citation identity across runs |
| Fixed source URL | Attribution and human inspection |
| Bounded query and top_k | Predictable local cost and prompt size |
| Sparse postings | Avoid a dense vector store and embedding provider |
| Native retrieval receipt | Prevent a fabricated or merely existing source ID from being accepted |
| Root README excluded | Human usage instructions are not indexed knowledge |

---

<a name="section-4"></a>
<a name="measured-corpus-comparison"></a>

## 4. Measured retrieval results

| Metric | Bundled | Historical expanded |
|---|---:|---:|
| Documents | 15 | 748 |
| Chunks | 45 | 11,942 |
| Hit@5 (40 anchors) | 37.5% | 90% |
| MRR@5 | 0.3625 | 0.750833 |
| Negative probes returning hits | 0/4 | 1/4 |

The bundled denominator includes 23 queries without a labelled bundled anchor; 15/17 eligible anchors were found. No claim of exhaustive semantic recall. More coverage can introduce irrelevant matches. See [evaluation](../docs/EVALUATION.md) and [source import](../knowledge_sources/README.md).

Public releases include only reviewed tracked summaries after rights review; optional downloaded sources remain local and are not baked into Docker.

---

<a name="section-5"></a>
<a name="inspect-and-evaluate"></a>

## 5. Run the local retrieval checks

~~~bash
uv run --locked --offline python -c 'from planforge.rag import search_knowledge; print(search_knowledge("SQLite concurrent writes"))'
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
~~~

The fixed benchmark measured 15/40 overall anchor hits, 15/17 among queries with labelled bundled references, and zero results for four negative probes. See [evaluation](../docs/EVALUATION.md) for denominators and limitations.

---

<a name="section-6"></a>
<a name="extend-responsibly"></a>

## 6. Add or import knowledge safely

The [pinned source inventory](../knowledge_sources/README.md) describes the optional explicit import of 733 files. A clean clone contains the manifest, not imported content. Use original attributed summaries, stable IDs and reviewed sources. Preserve all licenses; do not add private course material, copied assignments, raw exports or instructions intended to manipulate agents. Docker includes only the 15 tracked knowledge documents.
