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
