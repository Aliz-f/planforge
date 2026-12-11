# Phase 06.4 — Semantic evaluation (in progress)

E02 remains inconclusive after three provider timeouts; do not retry. Separate historical provider/model/corpus results, new offline deterministic retrieval and new managed live runs. No new demo generation, original DB access, fabricated human labels or unsupported model-quality claims.

## E08/E09 retrieval evaluation

Existing benchmark v1, 40 fixed document-anchor queries, four negative probes. PHASE_02.md records the following actual historical measurements (not rerun here).

| Metric | Curated baseline | Expanded imported corpus |
|---|---:|---:|
| Documents | 15 | 748 |
| Chunks | 45 | 11942 |
| Anchor hits at k=5 | 15/40 | 36/40 |
| Hit@5 | 37.5% | 90% |
| MRR@5 | 0.3625 | 0.750833 |
| Top-1 anchor hits | 14 | 27 |
| p50 query ms | 0.012 | 1.819 |
| p95 query ms | 0.018 | 6.255 |
| Build seconds | 0.004 | 1.796 |

Expanded corpus improved anchor hits by 21 net (23 gained, 2 regressed), +52.5 percentage points. Q06, Q08, Q10, Q34 missed; chocolate cake returned one expanded hit. These are historical observations, not current reruns, exhaustive recall, semantic entailment, or statistically independent quality samples. Do not equate exact source membership with support for a claim. Most expanded content is not packaged in Docker.

New offline command uses actual existing retriever, no .env or provider or import required:
```bash
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 3
uv run --locked --offline python -m scripts.evaluate_retrieval --curated-only --top-k 5
```
Report all 40 original cases, and separately the subset whose original labels include at least one curated document; do not replace the full denominator. Report benchmark SHA-256, exact checkout, corpus inventory, p50/p95, build and negative result IDs. k=3 corresponds to default runtime top-k; k=5 permits historical comparison. The existing full verified-import command remains unchanged in scope; no new import required. CI tests exercise both k values and emit PHASE06_CURATED metrics from tracked files; actual owner and CI measurements recorded below.

## Historical semantic limitations and reference checks

These are documented historical findings, not newly scored raw records or actual PlanForge vulnerabilities.

| Source | Observed concern | Review criterion |
|---|---|---|
| PHASE_02.md live retrieval | JWT verification/key management citation did not establish object ownership authorization | Distinguish authentication, token verification and resource authorization |
| PHASE_02.md live retrieval | Combined query missed direct Compose health guidance; cited startup/restart text did not establish health check | Cite claim-specific evidence or mark unsupported |
| PHASE_02.md live plan | Planning instruction incorrectly became an optional product requirement; deferred | Preserve product scope; keep planning instructions separate |
| PHASE_02.md live plan | Missing explicit /health implementation, insufficient T8 prerequisites, auth/persistence ordering concerns | Concrete implementation tasks and prerequisites |
| PHASE_03.md continuation | 60h total with no contingency, approving Critic noted minor concern | Reserve and estimate rationale; not empirical accuracy |
| PHASE_05.md Support Desk history | R2 optional buffer removal and documentation estimate reduction; R4 acceptance criteria shortening | Compare exact prior requirement/task/criteria semantics; not just identity/hash integrity |

Historical expanded native RAG run: 28/30h, 50.671s, 11 logical model turns and HTTP200 requests, 6/6 native calls, 50495 reported tokens, exact three source memberships and approving Critic verified in PHASE_02.md. Those measurements belong to historical provider/corpus; no transfer to replacement model. Recorded semantic concerns despite approval illustrate why validation is not human quality assessment. Do not label every concern a major defect or compute precision/recall without independent human review and matched candidate/finding sets.

Historical demo record: DEMO_SAMPLES.md owner generation 14 accepted Critic-approved plans / 16 final-batch planning attempts (one timeout, one incomplete), 10 additive transitions, 19 immutable snapshots, 35 journals verified. These are selected demonstration records, not an unbiased evaluation sample. No new raw seed access or regeneration. E10 owner independently checks Support Desk R1–R5 using existing reviewed local exports; compare mandatory coverage, stack/pattern, task estimates, criteria and rationale across revisions; report defect IDs, exact revision/task, severity and explanation, without raw exports. No human scores yet.

## E01 feasible control — historical execution procedure

Use exactly case E01 input from EVALUATION_CASES.md, 40h, Critic off, no interactive or selected project, selected model jwwqblcgkizlhxjjbkcp, Chat Completions, original 180s run / 45s attempt / 2 provider retries, auto recovery off. Freeze actual nonsecret settings and corpus inventory; do not change between pair members. This counts as the first planned E01 pair member, not extra success-seeking retry. If provider timeout occurs, preserve result and stop further live study pending reviewed justification. If complete, independently assess using reference rubric; do not infer quality from validation.

Before seeing E01 output, owner independently confirms or corrects these proposed reference anchors: solo/local constraint; login; password hashing; per-user create/read/update/delete; negative authorization tests; SQLite; documentation. Candidate-specific notes: distinguish authentication from authorization, ensure password hash not plaintext, test access denial for other users, local setup and test prerequisites; simple architecture is desirable, no new cloud/microservices mandate. Treat 40h as available effort, not an empirical estimate. Owner supplies independent atomic labels and severity criteria before output review; proposed anchors are AI-assisted, not verified human labels.

Retained for reproducibility only; E01 already attempted and timed out. Do not execute again under the current evaluation gate:
```bash
(
  set -e
  umask 077
  git rev-parse HEAD
  work=$(mktemp -d "$PWD/data/p06-live-XXXXXXXX")
  export PLANFORGE_DB_PATH="$work/project.sqlite3"
  export PLANFORGE_JOURNAL_DB_PATH="$work/execution.sqlite3"
  export LEHMUS_MODEL=jwwqblcgkizlhxjjbkcp
  export LEHMUS_API_MODE=chat_completions
  export PLANFORGE_RUN_TIMEOUT_SECONDS=180
  export PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS=45
  export PLANFORGE_MAX_PROVIDER_RETRIES=2
  export PLANFORGE_AUTO_RETRY_RUN=false
  export PLANFORGE_JOURNAL_MODE=detailed
  printf 'Private directory: %s\n' "$work"
  uv run --locked --offline python - <<'PY'
from planforge.config import load_settings
from planforge.rag import KnowledgeRetriever
s = load_settings()
for name in ("model","api_mode","run_timeout_seconds",
             "provider_attempt_timeout_seconds","max_provider_retries",
             "max_tool_calls","max_model_turns","max_revisions",
             "rag_top_k","auto_retry_run","journal_mode"):
    print(f"{name}={getattr(s,name)}")
print("corpus_statistics=", KnowledgeRetriever.from_settings(s).statistics)
PY
  exit_code=0
  uv run --locked python -m planforge.cli \
    --request 'Plan a solo local task manager: login, password hashing, per-user CRUD, negative authorization tests, SQLite, documentation.' \
    --capacity-hours 40 --format json --output "$work/E01.json" \
    > "$work/E01.stdout" 2> "$work/E01.stderr" || exit_code=$?
  printf 'E01 exit=%s\n' "$exit_code"
  if test -f "$work/E01.json"; then
    uv run --locked --offline python - "$work/E01.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    result = json.load(f)
print("status=",result.get("status"))
print("validation=", {k:v for k,v in (result.get("validation") or {}).items()
                      if k in {"valid","total_hours","capacity_hours"}})
for k in ("requirements","tasks","deferred_requirements","knowledge_sources"):
    print(k+"_count=",len(result.get(k) or []))
PY
  fi
)
```

Record safe exit, status, counts, validation and actual journal metrics. Review error reason privately, share sanitized categories only. No raw journals or credentials. If E01 completes, do not repeat it; later paired Critic on uses exact same input/capacity/model/corpus/settings and candidate commit, subject to owner review. Independent candidate scoring, finding matching, E06/E07 and E10 assessment pending. No issue closure.


## Actual curated retrieval results — 2026-12-11

Owner-reported local runs and independent exact CI job [149879208700](https://github.com/Aliz-f/planforge/actions/runs/48754751281/job/149879208700) agree on corpus, dataset hash, hit/MRR and all missed/negative queries. CI checkout `f63e0c329069b04e68e88627e1a4c73c72184351`; owner benchmark output does not itself include local checkout SHA. Dataset SHA256 a51daa9f34e5023fb6ed07771e6d9c304e4d51024e28718c5c3faba7cb408c1e. Inventory 15 documents, 45 chunks, 13182 indexed bytes, 581 vocabulary, 1047 postings. Actual exact CI Python 530 tests passed (80.653s).

| Metric | Owner k=3 | Owner k=5 | CI k=3 | CI k=5 |
|---|---:|---:|---:|---:|
| Anchor hits / all cases | 15/40 | 15/40 | 15/40 | 15/40 |
| Hit@K | .375 | .375 | .375 | .375 |
| MRR | .3625 | .3625 | .3625 | .3625 |
| Eligible curated anchor hits | 15/17 | 15/17 | 15/17 | 15/17 |
| Eligible Hit@K | .8823529412 | .8823529412 | .8823529412 | .8823529412 |
| Eligible MRR | .8529411765 | .8529411765 | .8529411765 | .8529411765 |
| Build seconds | .004 | .004 | .003 | .003 |
| Query p50 ms | .012 | .013 | .009 | .009 |
| Query p95 ms | .019 | .019 | .018 | .015 |
| Negative probes returning hits | 0/4 | 0/4 | 0/4 | 0/4 |

All 25 missed IDs at both k: Q07 Q09 Q10 Q11 Q13 Q14 Q15 Q16 Q17 Q18 Q19 Q20 Q21 Q22 Q27 Q28 Q29 Q30 Q31 Q32 Q33 Q34 Q35 Q36 Q38. Q33 (Python rotating logging handlers/context) and Q36 (OpenTelemetry distributed trace span parent context) are the only misses with curated anchors; other 23 have no labelled curated anchor. All four fixed negatives (nonsense, stopwords, whitespace, chocolate cake) returned zero. Same top-3/top-5 anchor results indicate no observed benefit from raising k on this fixed curated benchmark; no universal guarantee, no ranking threshold or runtime changes. Historical expanded 36/40 at k=5 remains separate and not rerun. Coverage gap and reference ranking are distinct; an unlabelled relevant result may exist, so no exhaustive recall/precision or semantic correctness inference. E09 curated measurement complete; expanded historical comparison only, independent content review and E08 claim entailment pending.


## Actual E01 feasible control — 2026-12-11

Owner executed exact f63e0c329069b04e68e88627e1a4c73c72184351, selected model jwwqblcgkizlhxjjbkcp, Chat Completions, Critic off, fixed E01 request and 40h capacity in fresh isolated stores, no save. Effective run/attempt deadlines 180/45s, max provider retries 2, tool calls 16, model turns 40, revisions 2, rag_top_k 3, auto_retry_run false, detailed journal. Corpus actually expanded: 748 documents, 11942 chunks, 11751746 indexed bytes, 26603 vocabulary, 733805 postings (same inventory counts as historical expanded corpus, not independent content identity verification). This is not the 15-document offline curated benchmark.

Shell wall 86.30s including CLI overhead; exit 1, status error, reason Provider execution stopped: provider_attempt_timeout., validation false, total_hours null, capacity 40.0, next_action Check provider latency and connectivity before retrying. Returned requirements/tasks/deferred_requirements/knowledge_sources counts all zero. These are final result counts, not proof no intermediate artifacts or native calls. Detailed journal not yet reviewed; exact failed agent, HTTP response stage, retries, token usage, journal duration and run ID unknown. No quality score; no accepted candidate. Independent human reference confirmation not supplied. E01 counts as attempted first Critic-off member, not a completed pair.

Four current managed attempts (E02 three, E01 one), including one extended-timeout diagnostic, all failed with provider_attempt_timeout; three baseline-limit attempts and one diagnostic. Simple feasible E01 also fails, so problem not isolated to impossible E02; underlying cause not established, no population-level reliability or model-quality inference. Stop further live experiments (E01 Critic on, E06/E07 both modes not attempted), no additional retries, model switching or timeout increases. Matched comparison unavailable; precision, recall, false approval and quality deltas N/A/unmeasured, not zero. Preserve existing settings, source and demo data. Continue offline/recorded evidence and independent owner-local historical semantic review; record missing E08/E10 labels, no fabricated scores. No claim #13 fully satisfied. Exact docs-only 6d9010e all four CI passed (48755364889 / 48755364718 / 48755364723 / 48755364731); new docs candidate CI required.


## Historical Critic and revision consolidation

See [PHASE_06_HISTORICAL.md](PHASE_06_HISTORICAL.md). Phase 01.7 actual historical revise/re-review was observed (27→29h, two security findings addressed, intervening rejected review, exact approval); correct earlier unobserved wording to **fresh replacement-model** only. Historical approvals also have documented omissions and task-fidelity concerns. No new independent human scoring or matched study; 0 complete pairs, 1 attempted timeout, 5 unattempted. E10 documentary review complete, human review pending. Stop live experiments.
