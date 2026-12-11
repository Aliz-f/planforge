# Evaluation and verification

## 1. What we measure

PlanForge separates deterministic functional verification (schema/graph checks, real native SDK tool behavior, security and persistence) from semantic evaluation (requirements, task quality, architecture choices, estimate plausibility, citation entailment and Critic findings). A structurally valid plan can still have semantic omissions. A synthetic native test gateway is not real provider quality evidence.

## 2. Verified implementation baseline

[Implementation merge](https://github.com/Aliz-f/planforge/commit/0ea39a97c781f31d83ec6be7fc42c7e6c3357d07), with identical accepted source tree and retained feature branch. All four exact PR and merged-main workflows passed.

| Check | PR | Main | Result |
|---|---|---|---|
| Python | [logs](https://github.com/Aliz-f/planforge/actions/runs/48758422381) | [logs](https://github.com/Aliz-f/planforge/actions/runs/48759079387) | 533/533; 76.973s PR, 78.892s main |
| Frontend/Chromium | [logs](https://github.com/Aliz-f/planforge/actions/runs/48758422296) | [logs](https://github.com/Aliz-f/planforge/actions/runs/48759079464) | 67 frontend unit tests passed on PR, compiled browser checks passed |
| Docker | [logs](https://github.com/Aliz-f/planforge/actions/runs/48758422379) | [logs](https://github.com/Aliz-f/planforge/actions/runs/48759079522) | Build, local persistence, native SDK/MCP/RAG/Critic/save and lifecycle fixtures passed |
| Dependency advisory audit | [logs](https://github.com/Aliz-f/planforge/actions/runs/48758422431) | [logs](https://github.com/Aliz-f/planforge/actions/runs/48759079406) | Passed at recorded time; no guarantee against future advisories |

The subsequent documentation-only [handover merge](https://github.com/Aliz-f/planforge/commit/ef15c3154c67ec6fa7553ffe5a5cca5179278779) also passed all four exact main workflows: [Python](https://github.com/Aliz-f/planforge/actions/runs/48762088677), [frontend](https://github.com/Aliz-f/planforge/actions/runs/48762088806), [Docker](https://github.com/Aliz-f/planforge/actions/runs/48762088755), [advisories](https://github.com/Aliz-f/planforge/actions/runs/48762088726).

## 3. Retrieval measurements

The fixed dataset contains 40 labelled document-anchor queries and four negative probes. A hit means at least one of the labelled reference documents was retrieved, not exhaustive recall or semantic correctness. MRR is the mean reciprocal rank of the first matching anchor; misses contribute zero. The curated-only mode independently verifies all labelled bundled documents are indexed. Dataset SHA256: a51daa9f34e5023fb6ed07771e6d9c304e4d51024e28718c5c3faba7cb408c1e.

| Metric | Bundled k=3 | Bundled k=5 | Historical expanded k=5 |
|---|---:|---:|---:|
| Documents | 15 | 15 | 748 |
| Chunks | 45 | 45 | 11,942 |
| Anchor hits | 15/40 | 15/40 | 36/40 |
| Hit@K | 37.5% | 37.5% | 90% |
| MRR | 0.3625 | 0.3625 | 0.750833 |
| Median query latency | 0.012ms | 0.013ms | 1.819ms |
| p95 query latency | 0.019ms | 0.019ms | 6.255ms |
| Build time | 0.004s | 0.004s | 1.796s |
| Negative probes returning hits | 0/4 | 0/4 | 1/4 |

Bundled numbers are owner measurements reproduced in CI (latency varies by machine). Expanded values are historical, not rerun here. The original 23 queries without a labelled bundled anchor reduce the overall denominator's hit rate. Among 17 eligible queries, 15 hits (88.24%) and MRR 0.852941 at both k values. Q33 (Python logging) and Q36 (OpenTelemetry span context) missed despite a bundled anchor. Increasing k from 3 to 5 did not improve anchor results on this fixed bundled set. Expanded Q06/Q08/Q10/Q34 missed; chocolate cake returned one lexical hit.

~~~mermaid
pie title Bundled benchmark: all 40 queries
    "Anchor hit" : 15
    "Available labelled anchor missed" : 2
    "No labelled bundled anchor" : 23
~~~

The expanded corpus improved Hit@5 by 52.5 percentage points in the earlier comparison. We keep default k=3; the benchmark does not justify increasing it or tuning labels to produce a pass.

## 4. Historical live evidence

A prior native live Critic-driven revision addressed missing password hashing and per-user authorization in a task-manager plan. Estimated effort changed 27→29h; ideal critical path 20→21h. The initial structurally valid candidate was rejected for semantic gaps, an intervening malformed review was rejected and the revised exact candidate was approved. This demonstrates actual evaluator–optimizer behavior, not a controlled estimate of its benefit. Residual concerns included stack consistency, task ordering and test coverage. Other approved historical plans had missing controls or source entailment issues.

Historical demo batch: 14/16 accepted planning attempts (87.5%), one incomplete and one timeout; 5 projects, 19 immutable snapshots, 10 additive transitions and 35 journals. Supplementary owner-local GET-only readback verified all original snapshots and journals, zero provider calls, unchanged source and no historical save authority. These were selected demo attempts using historical provider/configuration, not an unbiased reliability estimate. Support Desk history included optional buffer removal, documentation estimate reduction and shortened acceptance criteria; immutable storage does not prove semantic preservation.

## 5. Current provider observations

Normal native smoke passed text, function/result and nested agent-as-tool checks on three replacement models. The former model returned HTTP404. The provisional default was selected from the shortest observed successful smoke (27.853s), not proven statistically fastest or highest quality.

| Managed case | Model | Capacity | Run / attempt limit | Outcome |
|---|---|---:|---|---|
| E02 baseline | jwwqblcgkizlhxjjbkcp | 1h | 180/45s | Timeout; 94.725s journal |
| E02 alternate | ctraxdkjuwfrlivzrhgt | 1h | 180/45s | Timeout; duration unknown |
| E02 diagnostic | jwwqblcgkizlhxjjbkcp | 1h | 300/90s | Timeout; 123.88s shell wall |
| E01 feasible control | jwwqblcgkizlhxjjbkcp | 40h | 180/45s | Timeout; 86.30s shell wall |

Four managed attempts, zero accepted plans; baseline and extended diagnostic remain separate. The first E02 journal showed two model responses, three transport attempts, zero retries and post-header body timeout, aggregate token fields null. Other detailed current journal stages remain unreviewed. E01 used expanded 748-document inventory. No definitive upstream root cause or semantic feasibility outcome. Stop further live experiments under the current evaluation gate; no timeout increase or model fallback. Normal smoke issue #3 completed; [evaluation follow-up #13](https://github.com/Aliz-f/planforge/issues/13) remains open.

## 6. Independent evaluation plan

See [evaluation cases and scoring rubric](EVALUATION_CASES.md). The planned matched Critic study had three pairs (six runs); one attempt failed, five not attempted, zero complete pairs. Independent must coverage, weighted human quality, major-gap recall, finding precision, false approval and matched score delta are unmeasured (N/A), not zero. Fresh automatic capacity-only scope reduction and difficult-scope semantic outcome are unobserved. Human review must independently establish references before scoring candidates and compare each claim with its cited source. Historical estimates are planning proposals, not measured development cost.

## 7. Reproduce offline

~~~bash
uv sync --locked
uv run --locked --offline python -m unittest discover -s tests -v
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 5
~~~

Do not regenerate demos or share private journals to reproduce these metrics. All exact historical evidence, original acceptance matrix, AI-use record and detailed verification are preserved in the [immutable archive](https://github.com/Aliz-f/planforge/tree/ef15c3154c67ec6fa7553ffe5a5cca5179278779/docs). No enterprise reliability/SLA, exhaustive security audit or course grade is claimed.

## 8. Pre-release repository verification

The documentation and automatic demo launcher candidate `c93dd08e41753d237e4fd24b24605c5905632d82` passed all four workflows: [541 Python tests](https://github.com/Aliz-f/planforge/actions/runs/48796799819) (81.895s), [frontend and Chromium](https://github.com/Aliz-f/planforge/actions/runs/48796799589), [Docker](https://github.com/Aliz-f/planforge/actions/runs/48796799732), [dependency advisories](https://github.com/Aliz-f/planforge/actions/runs/48796799629). The tracked inventory was 309 files and 112 compiling Python sources, with 44 packaged runtime modules and 15 curated documents. These are candidate-specific results, not a new live planning experiment. The owner confirmed local demo startup. At that checkpoint, the sample asset was still a draft; the later release verification is recorded below.

### Final software baseline and owner acceptance

PR #122 merged as `7b20ee88964dbe4bafce1080f85d495c1a395b26` with the exact verified source tree. All four merged-main workflows passed:

| Workflow | Measured result |
|---|---|
| [Offline Python](https://github.com/Aliz-f/planforge/actions/runs/48799275904) | 545 tests / 89.414s; 309 tracked files; 112 Python sources compiled; 44 packaged modules; 15 reviewed knowledge documents |
| [Frontend and Chromium](https://github.com/Aliz-f/planforge/actions/runs/48799275907) | 67 frontend unit tests and actual browser checks passed |
| [Docker](https://github.com/Aliz-f/planforge/actions/runs/48799275677) | Image, integration, lifecycle and recovery checks passed |
| [Dependency advisory audit](https://github.com/Aliz-f/planforge/actions/runs/48799275695) | Passed at verification time |

The clean source ZIP contained exactly 309 tracked files; locked install, CLI and schema checks passed after extraction. The sample tag resolves to this exact software baseline. GitHub reports archive SHA-256 `856566a852b988a8043caf9d1c102de91bd948338331fb81b960396c8abbb357`, matching the original archive.

On 11 December 2026, the owner supplied successful final read-only demo acceptance after following the fresh home-directory checkout procedure:

~~~json
{
  "historical_save_authority": false,
  "immutable_snapshots": 19,
  "journal_records": 35,
  "manifest_sha256": "c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61",
  "projects": 5,
  "provider_calls": 0,
  "source_unchanged": true
}
~~~

[Owner-reported acceptance record](https://github.com/Aliz-f/planforge/issues/15#issuecomment-7623569046). The earlier missing bind-source failure did not recur; root cause and actual download transport/cache state were not independently observed. Readback is functional historical evidence, not new model inference or privacy/redistribution approval. These are dated results for the stated commit, not a claim that subsequent documentation candidates have already passed CI. Issue #13 remains open; no new semantic results were collected.
