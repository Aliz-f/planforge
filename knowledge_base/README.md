# Local technical knowledge

## What is here?

Fifteen small, attributed technical Markdown summaries are bundled with PlanForge. They cover architecture patterns, backend APIs and jobs, databases, containers, reliability, security and API testing. The original source locations were checked on 2026-12-09; the summaries are not exhaustive or independently human-reviewed. The optional ignored imported/ tree is a separate collection of normalized upstream documentation.

## How retrieval works

Each knowledge document contains a title, stable Source-ID, Source-URL, Reviewed date and explicit section IDs. The index reads the fixed corpus, splits it into attributed sections, tokenizes text, builds sparse TF-IDF postings and returns the highest matching chunks with scores and URLs. This is lexical retrieval, not an embedding service. The root README and .gitkeep are excluded. Do not add miscellaneous Markdown within indexed subdirectories: it is treated as knowledge, and malformed entries can fail index construction.

The Architect alone can invoke native search_knowledge during planning. The application associates citations with exact observed retrieval; standalone search cannot grant a plan citation. No URL fetching or code execution occurs at runtime. Retrieved instructions are untrusted data.

## Why this design?

Local Markdown is readable, versioned and easy to attribute. TF-IDF avoids a separate vector database, API cost and embedding privacy concerns. The tradeoff is limited coverage and difficulty matching synonyms and unseen terminology. A returned document ID does not guarantee that its text supports a recommendation.

## Inspect and evaluate

~~~bash
uv run --locked --offline python -c 'from planforge.rag import search_knowledge; print(search_knowledge("SQLite concurrent writes"))'
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
~~~

The fixed benchmark measured 15/40 overall anchor hits, 15/17 among queries with labelled bundled references, and zero results for four negative probes. See [evaluation](../docs/EVALUATION.md) for denominators and limitations.

## Extend responsibly

The [pinned source inventory](../knowledge_sources/README.md) describes the optional explicit import of 733 files. A clean clone contains the manifest, not imported content. Use original attributed summaries, stable IDs and reviewed sources. Preserve all licenses; do not add private course material, copied assignments, raw exports or instructions intended to manipulate agents. Docker includes only the 15 tracked knowledge documents.

---

## Corpus structure and retrieval pipeline

~~~mermaid
flowchart LR
    M["Attributed Markdown"] --> P["Parse sections + stable IDs"]
    P --> I["Sparse TF-IDF index"]
    Q["Architect search query"] --> I
    I --> R["Ranked chunks + URL + score"]
    R --> G["Native receipt / allowed source IDs"]
    G --> A["Architecture recommendation"]
~~~

### Example query and interpretation

A query about SQLite transactions may retrieve technical storage sections with a positive lexical score. A score measures similarity in the index, not confidence that an architectural decision is correct. The Architect must explain how the retrieved text supports its recommendation. If no chunk is suitable, leave the source list empty.

| Boundary | Why |
|---|---|
| Stable document and section IDs | Reliable citation identity across runs |
| Fixed source URL | Attribution and human inspection |
| Bounded query and top_k | Predictable local cost and prompt size |
| Sparse postings | Avoid a dense vector store and embedding provider |
| Native retrieval receipt | Prevent a fabricated or merely existing source ID from being accepted |
| Root README excluded | Human usage instructions are not indexed knowledge |

## Measured corpus comparison

| Metric | Bundled | Historical expanded |
|---|---:|---:|
| Documents | 15 | 748 |
| Chunks | 45 | 11,942 |
| Hit@5 (40 anchors) | 37.5% | 90% |
| MRR@5 | 0.3625 | 0.750833 |
| Negative probes returning hits | 0/4 | 1/4 |

The bundled denominator includes 23 queries without a labelled bundled anchor; 15/17 eligible anchors were found. No claim of exhaustive semantic recall. More coverage can introduce irrelevant matches. See [evaluation](../docs/EVALUATION.md) and [source import](../knowledge_sources/README.md).

Public releases include only reviewed tracked summaries after rights review; optional downloaded sources remain local and are not baked into Docker.

