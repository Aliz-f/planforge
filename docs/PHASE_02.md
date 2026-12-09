# Phase 02 — technical retrieval

## P02-01 specification (2026-12-09)

Issue #6; baseline 20f3338270bce7e64f4961a362da529a7504262a. Alireza confirmed ownership of unclaimed work until explicitly delegated to a teammate. Issue #7 is a separate native integration gate.

### Contract

Preserve search_knowledge(query: str, top_k: int = 3) -> list[dict] and exact {id,text,source,score} results. Score is finite cosine similarity in [0,1], not confidence or factual accuracy. Reject non-string or >1000-character queries and non-int (including bool) or out-of-range top_k (1–10); whitespace and no relevant matches return []. Validate arguments even when empty. Use a lazy default snapshot for the standalone function; construct KnowledgeRetriever.from_settings(settings) once at trusted composition for future native integration, passing settings.rag_top_k explicitly for omitted arguments. No environment reads in retriever, no network, writes, agent/framework or model calls, no hot reload. Search returns fresh dictionaries.

### Corpus and chunking

Original English technical summaries attributed to checked primary documentation; no assignment code or private information. UTF-8 documents: title "# Title", followed by Source-ID, Source-URL (HTTPS without credentials/query/fragment), Reviewed (ISO date), then one or more "## Heading {#section-id}" sections with nonblank body. Document and section IDs lower ASCII alphanumerics/hyphens, max 28/24 chars respectively; reject duplicates and generated collisions. README.md and .gitkeep at root excluded. Bound heading/title to 160 chars. Split sections by paragraphs/whitespace, hard split long tokens; include title and heading in each chunk, max 2000 chars, no overlap. Stable document-section IDs, add -p01 etc when splitting; ID max 64. Changed/split sections may change part IDs; content version is separate from ID.

Trusted local directory only; from_settings rechecks lexical repository knowledge_base root and containment, rejects symlinks (including ancestors), regular files only, no query-derived paths. Explicit trusted fixture directory permitted for standalone tests. Bounds: 64 documents, 64 KiB each, 1 MiB aggregate, 256 inspected entries, depth 4, 256 chunks. Bounded reads, sorted paths, no partial index on invalid data. Missing directory raises KnowledgeUnavailableError; malformed/unsafe/oversized corpus raises KnowledgeCorpusError, both fixed diagnostic codes without raw content or paths. Empty directory is valid and searches return []. Assumes operator-owned filesystem, not concurrent adversarial mutation.

### Ranking

Standard library; casefold and tokenize ASCII letters/digits, fixed stopwords; raw TF, smoothed IDF ln((N+1)/(DF+1))+1, L2 normalization, cosine, vocabulary shared with query, sorted terms and stable descending score then ascending ID. Initial inclusive relevance floor 0.15; test labelled queries, record misses, do not claim semantic recall or calibrated threshold. No stemming or synonym expansion. No new dependency/settings; keep uv lock.

### Verification gates

Offline unit and curated-query tests for contract, boundaries/types, deterministic ranking/ties, numeric scores, no results, stable IDs, bounded chunking, malformed metadata, missing/empty corpus, symlinks/special files, limits, fresh result dictionaries, snapshot reuse, malicious text treated as inert. CI exact-head and main, standard merge, retain branch and verify ancestry. No live provider required. Native search role, credential screening, source authorization, journal events and candidate-bound evidence remain #7; do not weaken existing empty-source acceptance.

### Status

Specification and tests first; implementation, actual test results and final integration recorded separately. No local authenticated clone: DNS unavailable; local interpreter is 3.13 rather than project 3.12. GitHub Actions is the locked Python 3.12 verification path. AI assistance: ChatGPT reviewed contracts, drafted this specification and test cases; human corpus review and Phase 06 semantic evaluation remain separate.

## Initial implementation

15 attributed documents, three sections each (45 initial chunks); original AI-assisted summaries based on checked primary source locations, pending human content review. Standard-library immutable index, exact four-key search output and explicit safe loader failures. Specification and test definitions committed before implementation; failing pre-implementation test run was not executed. No runtime/agent/prompt, dependency or lock changes. CI/merge evidence is tracked in the scoped PR; this record does not claim successful validation before actual results. Next: verify offline tests, then #7 native integration with observed-source snapshots, journal and all deterministic validation boundaries.

## P02-01 acceptance (2026-12-09)

PR #81 merged at ea3d1cf863d227255d17d48cb029fa1dab9143b1; exact source tip 774da40ccce9df0240a446a43b045582d9f56a39 is retained and is the second merge parent. Final PR CI [48362315486](https://github.com/Aliz-f/planforge/actions/runs/48362315486) and post-merge main CI [48362580129](https://github.com/Aliz-f/planforge/actions/runs/48362580129) passed 328 tests (310 baseline + 18 new retrieval methods), locked Python 3.12, compilation, SDK imports and unchanged lock. Issue #6 closed. No local authenticated clone or campus execution; human corpus review and semantic evaluation remain pending. Native tool integration, observed source membership and journal capture remain #7.
