# Pre-WEB.2 repository consistency audit (#108)

Owner-requested 2026-12-10; [PR #109](https://github.com/Aliz-f/planforge/pull/109), branch `fix/pre-web2-repository-audit`. Baseline passing main `ce3a3d5576edc5aff4e9aa51491c745fa8e404f2` (#107 docs acceptance, source `a40fea6a70552b95e95d34708d34d5ca316ea396`, identical tree `dce2ceb822ecbbd43ea91bc89b77087fd76eb8e2`, main CI 48569148730).

## Scope

Recursive repository inventory (188 entries including directories); active architecture, roadmap, status, contracts, specifications, environment/config, API, tests and Figma mapping; focused review of API, Workspace, manager, journal, project memory, MCP, model parsing, validation, inspection, CLI/UI and relevant retrieval/provider boundaries. Earlier accepted core audits remain applicable; full offline suite rerun. Live Figma metadata checked for all 17 screen IDs; two corrected screens visually inspected. Not exhaustive line-by-line formal verification or automated dependency/SAST/CVE scan. Local private-repository clone DNS and native scanner launcher unavailable; connected GitHub file inspection and Actions used instead.

## Findings and corrections

| Finding | Resolution |
|---|---|
| A1 Event cursor beyond record or sequence gap | Reject future cursor (422); require contiguous event pages. |
| A2 Fixed-size history/project lists and absent real durations | Bounded stable run keyset/project ID pages, filter validation, actual recorded outcome/elapsed_ms. |
| A3 API validation differed from core | Shared printable clarification bounds, strict name/metadata policy and literal true consent. |
| A4 JSON nonfinite exponent and invalid Unicode | Reject invalid HTTP/model/MCP JSON and invalid direct candidate text. |
| A5 Unrelated planning marked historical memory operation unsettled | Separate actual memory activity from unrelated planning. |
| A6 Retained recovery link lost or confused with manual retry | Exact journal linkage, historical reads stay exact, stale cancel rejected. |
| A7 Generic result/limit projections | Typed shared plan/project and safe workspace limits; generated OpenAPI regenerated. |
| A8 Ambiguous Figma continuation copy | Two labels updated to latest revision in frames 8:1005 and 8:783; nodes 8:1177 and 8:963; dimensions unchanged (344×36, 704×16); both screenshots visually inspected. Read-only settings/help, true runtime data, proxy and latest-base contract documented. |
| A9 Active documentation drift | Current gate and implemented API synchronized; historical milestones retained; stage mapping 2/8/7. |
| A10 Duplicate final ASGI body after completion | Track response finish; no second response after completion. |

## Verification

Initial audit CI 48570251307: 474 tests, one new fixture mistakenly supplied literal backslash-n instead of newline (473 passed). Corrected fixture and added focused replay/settlement/parser regressions. [Code CI 48571097446](https://github.com/Aliz-f/planforge/actions/runs/48571097446), exact `1de88dafc05be77a808d4191b1ab63c9f71c9f1e`: **478 tests passed in 93.126s**, compile, framework imports, locked sync and unchanged lock passed. Generated schema from same CI, OpenAPI 3.1, 17 paths/19 operations; normal equality gate restored for final PR/main. No Python dependencies, storage schema, agent orchestration or native save authority changed. No user DB access, campus/provider execution or browser acceptance. React not started.

## Acceptance and residual risk

Require final exact-head PR CI and standard merge, verify original source as second parent/tree and retained branch, merged-main CI and issue evidence. Once all are verified WEB.2 may begin from current main. #104/#55/#56 stay open through WEB.5. Retention can remove anchors, recovery links and recorded data; bounded process-local reconciliation and conservative memory activity remain. Dev proxy/browser integration, responsive/accessibility verification, broader semantic/operational evaluation, third-party vulnerability scan and live provider acceptance remain separate; no assertion that all possible defects are eliminated.

## Final acceptance

2026-12-10: [PR #109](https://github.com/Aliz-f/planforge/pull/109) standard merge `553c72be158fb0f13ae94d0198c098a454a9d634`; retained exact source `4bb696e507f9284f78f5165a9ff1b79f0e8aa6fd` is the second parent, identical tree `881156be9c18743dc2d5ddb5d78a6120a2ef26f2`. [Exact PR CI](https://github.com/Aliz-f/planforge/actions/runs/48572834088) and [merged-main CI](https://github.com/Aliz-f/planforge/actions/runs/48573304498) succeeded, including full locked unittest, compile, schema equality and unchanged lock. #108 closed completed; no browser/live/SAST acceptance claim.
