# Security and safety

## 1. Threat model

PlanForge is a single-user local planning tool on a trusted host. It is not designed for untrusted network clients, multi-tenant authentication, arbitrary code execution or autonomous deployment. Local administrator and Docker access are trusted. A public deployment would need different identity, authorization, isolation, rate limits and data handling.

## 2. Boundary design

| Threat | Control |
|---|---|
| Prompt injection or untrusted retrieved content | Treat user text, knowledge and project data as data; fixed tool ownership, strict schemas and independent acceptance gates |
| Fabricated tool or citation evidence | Native callbacks, invocation-bound publication and observed-source membership |
| Unsafe write | Exact trusted host authorization, explicit human consent, expected project revision, no historical save authority |
| Resource exhaustion | Input/body bounds, tool/model/revision/queue/deadline limits, journal quotas and bounded retrieval |
| Duplicate run or replay | Single workspace owner, stable intent ID, no automatic replay of started response or ambiguous write |
| Credential exposure | Local dotenv, redaction before capture, no keys in browser or MCP environment; no raw provider error/header dump |
| Cross-origin local browser request | Exact Host/Origin/fetch-site, case-insensitive duplicate checks, JSON/CSRF admission, no wildcard CORS |
| Malformed JSON | Bounded body, UTF-8, strict finite numeric data, duplicate-key checks and typed request validation |
| Untrusted UI content | Escaped rendering, restrictive CSP, no untrusted HTML/script injection, no arbitrary static file serving |
| Accidental redistribution | Ignored private DB/export/import paths, explicit Docker allowlist, owner review before release |

The model is never trusted to declare itself successful, mutate settings, run arbitrary shell/code or authorize a database write. RAG source membership is a provenance control, not semantic fact checking. MCP scope is not an OS sandbox.

## 3. Provider and failure

Managed execution uses absolute deadlines. Eligible buffered requests may retry only before headers and within budgets; response-body timeouts do not replay. Automatic whole-workflow recovery is disabled by default; cancellation is cooperative and restart does not resume incomplete model/tool actions. Error and incomplete states do not expose an accepted plan or grant save permission.

## 4. Privacy and storage

Keep .env private and do not share raw API requests, rendered Compose config, private journals or SQLite files. Redaction reduces risk but cannot identify every unknown secret or residual sensitive content. Metadata capture omits visible payloads when desired. Retention can prune diagnostic data; accepted revisions live in a separate store. Explicit export and private sample review are required before redistribution.

## 5. Evidence and limits

The verified suite tests strict HTTP admission including fragmented bodies and mixed-case duplicate headers, injection and unsafe delegation, exact candidate/reference checks, secret canaries, native save authority, retry/cancellation, restart and conflict behavior. Compiled Chromium verifies CSP and inert untrusted text; Docker tests exercise local publication and nonroot read-only runtime. These are bounded regression checks, not a comprehensive vulnerability assessment. Prior generated plans sometimes missed security controls despite Critic approval; independent human evaluation remains necessary. See [evaluation](EVALUATION.md).
