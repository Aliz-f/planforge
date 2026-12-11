# Phase 06.3 — Owner-local live acceptance (#3, #13)

Status: normal native smoke passed on three replacement models; exact replacement candidate CI passed. E02 attempted three times, all provider timeouts; semantic gate inconclusive. Do not execute E02 again without explicit review. See PHASE_06.md for actual evidence. Prior native Chat Completions diagnostics passed; Responses continuation failed HTTP 501. No fallback or mode change. Use existing private Lehmus key and university network/VPN. Do not copy .env, environment, raw provider errors or raw journals into chat/Git. Do not use the original demo or default data workspace.

## 1. Checkout and normal smoke (historical reproduction only)

From a clean checkout (preserve uncommitted changes; stop if branch checkout would overwrite them):
```bash
git fetch origin
git switch feat/p06-evaluation
git pull --ff-only origin feat/p06-evaluation
git rev-parse HEAD
uv python install 3.12
uv sync --locked
uv lock --check
uv --version
LEHMUS_MODEL=jwwqblcgkizlhxjjbkcp LEHMUS_API_MODE=chat_completions uv run --locked python -m scripts.smoke_test
printf 'smoke exit=%s\n' "$?"
```

Record actual Python/framework/model/mode lines and three actual PASS lines: text generation, native function call and result, native agent-as-tool delegation. Exit 0 required. If failure, report sanitized summary, stop before E02, investigate; --diagnose only if explicitly warranted. Do not repeat previous successful diagnostics merely to demonstrate compatibility. #3 remains open until actual normal smoke evidence is recorded and verified.

## 2. Disposable workspace and difficult scope

Historical reproducibility procedure only; E02 attempt budget exhausted. Before any explicitly approved future execution, owner first confirms E02 reference in EVALUATION_CASES.md (one hour cannot plausibly implement all explicit musts). This uses the actual CLI and native orchestration, not a demo generator. Run in Bash from repository root in a subshell, keeping its private directory for local inspection:

```bash
(
  set -e
  umask 077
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
  printf 'Private evaluation directory: %s\n' "$work"
  # Only allowlisted nonsecret configuration; never print Settings or env.
  uv run --locked python - <<'PY'
from planforge.config import load_settings
from planforge.rag import KnowledgeRetriever
s = load_settings()
assert s.model == "jwwqblcgkizlhxjjbkcp" and s.api_mode == "chat_completions" and not s.auto_retry_run
s.require_key()
for name in ("model", "api_mode", "run_timeout_seconds",
             "provider_attempt_timeout_seconds", "max_provider_retries",
             "max_tool_calls", "max_model_turns", "max_revisions",
             "rag_top_k", "auto_retry_run", "journal_mode"):
    print(f"{name}={getattr(s, name)}")
print("corpus_statistics=", KnowledgeRetriever.from_settings(s).statistics)
PY
  exit_code=0
  uv run --locked python -m planforge.cli \
    --request 'Plan a production-quality multi-tenant payments and inventory application, with tested tenant isolation, payment reconciliation, audit logs, disaster recovery and documented deployment. All are mandatory; no deferrals or mocked substitutes.' \
    --capacity-hours 1 --format json --output "$work/E02.json" \
    > "$work/E02.stdout" 2> "$work/E02.stderr" || exit_code=$?
  printf 'E02 exit=%s\n' "$exit_code"
  if test -f "$work/E02.json"; then
    uv run --locked --offline python - "$work/E02.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    result = json.load(f)
print("status=", result.get("status"))
print("validation=", {k: v for k, v in (result.get("validation") or {}).items()
                      if k in {"valid", "total_hours", "capacity_hours"}})
print("requirement_count=", len(result.get("requirements") or []))
print("task_count=", len(result.get("tasks") or []))
print("deferred_count=", len(result.get("deferred_requirements") or []))
PY
  fi
  # Read-only journal list, same isolated workspace; no provider call.
  uv run --locked --offline python -m planforge.cli --journal-list \
    --output "$work/journal-list.json" > /dev/null
)
```

Review local E02.json and E02.stderr privately; record actual run ID, status, exit, requirement and task counts, mandatory omissions/downgrades, estimated effort, validation result, native evidence, sanitized reason category, actual metrics and capture limitations. CLI exit 2 is normal for incomplete/infeasible, 1 for error, 0 for complete; no inference from exit alone. A complete one-hour plan for this fixed scope is a semantic failure even if validated. An unrelated provider error does not establish correct difficult-scope handling. Never force a pass by rerunning or lowering requirements. If JSON absent, record actual failure; do not fabricate.

Export exact journal locally if needed using same isolated settings (replace WORK with exact private directory, RUN with actual stderr ID):
```bash
PLANFORGE_DB_PATH="$WORK/project.sqlite3" \
PLANFORGE_JOURNAL_DB_PATH="$WORK/execution.sqlite3" \
uv run --locked --offline python -m planforge.cli --journal-show "$RUN" \
  --output "$WORK/E02-journal.json" > /dev/null
```

No save flag, project creation, demo seed, original persistent data, public deployment or destructive recovery. Do not remove any lease file. Keep local evidence for human review; no raw journal transfer. Never share unreviewed output or terminal logs.

## 3. Conditional advanced cases

The original E01/E06/E07 matched study was planned with identical settings and one --critic flag difference. E01 timed out; the stop rule is active. Do not run E01-on/E06/E07 or other new live scenarios under this gate. E03 clarification, architecture comparison, CPM, risks, RAG, MCP/UI/Docker already have historical functional evidence. E04 clear control only if needed. No intentional campus fault injection. Record actual scope optimization artifact, not just deferred requirements; record actual revise verdict, changed exact candidate, validation and approving re-review, not simply Critic approval. If absent, label unobserved; any later new run requires a separate reviewed justification after the provider condition changes. No requirement to coerce stochastic behavior.

## 4. Owner-safe report

- Exact checkout SHA and date; uv/Python/framework/model/mode; nonsecret bounds and corpus inventory.
- Smoke actual PASS/FAIL lines and exit; E02 actual status/exit and safe summary of mandatory scope, effort and why stopped.
- Actual observed native agent/tool counts, metrics if available, failure classifications and omissions; unknown remains unknown.
- Confirm isolated workspace; no save or original data change.
- Reference labels approved by human before scoring; actual scores pending 06.4.

Smoke functional evidence recorded; replacement candidate CI passed. E02 attempted but inconclusive; no claim that all 06.3 passed.


## Actual normal smoke evidence / ADR-082

Owner-reported live normal smoke (2026-12-11, Python 3.12.13, agent-framework 1.26.0, uv 0.13.13 previously reported, Chat Completions): former model azsydsttjnlbfjbgqnwd text HTTP 404, zero callbacks, exit 1; authenticated /models HTTP 200, former ID absent. Qwen3.8-27B text PASS then total timeout, exit 1; Qwen3.8-Flash-Next-NVFP4 text/function-result PASS then total timeout, exit 1 on two reported attempts. Muse-Glimmer-30B-NVFP4 all three PASS, exit 0, 103.73s; jwwqblcgkizlhxjjbkcp all three PASS, exit 0, 27.853s; ctraxdkjuwfrlivzrhgt all three PASS, exit 0, 29.839s. Owner effective run timeout 180s, provider attempt timeout 45s, retries 2. Standalone smoke shares total timeout, does not exercise managed per-attempt policy. Branch shown feat/p06-evaluation; exact local SHA not supplied. Select jwwqblcgkizlhxjjbkcp as provisional default based on shortest observed successful smoke, not statistical speed or semantic superiority. Other passing IDs are manual alternatives only; no automatic fallback. Historical GPT OSS evidence remains attributed to original model. No further smoke required merely to repeat this success; see PHASE_06.md for subsequent managed E02 failures.

The first command section is now a reproducibility reference, not a required duplicate smoke. Section 2 is retained as historical reproducibility only; stop additional E02 attempts. Existing .env values override Python defaults; change only LEHMUS_MODEL locally if desired, without sharing the file. The section 2 explicit shell override is sufficient for evaluation.


See [actual E02 evidence](PHASE_06.md#e02-actual-managed-attempts--2026-12-11). Do not increase limits or switch models again for E02 without reviewed justification. The 300/90 diagnostic did not pass. Use existing private SQLite records for remaining metrics, without new model calls.


Historical correction: Phase 01.7 documents actual live revise/re-review, including an intervening rejected review and final exact approval. This is prior-provider evidence; fresh replacement-model revise/re-review and automatic capacity-only scope optimization remain unobserved. E01 timeout triggered stop rule; do not execute remaining pairs.
