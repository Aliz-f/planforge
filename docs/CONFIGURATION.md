# Configuration contract

Copy .env.example to .env; OS environment overrides dotenv. Run from the repository root with uv run --locked; uv manages Python and dependencies, while load_settings() loads application dotenv explicitly. Do not use uv --env-file for unrelated processes or expose credentials to MCP. Only planforge/config.py reads app environment. Relative paths resolve to repo root. Unknown settings ignored. New settings need schema, example, docs and tests. Never commit credentials, pass API key to MCP subprocess, or log secrets. Phase 05 persists both databases and the stable lock in one data volume. Phase 05 implements an explicit container listener, pinned Docker image and persistent Compose deployment; actual bridge and offline lifecycle CI passed. Final integration acceptance remains tracked in PHASE_05.md. Host publication must remain loopback-only. See [pre-Docker audit](PRE_DOCKER_AUDIT.md).

| Variable | Type | Default / required | Accepted range/format | Consumer |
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
| PLANFORGE_DB_PATH | path | data/planforge.sqlite3 | inside repo data directory; .db or .sqlite3; no symlinks or redirected paths | ProjectRepository (P03-01); scoped MCP (P03-02/03) |
| PLANFORGE_LOG_LEVEL | enum | INFO | DEBUG, INFO, WARNING, ERROR; redact even DEBUG | planned |
| PLANFORGE_UI_PORT | integer | 8501 | 1024–65535; native loopback, same host/container port in explicit container mode | local HTTP API / compiled React port (ADR-061/070) |

Schema bounds in CONTRACTS.md are fixed for compatibility and safe parsing; they are not environment settings. Core timeout, input length, aggregate native tool budget, per-specialist revisions and aggregate planner validation attempts are enforced by Phase 01.3 runtime; Native RAG, separate project repository, execution journal and selected-project Supervisor memory are implemented; UI shell consumes existing settings in Phase 04.1; log level remains reserved. Timeout is cooperative async cancellation; no guarantee upstream stops. Core runtime currently requires chat_completions; Responses is diagnostic only. Keep pinned framework version in pyproject.toml and uv.lock, outside env. LEHMUS_BASE_URL is a trusted operator-only setting: never let model/user text redirect credentials to a different host. Alternative model or API mode change must pass the complete native smoke test. ADR-082 selects jwwqblcgkizlhxjjbkcp after owner-reported normal smoke; update existing private .env or shell override explicitly because defaults do not supersede it. Compose and Python defaults agree. No automatic fallback; managed inference acceptance remains separate. Existing .env files without LEHMUS_API_MODE now use chat_completions. If the file explicitly contains responses, change it to chat_completions; OS override takes precedence. Never copy course credential to repo or issue; rotate if personal or exposed.

## Fixed interactive bounds (Phase 01.6.1)
No new environment variables. --interactive is an explicit CLI option, not model-controlled config. Up to two answered clarification rounds, 1–3 questions per round; question max 300 and answer max 1000 printable single-line characters. PLANFORGE_MAX_INPUT_CHARS also bounds the original request plus serialized clarification history. At most three fresh provider runs per interactive session without automatic recovery (four with the opt-in additional retry); existing timeout/tool/revision settings apply per run. Human answer time is outside the provider deadline. Keep capacity explicit; do not enter credentials.

## Critic mode (Phase 01.6.5)
No additional environment variables. CLI --critic explicitly requests review; shared run_plan keyword critic_enabled=True. Uses same provider/model and existing per-run timeout, tool budget, specialist revision allowance and planner validation cap. Critic has its own specialist counter (1 + max_revisions), shares aggregate tool budget; premature review calls count toward aggregate but not specialist cap. Default mode unchanged. No model-controlled setting.

## Phase 01.7 settings — journal, provider and lifecycle controls
#51 adds the six PLANFORGE_JOURNAL_* Settings fields and example with validation. #52 consumes them in managed CLI capture (default detailed, --journal-mode metadata can downgrade; operator metadata cannot be overridden); #53B implements the model-turn limit; #53D implements provider attempt timeout and retry settings; queue/session lifecycle integrated in #53E (PR #68, 264 offline tests passed; real managed CLI verification passed). Operator-only, no model overrides; effective safe snapshot per run. Names/defaults/ranges:

| Variable | Default (implemented) | Range / policy |
|---|---:|---|
| PLANFORGE_JOURNAL_DB_PATH | data/execution.sqlite3 | inside data, separate from project DB; no symbolic links or redirected paths; distinct regular file |
| PLANFORGE_JOURNAL_MODE | detailed | detailed/metadata; explicit user choice within operator policy |
| PLANFORGE_JOURNAL_RETENTION_DAYS | 30 | 1–365 |
| PLANFORGE_JOURNAL_MAX_RUNS | 100 | 1–1000 terminal runs |
| PLANFORGE_JOURNAL_MAX_MIB | 1024 | 64–4096 logical payload quota |
| PLANFORGE_JOURNAL_RUN_MIB | 32 | 1–64; <= total quota |
| PLANFORGE_MAX_MODEL_TURNS | 40 | 4–128 per run (implemented #53B) |
| PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS | 45 | 5–180, absolute attempt deadline clamped to remaining run deadline (#53D) |
| PLANFORGE_MAX_PROVIDER_RETRIES | 2 | 0–3 per run, at most 1 per logical call (#53D) |
| Active runs (fixed policy, not an env variable) | 1 | one per managed local journal workspace |
| PLANFORGE_MAX_QUEUED_RUNS | 3 | 0–10, additional FIFO runs; live session cap 1+queue limit |

Fixed policy: 256 KiB payload/event, 2000 events/run plus reserved terminal capacity within cap; two consecutive identical rejected actions at same state; 2 calls/new advisory tool/run; session ceilings 3 provider turns for clarification, 3× configured per-run tool/model/deadline/transport bounds (default 48 tools, 120 model turns, 540 active seconds, 126 transport attempts). Transport cap = model-turn cap + retry cap; only claim actual provider behavior that SDK hooks can observe/enforce. Explicit linked user retry starts new bounded session if prior session exhausted. Existing 16 tool/180s/2 revisions remain. Human input wait excluded from active duration. PLANFORGE_LOG_LEVEL is reserved for later operational logging; current journal capture is independent of it. No secrets even DEBUG. See PHASE_01_7.md.

#53B: logical turn cap and no-progress guard integrated and offline verified (220 tests). The shared manager subsequently integrated session aggregate ceilings in #53E. Existing tool, specialist and validation caps remain independent.

#53D transport controls: ADR-040 / #53D: use the locked native Agent Framework Chat Completions client with injected AsyncOpenAI(max_retries=0) and HTTPX AsyncHTTPTransport(retries=0). Existing lock resolves openai 3.66.0, httpx 0.28.1 and agent-framework-openai 1.18.2; no dependency or lock change. Managed run owns and closes client. Explicit base URL/model/key, TLS verification, no redirects or ambient proxy configuration. Only exact configured POST /chat/completions is eligible, with a buffered SDK-generated body; never replay a tool, whole agent/workflow, Responses operation or project write. Bind each actual transport request to one admitted logical turn via SDK pull-context hook, reject unexpected duplicate SDK requests, preserve native parsing/function invocation and acceptance gates. PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS=45 (5–180), PLANFORGE_MAX_PROVIDER_RETRIES=2 (0–3), one retry per logical turn and total attempts <= model-turn ceiling + retry cap (42 defaults). Absolute attempt deadline min(run deadline, attempt start+timeout), including successful body reads; no retry after success headers, partial stream, cancellation, write error, unknown/TLS connect failure, permanent status, auth/schema/quota, or explicit provider retry opt-out. Allow transient pre-header connect/timeout classification and HTTP 408/429/502/503/504; 429 bounded error-code inspection for quota exhaustion. Exponential backoff base 250ms plus 0–250ms jitter; respect valid Retry-After (seconds/date) or decline if outside remaining deadline. Retry only stateless inference; a pre-header timeout may still have cost or upstream execution, no server-side cancellation or duplicate-billing guarantee. Sticky terminal provider error stops further admissions in this run. Optional classified whole-workflow retry was later added by ADR-042. Journal provider_attempt/provider_attempt_end/provider_retry events correlated to actual logical model span; fixed codes/status/delay/duration, no raw body/header/URL/exception. Distinguish body EOF vs response close and SDK finalized response; transport counts mean observed local dispatches, not remote execution; unknown/null for injected unmanaged fixtures or preflight without established transport. Actual token usage still derived once per successful SDK model response; failed attempt token costs unknown. Settings in immutable snapshot. Session limits, queue, cancellation and stale-run recovery remain #53E. No campus provider run by assistant.

Provider controls integrated via PR #66; 247 offline tests passed. The two provider settings take effect automatically with the defaults in existing environments. Managed native calls use direct configured endpoint without ambient proxies. Session aggregate enforcement is integrated in #53E, below.

#53E: the new queue setting applies automatically. Interactive session limits derive from unchanged operator settings: at most 3 turns, 48 tools/120 model turns/126 transport attempts/6 retries/540 active seconds by default; ordinary session one turn. These are native execution ceilings, not guarantees of wall-clock completion including cleanup. Human/queue wait excluded. Workspace ownership requires POSIX local filesystem; no configured active-run variable or proxy/fallback change.

## Automatic workflow recovery (ADR-042 / #71, integrated)

| Setting | Default | Accepted values |
|---|---|---|
| PLANFORGE_AUTO_RETRY_RUN | false | true or false (lowercase) |
| PLANFORGE_MAX_RUN_RETRIES | 1 | integer 0–1 |

Both must permit recovery. Managed sessions reserve at most one additional full turn; default one-shot ceilings with recovery enabled are 2 runs, 32 tool calls, 80 model turns, 84 transport attempts, 4 transport retries and 360 active seconds. Interactive sessions reserve at most 4 runs with only two answered clarification rounds. Each run retains existing limits. These are upper bounds, not actual usage. No new provider retries are implied within a logical turn. Never enable recovery to bypass Retry-After, cancellation or validation. PR #72 integrated and offline verified (278 tests).

## Phase 01 audit (ADR-045)
No environment-variable or default changes. MAX_REVISIONS=2 still allows three attempts per specialist and three validation attempts per run; rejected malformed check_candidate arguments consume one validation and one aggregate tool attempt, never an actual callback. Optional advisory cap stays two per tool per run. Empty finalized Critic output may qualify for existing opt-in automatic recovery only with application-classified current failure, healthy journal and remaining reservation. A repaired intermediate validation failure no longer blocks later eligible recovery; unresolved validation/unsafe/known current semantic revise-only failures remain ineligible. No increased time, model, transport, tool or retry ceiling. See PHASE_01_AUDIT.md.

ADR-048: no setting, dependency or limit changes. Advisory envelopes report both current-tool scalar and full map; explicit output exports use owner-only POSIX creation. See CONTRACTS and LOCAL_VALIDATION.

P02-01: KnowledgeRetriever.from_settings(settings) consumes the existing trusted knowledge_dir; the standalone module function uses the bundled default index. The native integration must explicitly apply settings.rag_top_k when top_k is omitted. No new environment variables. The original standalone #6 preceded native retrieval; #7 now supplies the Architect-only tool.

P02-02 native tool uses existing PLANFORGE_KNOWLEDGE_DIR (lazy per-bundle index) and PLANFORGE_RAG_TOP_K (omitted top_k). Fixed three retrieval attempts within shared aggregate limits; no added setting. Missing/invalid corpus is a controlled optional-tool error, not a provider fallback or new workflow recovery trigger.

P02-03: no new environment settings. Existing knowledge_dir default includes knowledge_base/imported when explicitly installed; standalone and native searches remain local, no auto-download. Expanded corpus resource ceilings are fixed as documented in CONTRACTS.md. Importer downloads only the checked manifest from pinned raw GitHub URLs and has separate download limits. Restart/new run after installing because index snapshots are immutable.

P03-01 uses existing PLANFORGE_DB_PATH via ProjectRepository.from_settings; separate from PLANFORGE_JOURNAL_DB_PATH. No new environment settings. Reject redirected project paths before resolution; repository refuses linked/nonregular files and mismatched schema. Existing journal configuration is unchanged. No project DB created on regular CLI planning through 03.1.

P03-02 adds no env settings. Trusted host passes selected DB/journal paths in private temporary startup scope, not MCP args; fixed Python executable and repo cwd, SDK OS allowlist only, no dotenv or LEHMUS_API_KEY in child. The SDK's standard OS values are checked for configured credential before launch. The child refuses unexpected environment keys. No network listener.

P03-03 uses the existing DB paths and limits without new environment settings. Selected-project runs disable automatic workflow recovery regardless of its setting; the default no-project path retains configured behavior. Use separate synthetic DB paths for live acceptance; never overwrite actual user data.

## Pre-Phase 04 audit boundary (ADR-057)

No new settings or defaults. Both database paths must be unredirected local paths; journal storage checks its open file identity before transactions and refuses disappearance/replacement rather than implicitly recreating it. `--journal-mode metadata` also applies to explicit project creation, and operator metadata policy cannot be upgraded. Read-only project list/show do not initialize storage or acquire the manager lease. Selected-project context uses the existing bounded input allowance and excludes historical source rows and citation IDs.

Historical Phase 04.1 (ADR-058; retired): no new environment variables. The launcher loads Settings and passes ui_port to Streamlit at 127.0.0.1 with usage telemetry disabled. Existing operator config cannot be changed through the UI; restart to apply changes. Provider credential status is only configured/not configured. Request, positive capacity, Critic, permitted capture mode, optional existing project and unselected clarification are explicit user controls. Automatic recovery remains governed by trusted operator settings and disabled for selected-project mode. Metadata policy cannot upgrade.

## Custom frontend migration (ADR-061)
No new settings in WEB.0 or WEB.1. WEB.1 reuses PLANFORGE_UI_PORT for a loopback-only single-worker API; do not run another manager against the same journal simultaneously. No browser provider key or .env distribution. New configuration only through Settings, example/docs/tests. WEB.1 uses per-process random CSRF capability (not an env value); exact Host/Origin for configured loopback port. WEB.2 dev proxy changes require explicit validated contract.

ADR-063 adds no environment variables. Workspace safe typed limits and provider-ready status are read-only; provider-ready is configuration readiness, not a live connectivity test. Settings/help must not mutate operator settings or expose credentials.

WEB.5F (ADR-080): legacy launcher removed; the same PLANFORGE_UI_PORT and other Settings remain unchanged. No database migration or new env setting. The compiled service remains localhost-only. Demo-specific 32,000-character / 120-second / 420-second overrides are operator settings, not changed global defaults.

### Phase 05.1 container launcher

No new environment setting. Native API and compiled UI still bind 127.0.0.1. The exact operator flag `--container` requires `--serve-ui` and binds 0.0.0.0 inside the container on the existing PLANFORGE_UI_PORT. No arbitrary host option, proxy-header trust, extra worker or reload. Do not run this mode directly on a host or publish to a LAN/public interface. Compose must publish only 127.0.0.1 on the same port, on a dedicated trusted bridge; local HTTP security still requires exact Host/Origin/CSRF. Actual local container networking acceptance passed in Docker CI (#12).

### Phase 05.3 Compose runtime

No new application environment variables. Compose reads the allowlisted existing Settings keys via shell/.env interpolation (shell takes precedence). Empty/unset values use documented defaults; LEHMUS_API_KEY may be empty. Unlike native launches, Compose fixes PLANFORGE_DB_PATH=data/planforge.sqlite3, PLANFORGE_JOURNAL_DB_PATH=data/execution.sqlite3 and PLANFORGE_KNOWLEDGE_DIR=knowledge_base to the container layout; never silently redirect the shared lease to another path. PLANFORGE_UI_PORT selects the same host/container port; host publication remains loopback-only. Do not print or share rendered Compose configuration or container inspection, which can include runtime credentials. Docker administrators are trusted; this is not a secret store or public auth. Read-only root, named local data volume and bounded private tmpfs; 45s stop grace, container-only 15s HTTP graceful shutdown timeout, existing 15s Workspace join. Health is local readiness only. See [Phase 05](PHASE_05.md) for acceptance.

### Demo and host launcher (Phase 05)

`bash start.sh` (normal) and `bash start.sh --demo` (owner-local seed) invoke Compose from repo root; shell values override the root .env, so LEHMUS_API_KEY= explicitly disables a configured key. Both use the same provider key/base URL/model/mode settings. A separate Compose-only PLANFORGE_DEMO_SEED is the absolute private seed-copy mount path; it can be exported or placed in local .env, is not an application setting and is never passed into Settings. Demo overlay fixes database paths under data/demo and max input 32000, attempt timeout 120, run timeout 420, retention 365 days/250 runs/1024 MiB total/32 MiB per run, auto retry false; other settings inherit base Compose. This is a fixed demo policy, not changed global defaults. `--no-build` reapplies runtime settings through Compose without building. The host launcher prints the actual loopback URL after readiness; no key is printed. The .env is not copied into image layers; Docker administrators can inspect runtime env, so do not share unfiltered configuration. See [DEMO_SAMPLES.md](DEMO_SAMPLES.md).
