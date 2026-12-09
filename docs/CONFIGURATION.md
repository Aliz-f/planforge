# Configuration contract

Copy .env.example to .env; OS environment overrides dotenv. Run from the repository root with uv run --locked; uv manages Python and dependencies, while load_settings() loads application dotenv explicitly. Do not use uv --env-file for unrelated processes or expose credentials to MCP. Only planforge/config.py reads app environment. Relative paths resolve to repo root. Unknown settings ignored. New settings need schema, example, docs and tests. Never commit credentials, pass API key to MCP subprocess, or log secrets. Docker maps data dir to volume and binds localhost.

| Variable | Type | Default / required | Accepted range/format | Consumer |
|---|---|---|---|---|
| LEHMUS_API_KEY | secret string | required for live; blank example | nonempty, no whitespace | provider/smoke |
| LEHMUS_BASE_URL | URL | https://api.lehmus-ai.oulu.fi/v1 | HTTPS, no credentials/query/fragment, path ends /v1 (not /responses) | provider/smoke |
| LEHMUS_MODEL | string | azsydsttjnlbfjbgqnwd | 1–128 chars letters/digits/._:-, available tool-compatible model | provider/smoke |
| LEHMUS_API_MODE | enum | chat_completions | chat_completions (validated default), responses (diagnostic alternative; native tool round-trip fails on tested gateway/model) | provider factory/smoke |
| PLANFORGE_RUN_TIMEOUT_SECONDS | integer | 180 | 15–600 seconds | smoke; core runtime |
| PLANFORGE_MAX_INPUT_CHARS | integer | 8000 | 256–32000 characters | core runtime |
| PLANFORGE_MAX_TOOL_CALLS | integer | 16 | 3–64 actual native tool invocations/run including nested agent-as-tool calls | core runtime |
| PLANFORGE_MAX_REVISIONS | integer | 2 | 0–5 additional delegations per specialist beyond the first; also 0–5 additional validation attempts per run beyond the first | core runtime |
| PLANFORGE_RAG_TOP_K | integer | 3 | 1–10 chunks | RAG planned |
| PLANFORGE_KNOWLEDGE_DIR | path | knowledge_base | resolves inside repo knowledge_base | RAG planned |
| PLANFORGE_DB_PATH | path | data/planforge.sqlite3 | inside repo data directory; .db or .sqlite3 | MCP planned |
| PLANFORGE_LOG_LEVEL | enum | INFO | DEBUG, INFO, WARNING, ERROR; redact even DEBUG | planned |
| PLANFORGE_UI_PORT | integer | 8501 | 1024–65535; local binding | planned |

Schema bounds in CONTRACTS.md are fixed for compatibility and safe parsing; they are not environment settings. Core timeout, input length, aggregate native tool budget, per-specialist revisions and aggregate planner validation attempts are enforced by Phase 01.3 runtime; RAG, storage, log level and UI consumers remain planned. Timeout is cooperative async cancellation; no guarantee upstream stops. Core runtime currently requires chat_completions; Responses is diagnostic only. Keep pinned framework version in pyproject.toml and uv.lock, outside env. LEHMUS_BASE_URL is a trusted operator-only setting: never let model/user text redirect credentials to a different host. Alternative model or API mode change must pass the complete native smoke test. Existing .env files without LEHMUS_API_MODE now use chat_completions. If the file explicitly contains responses, change it to chat_completions; OS override takes precedence. Never copy course credential to repo or issue; rotate if personal or exposed.

## Fixed interactive bounds (Phase 01.6.1)
No new environment variables. --interactive is an explicit CLI option, not model-controlled config. Up to two answered clarification rounds, 1–3 questions per round; question max 300 and answer max 1000 printable single-line characters. PLANFORGE_MAX_INPUT_CHARS also bounds the original request plus serialized clarification history. At most three fresh provider runs per interactive session; existing timeout/tool/revision settings apply per run. Human answer time is outside the provider deadline. Keep capacity explicit; do not enter credentials.

## Critic mode (Phase 01.6.5)
No additional environment variables. CLI --critic explicitly requests review; shared run_plan keyword critic_enabled=True. Uses same provider/model and existing per-run timeout, tool budget, specialist revision allowance and planner validation cap. Critic has its own specialist counter (1 + max_revisions), shares aggregate tool budget; premature review calls count toward aggregate but not specialist cap. Default mode unchanged. No model-controlled setting.

## Phase 01.7 settings — journal foundation implemented; lifecycle settings planned
#51 adds the six PLANFORGE_JOURNAL_* Settings fields and example with validation. #52 consumes them in managed CLI capture (default detailed, --journal-mode metadata can downgrade; operator metadata cannot be overridden); #53B implements the model-turn limit below; other lifecycle/transport controls remain proposed. Operator-only, no model overrides; effective safe snapshot per run. Proposed names/defaults/ranges (review against pinned SDK during implementation):

| Variable | Default (proposed for lifecycle/transport settings) | Range / policy |
|---|---:|---|
| PLANFORGE_JOURNAL_DB_PATH | data/execution.sqlite3 | inside data, separate from project DB |
| PLANFORGE_JOURNAL_MODE | detailed | detailed/metadata; explicit user choice within operator policy |
| PLANFORGE_JOURNAL_RETENTION_DAYS | 30 | 1–365 |
| PLANFORGE_JOURNAL_MAX_RUNS | 100 | 1–1000 terminal runs |
| PLANFORGE_JOURNAL_MAX_MIB | 1024 | 64–4096 logical payload quota |
| PLANFORGE_JOURNAL_RUN_MIB | 32 | 1–64; <= total quota |
| PLANFORGE_MAX_MODEL_TURNS | 40 | 4–128 per run (implemented #53B) |
| PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS | 45 | 5–180, clamped to remaining deadline |
| PLANFORGE_MAX_PROVIDER_RETRIES | 2 | 0–3 per run, at most 1 per logical call |
| PLANFORGE_MAX_ACTIVE_RUNS | 1 | fixed 1 initially; no multi-user claim |
| PLANFORGE_MAX_QUEUED_RUNS | 3 | 0–10 |

Fixed policy: 256 KiB payload/event, 2000 events/run plus reserved terminal capacity within cap; two consecutive identical rejected actions at same state; 2 calls/new advisory tool/run; session ceilings 3 provider turns for clarification, 3× configured per-run tool/model/deadline/transport bounds (default 48 tools, 120 model turns, 540 active seconds, 126 transport attempts). Transport cap = model-turn cap + retry cap; only claim actual provider behavior that SDK hooks can observe/enforce. Explicit linked user retry starts new bounded session if prior session exhausted. Existing 16 tool/180s/2 revisions remain. Human input wait excluded from active duration. LOG_LEVEL controls operational verbosity, not journal capture completeness or redaction; no secret even DEBUG. See PHASE_01_7.md.

#53B: logical turn cap and no-progress guard integrated and offline verified (220 tests). Session aggregate ceiling remains planned until shared manager. Existing tool, specialist and validation caps remain independent.
