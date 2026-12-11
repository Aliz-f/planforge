# Configuration reference

## 1. Setup and precedence

Copy the tracked .env.example into a new private .env if it does not exist. Settings reads the root dotenv without overriding existing OS variables, then applies validated defaults. Never commit your key or print a Settings/environment object. Restart the app after editing. The browser only sees a safe read-only configuration projection. The key is required for actual live calls, not for read-only inspection or offline tests.

## 2. All settings

The defaults below match Settings and .env.example; CI verifies this table and Compose mapping.

| Variable | Type | Default | Range / policy | Purpose |
|---|---|---|---|---|
| LEHMUS_API_KEY | secret string | required for live; blank example | nonempty, no whitespace | provider/smoke |
| LEHMUS_BASE_URL | URL | https://api.lehmus-ai.oulu.fi/v1 | HTTPS, no credentials/query/fragment, path ends /v1 (not /responses) | provider/smoke |
| LEHMUS_MODEL | string | jwwqblcgkizlhxjjbkcp | 1–128 chars letters/digits/._:-, available tool-compatible model | provider/smoke |
| LEHMUS_API_MODE | enum | chat_completions | chat_completions (validated default), responses (diagnostic alternative; native tool round-trip fails on tested gateway/model) | provider factory/smoke |
| PLANFORGE_RUN_TIMEOUT_SECONDS | integer | 180 | 15–600 seconds | smoke; core runtime |
| PLANFORGE_MAX_INPUT_CHARS | integer | 8000 | 256–32000 characters | core runtime |
| PLANFORGE_MAX_TOOL_CALLS | integer | 16 | 3–64 actual native tool invocations/run including nested agent-as-tool calls | core runtime |
| PLANFORGE_MAX_REVISIONS | integer | 2 | 0–5 additional delegations per specialist beyond the first; also 0–5 additional validation attempts per run beyond the first | core runtime |
| PLANFORGE_RAG_TOP_K | integer | 3 | 1–10 chunks | Native Architect retrieval |
| PLANFORGE_KNOWLEDGE_DIR | path | knowledge_base | inside repo knowledge_base; no symlinks or redirected paths (including parent traversal) | Native Architect retrieval |
| PLANFORGE_DB_PATH | path | data/planforge.sqlite3 | inside repo data directory; .db or .sqlite3; no symlinks or redirected paths | Project repository and scoped MCP |
| PLANFORGE_LOG_LEVEL | enum | INFO | DEBUG, INFO, WARNING, ERROR; redact even DEBUG | Reserved logging setting |
| PLANFORGE_UI_PORT | integer | 8501 | 1024–65535; native loopback, same host/container port in explicit container mode | Local HTTP API / compiled React port |
| PLANFORGE_JOURNAL_DB_PATH | path | data/execution.sqlite3 | inside data, separate from project DB; no symbolic links or redirected paths; distinct regular file | Separate diagnostic database |
| PLANFORGE_JOURNAL_MODE | enum | detailed | detailed/metadata; explicit user choice within operator policy | Capture policy |
| PLANFORGE_JOURNAL_RETENTION_DAYS | integer | 30 | 1–365 | Age retention |
| PLANFORGE_JOURNAL_MAX_RUNS | integer | 100 | 1–1000 terminal runs | Run count retention |
| PLANFORGE_JOURNAL_MAX_MIB | integer | 1024 | 64–4096 logical payload quota | Total journal quota |
| PLANFORGE_JOURNAL_RUN_MIB | integer | 32 | 1–64; <= total quota | Per-run capture quota |
| PLANFORGE_MAX_MODEL_TURNS | integer | 40 | 4–128 per run | Native model-turn budget |
| PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS | integer | 45 | 5–180, absolute attempt deadline clamped to remaining run deadline | Provider transport deadline |
| PLANFORGE_MAX_PROVIDER_RETRIES | integer | 2 | 0–3 per run, at most 1 per logical call | Bounded transport retries |
| PLANFORGE_MAX_QUEUED_RUNS | integer | 3 | 0–10, additional FIFO runs; live session cap 1+queue limit | Admission queue |
| PLANFORGE_AUTO_RETRY_RUN | boolean | false | true or false (lowercase) | Opt-in linked recovery |
| PLANFORGE_MAX_RUN_RETRIES | integer | 1 | integer 0–1 | Additional workflow budget |

All listed keys are validated by the same Settings factory.

## 3. Execution and recovery

Total run deadline is separate from the absolute provider-attempt deadline, which is clamped to remaining run time. The retry budget is shared per run, at most one retry per logical call; do not interpret it as two retries on each turn. No retry after response headers. Native agent delegations and tools share budgets, and revisions are limited per specialist and across planner validation attempts. Clarification and Critic are explicit request options, not environment-controlled agent commands. Selected-project interactive clarification and automatic recovery are unsupported. Automatic whole-workflow recovery is off by default; when enabled it can reserve at most one additional eligible linked run. Never resume or replay an ambiguous write.

## 4. Storage and capture

Database paths must be different, inside data/, and cannot be redirected by symlinks. The knowledge path is restricted to the repository knowledge folder. Detailed capture records observable messages/artifacts after redaction; metadata-only omits payloads. Operator metadata policy cannot be upgraded by the request. Retention and quotas affect diagnostic records, not immutable project snapshots.

## 5. Docker

Compose allowlists application environment variables and fixes database/corpus paths inside the image. The same configured port is published on host loopback only. Normal mode (bash start.sh) needs no seed. Demo mode (bash start.sh --demo) uses separate storage and fixed demo budgets; PLANFORGE_DEMO_SEED is an optional host/Compose override, not an application Settings key. The launcher automatically prepares data/demo-auto-seed when no explicit shell or literal .env path is set. Direct Compose commands default to that cache; retain a custom override when using a manual seed. The overlay sets 32,000 input characters, 420s run timeout, 120s provider-attempt timeout, 365-day/250-run journal retention and keeps automatic recovery off; these are demo-specific settings, not ordinary defaults. See the [five sample projects](DEMO_SAMPLES.md#what-the-sample-workspace-contains). Do not share rendered Compose config or inspect output. See [deployment](DEPLOYMENT.md) and [demo samples](DEMO_SAMPLES.md).

## 6. Provider availability

The provisional default passed the normal native smoke test. Full managed live evaluation later timed out; no automatic fallback or timeout increase was adopted. Use the fixed settings and actual evidence when reporting results. See [evaluation](EVALUATION.md).
