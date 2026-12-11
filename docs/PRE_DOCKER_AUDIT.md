# Pre-Docker integration audit — 2026-12-10

Scope: WEB.5 draft PR #117, branch feat/web5-frontend-acceptance, accepted WEB.4 main e9a1873c94240c01faba212d134a0c0b8987441b. Targeted cross-layer review, not exhaustive line-by-line audit or penetration test. No actual provider, private database, .env or Docker engine used.

## Phase inventory

| Phase | Integration reviewed | State |
|---|---|---|
| 00 | uv locked environment, configuration, CI, repository rules | Accepted foundation |
| 01/01.6 | Native agents, exact validation/publication, clarification, alternatives, optional Critic, planning tools | Previously functionally accepted; no model/budget changes |
| 01.7 | Managed lifecycle, redacted journal, retention, recovery, cancellation | Previously accepted; authoritative live receipt deletion protection corrected |
| 02/02.3 | Architect-only Markdown TF-IDF, imported corpus, observed-source membership | Previously accepted; expanded import is optional operator-local data |
| 03 | Project repository, scoped MCP stdio, explicit native receipt, immutable revisions | Previously accepted; offline tests exercise actual subprocess, two saves and restart against loopback gateway |
| 04/WEB.0–4 | Shared bridge, typed REST/SSE, generated schema, exact execution/roadmap | Merged and accepted |
| WEB.5 | Compiled SPA, dashboard, parity, security, accessibility, cutover | Draft; exact-head regression and owner real-provider gate required |
| 05 | Docker, persistent volumes | Not started |
| 06/07 | Wider semantic/operational evaluation, final report/submission | Planned |

## Findings

- Single journal deletion now checks live unused save receipt in the authoritative manager; direct API bypass rejected. Explicit retention semantics unchanged.
- Browser authorization refresh preserves last valid CSRF token during overlapping GETs, does not overwrite a newer successful token with older response, and rejects pending responses after explicit clear. Server enforcement unchanged.
- History parity: state/capture/UTC date filters on the current loaded keyset page, server-side exact project filter; read-only distinct terminal run comparison using recorded summary metrics and complete recorded artifacts only. Missing measurements stay unavailable; no live substitution, semantic equivalence or save authority. Separate from immutable project revision comparison.
- Trailing-slash route panel and settings selection normalized; browser test helper supports native disclosures; native retained comparison scenario after restart.
- Documentation reconciliation distinguishes historic gates from current work. ADR-048 already fixed the historical advisory counter metadata issue.
- No dependency lock, model, provider, schema, native acceptance, budget or prompt changes.

## Verified evidence

Navigation baseline 25290dbf26eb71070a035fcc52c959ae49a03b72: [frontend](https://github.com/Aliz-f/planforge/actions/runs/48630790808), [Python](https://github.com/Aliz-f/planforge/actions/runs/48630791588), [advisories](https://github.com/Aliz-f/planforge/actions/runs/48630790469) all succeeded.
Receipt/CSRF correction d4a51c0872c9c423475d8687297d32783a6e7b29: [frontend](https://github.com/Aliz-f/planforge/actions/runs/48632960930), [Python](https://github.com/Aliz-f/planforge/actions/runs/48632960997), [advisories](https://github.com/Aliz-f/planforge/actions/runs/48632960966) all succeeded.
History candidate fa9c42955b218d8d314be6b5d62860087b714faa: Python/advisory/frontend unit-build succeeded; browser helper failed to click native summary. 729dbc5277702b885c199ccdebe71e295f1a4f7a corrects helper and adds route/comparison regression. Exact latest PR CI required.

## Phase 05 prerequisites

1. Build locked Node 22.16.0/npm 10.9.2 stage (npm ci, verify API, build, verify production); Python 3.12 pinned uv with uv sync --locked --no-dev. Copy only compiled assets and required source/seed corpus. No runtime Node, npm, network installs or unreviewed lock changes. Measure SDK footprint without casually replacing verified native framework.
2. Current Uvicorn binds 127.0.0.1. Bridge port forwarding cannot reach container-only loopback listener. Explicit container-mode listener and host publication on 127.0.0.1 only, isolated network, no untrusted adjacent containers; preserve exact Host/Origin/CSRF, no forwarded-header trust or wildcard CORS. Test from host and hostile origins/hosts. Not public multi-user.
3. Entire app data directory on local POSIX volume, both SQLite databases and stable journal manager lock/sidecars; distinct paths, regular files, nonroot writable UID and restrictive modes. No NFS/shared replicas. Verify simultaneous owner rejection, graceful SIGTERM, abrupt termination recovery, restart persistence and immutable history. Never unlink the lock.
4. MCP child via same locked sys.executable with minimal environment, writable private temp location, no provider key, scoped stdio; no public MCP service. Verify native save/read in container.
5. Include tracked seed Markdown and attribution; optionally mount explicitly imported licensed corpus read-only under knowledge_base/imported, never hide seed or silently redistribute local imports. Prior 748 documents/11,942 chunks and 90% Hit@5 refer to owner import evidence, not image contents. Verify actual corpus/provenance/retrieval.
6. Runtime credential injection only, never build args/layers, bundle, logs, health or MCP environment. Root .dockerignore is defensive; review explicit COPY allowlist and image layers. Exclude real data, local exports, caches, Git history and unreviewed imports.
7. GET /health shows manager readiness, not provider or saved-project availability. Verify both DB operations, VPN DNS/TLS from container and controlled provider failure. No TLS bypass.
8. Complete WEB.5 owner gate, retire legacy using uv-generated lock and regression, standard merge #117 and exact merged-main CI, retain source ref, then #12 from verified main.

## Remaining owner acceptance

Stop other PlanForge instances, use current candidate and existing local course credential without printing it. Use fresh private stores:

```bash
mkdir -p data
audit_dir="$(mktemp -d "$PWD/data/web5-owner.XXXXXXXX")"
export PLANFORGE_DB_PATH="$audit_dir/project.sqlite3"
export PLANFORGE_JOURNAL_DB_PATH="$audit_dir/execution.sqlite3"
export PLANFORGE_JOURNAL_MODE=detailed
uv sync --locked
(cd frontend && npm ci && npm run verify:api && npm run build && npm run verify:production)
uv run --locked python -m planforge.api --serve-ui
```

Open configured local port. Create synthetic project; generate explicit-capacity selected-project plan with Critic, inspect actual Architect RAG sources and exact approving review. Save with consent as revision 1. Stop/restart with same isolated environment. Verify history and revision 1, continue additively, save revision 2 and compare immutable revision 1. Verify diagnostic run comparison and actual exports; stop before CLI owner/read parity checks. Keep data local; report redacted observations, exact commit and outcome only. Report incomplete/refused plans honestly. Final owner layout acceptance is separate from offline synthetic evidence.

[Figma navigation revision](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y?node-id=28-50). Historical original frames retained. See [WEB.5 acceptance](WEB5_ACCEPTANCE.md), [configuration](CONFIGURATION.md), [development](DEVELOPMENT.md).


## Corrective regression and design evidence

Exact corrected code `729dbc5277702b885c199ccdebe71e295f1a4f7a` passed all three workflows: [frontend](https://github.com/Aliz-f/planforge/actions/runs/48634033981) 66/66 tests and real Vite/compiled Chromium; [Python](https://github.com/Aliz-f/planforge/actions/runs/48634034012) 484/484 in 69.580s; [advisories](https://github.com/Aliz-f/planforge/actions/runs/48634034053) both jobs succeeded. Actual browser logs confirm native loopback MCP save, restart, additive revision 2, immutable revision 1, exact recorded plan comparison and no recorded CSP violations in normal compiled use. Synthetic loopback model gateway, not actual Lehmus.

Figma [Runs](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y?node-id=28-2744) now includes the collapsed page filters and diagnostic comparison. New [expanded comparison](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y?node-id=35-103) is an editable synthetic state; screenshot visually checked, 151 descendants, Inter and no raster fills. Original design history preserved. This is not a new all-screen visual acceptance or actual model evidence.

For CLI parity after stopping the web owner, use `uv run --locked python -m planforge.cli --project-show ID --revision 1` and `--revision 2` with the same isolated environment. Compare revision 1 against its previously captured JSON; verify revision 2 additive changes. Keep exports in the ignored audit directory. Do not copy private inputs into an issue.


## Guided owner acceptance

Exact audit head `89bac6c653289ba815d88d7d86cf55c0ff28f7f4` all three CI workflows passed: [Python](https://github.com/Aliz-f/planforge/actions/runs/48635284717) 484/484 in 91.450s, [frontend](https://github.com/Aliz-f/planforge/actions/runs/48635284806) 66/66, Vite and compiled actual Chromium, native loopback MCP and retained comparison, 21 capture artifact verification; [advisories](https://github.com/Aliz-f/planforge/actions/runs/48635284731) both succeeded.

With campus/VPN connected and the official local credential already configured, use a clean checkout of the current draft branch. Build the production assets, then run the guided owner-only helper:

```bash
uv sync --locked
(cd frontend && npm ci && npm run verify:api && npm run build && npm run verify:production)
uv run --locked python -m scripts.web5_owner_acceptance
```

The helper creates fresh private stores, chooses a local port, launches the real compiled service twice, and performs only read-only HTTP/CLI verification. The owner creates the synthetic project, generates both plans and explicitly approves each save in the browser. It validates exact saved plan fields, native tool/transport/consent evidence, additive continuation, immutable revision 1 and CLI parity. The final JSON is safe summary evidence only; keep raw stores/logs local. An incomplete run stops acceptance without automatically retrying or deleting any data. Visual/export checks are reported by the owner, not inferred from automated reads. CI exercises the verifier with the existing actual native loopback browser scenario; that does not verify the official Lehmus endpoint. No legacy retirement or merge before actual owner acceptance.


### Current handoff (2026-12-11)

Owner recorded-pair acceptance at 86904d7, actual native browser saves, immutable snapshots, restart, CLI parity, all 15 exports and owner browser inspection verified; missed second live pre-save observation explicitly qualified. WEB.5F retirement 5285185 removed obsolete Streamlit dependency/presentation and preserved shared contracts. Exact final PR/main CI and integration passed via #117/#118. Phase 05 is now in development on draft #119; see [PHASE_05.md](PHASE_05.md) for current gates. Review local seed redistribution and offline installation separately. See WEB5_ACCEPTANCE.md.
