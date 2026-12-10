# WEB.2 frontend import audit — #110 (staged, not accepted)

Source: owner supplied `PlanForge — Frontend.zip`, SHA-256 `38c9db8d35333cc6315d71781d9704213106b083af00ea62aea9b62b77b7cb5e`. Original ZIP preserved. Baseline `553c72be158fb0f13ae94d0198c098a454a9d634`. [Figma design](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y), [migration plan](PHASE_04_WEB.md), [API](WEB_API.md), [OpenAPI](openapi.json).

## Findings and staged corrections

| Finding | Staged correction / remaining work |
|---|---|
| 17 source screens with sample visuals, no browser verification | preserve in explicit dev-only design preview; production shell shows honest unavailable states until D/E, no sample data |
| fixed sidebar project/run and arbitrary URL fixture alias | derive navigation from exact route; preview accepts only known fixture IDs, separate live sample ID, unsupported records unavailable |
| tab switch changes plan provenance and save eligibility | retain saved revision provenance across preview tabs; no save eligible; actual save only exact native receipt in WEB.4 |
| direct mock imports and invented REST interfaces | move all original visual features/types/fixtures into isolated src/preview; discard unused misleading command adapters; production route graph never imports preview; actual generated schema client and mapping D/E/3/4 |
| oversized two page files | split eight execution and seven roadmap page views; shared component collections retained for later real-data adaptation |
| Figma Vite custom tooling/public host | minimal Vite config, strict loopback port, no CORS, no proxy until D; exact-origin and CSRF proxy tests remain required |
| pnpm lock and unpinned JS | pin exact direct versions from original resolved lock; Node 22.16.0/npm 10.9.2; generate npm lock via actual Actions, commit manifest and lock together; no hand edits |
| preview list/history/unknown revision issues | map all sample projects, show unavailable unknown IDs, explicit comparison pair, continuation query uses selected project; real pagination D/E |
| fixed Gantt axis / overlapping dependency rows | scale ticks and bars from supplied schedule, unique rows per group; backend remains scheduling authority |
| missing accessible modal behavior | use native modal dialog, unique title, Escape and focus restoration; browser verification pending |
| unverified font binary and generated instructions | exclude binary and Figma tooling; local Inter/system fallback, licensed bundled font may be separately reviewed; retain suitable custom shared UI primitives pending documented shadcn decision |

## Verification so far

Local Node 22.16.0/npm 10.9.2. `npm test`: six dependency-free tests pass (exact route identity, malformed identity, production source separation, local config, preview provenance and no production command). 52 TypeScript source/config files parsed, no syntax or unresolved local imports detected. `npm install --package-lock-only --ignore-scripts --no-audit --no-fund --fetch-retries=0 --fetch-timeout=5000` failed to resolve registry (EAI_AGAIN; bounded command timed out); `npm run typecheck` TS2688 missing node types; `npm run build` vite not found. Neither full check accepted. No browser, component DOM, dependency vulnerability or provider/DB test yet.

Initial staged commit intentionally has no package.json until generated npm lock is available. Temporary Actions workflow materializes the exact reviewed manifest and generates lock, exposes only lock/manifest bytes and SHA to retrieval, then installs and checks source. Replace temporary workflow with permanent CI and commit manifest + real lock together only after verification. Do not merge draft or mistake synthetic preview for working application. Maintain existing Python CI and native authority. Next: verify CI, correct any type/build errors, verify production output has no preview fixture markers, record exact commit evidence and continue D/E.

## Generated lock and verification handover

Temporary Actions run [48584288855](https://github.com/Aliz-f/planforge/actions/runs/48584288855) on source `badb226e4dd5d61bc6a95dc360e88dca7bac2864` generated npm lock v3 using Node 22.16.0/npm 10.9.2. The 145 package records resolve through the npm registry (including six bundled optional WASM dependencies covered by their parent artifact). `npm ci` installed 100 packages; six tests passed. Typecheck initially failed on two possibly undefined route IDs and one unused variable; corrected in `c2d55c7c6cbd214b9f345677faa577cd1a00a9be`. The temporary workflow was replaced with permanent locked frontend CI; production and separate preview bundles must pass. Manifest SHA-256 `012a1baa8126ee53f8a6a0cabcfe9e756a9fcabfb18b54c1302c431693aa3f8d`; lock SHA-256 `061ffc84ef09bf980bc88ba0a5e7330cba63fd21c6e84e843d77d3003409eac7`; lock Git blob `d45505dfcc113c57438f4f049a6564a9aa7cc6e7`, independently calculated from CI-produced bytes. Neither lock was hand-edited. The first failed check remains in history. See PR #111 for subsequent exact-head CI evidence. No live provider/database, browser, dependency security audit or API integration claim. C is a staged foundation, D/E real runtime integration remain open.

## C final staged verification and D handover

Exact C draft head `abd3e15eb4115db3496773feb95627177c87d9ec` passed [frontend CI 48585634206](https://github.com/Aliz-f/planforge/actions/runs/48585634206) and [Python CI 48585634320](https://github.com/Aliz-f/planforge/actions/runs/48585634320). D corrected code `a0da9dcd1e5bb1c524e89a159d5e2698a564ea42` passed [frontend checks 48588602086](https://github.com/Aliz-f/planforge/actions/runs/48588602086) (18 Node tests, generated contract equality, strict typecheck, production build/isolation, preview build, unchanged npm lock, real Vite/Uvicorn integration). Initial D code `8b909278f0855d8f9e5cb5571bc24812d0aaa752` [48588043171](https://github.com/Aliz-f/planforge/actions/runs/48588043171) failed typecheck on `Object.hasOwn` against ES2020 lib; corrected lib to ES2022, kept build target ES2020 and modern local browser requirement. No dependencies or lock changes.

C remains staged within WEB.2 #110/#111, not merged. D transport is documented in [WEB2_TRANSPORT](WEB2_TRANSPORT.md); E real Workspace and subsequent views remain pending. The initial local npm DNS issue was worked around with the verified CI-generated lock; no additional package dependency was introduced in D.

## E handover

Code `691327ad7b07487e0adadaaa196daab6d769485e` [frontend checks 48591144015](https://github.com/Aliz-f/planforge/actions/runs/48591144015) passed 26 tests, strict typecheck, generated contract equality, production/preview builds, fixture isolation, unchanged npm lock and actual Chromium 158.0.8127.88 on Vite/Uvicorn temporary SQLite stores. [Python CI 48591144246](https://github.com/Aliz-f/planforge/actions/runs/48591144246) also succeeded. Browser verified keyset pagination, actual project creation, exact revision 0, selected and standalone admission, duplicate-click protection, refresh/history/settings, mismatch/missing identity, 390px viewport and no persistent browser storage. One actual create, two browser planning submissions, exactly one additional transport test dispatch, no implicit reruns or saves. The initial integrated code `087216fd1162d9d2d2eff97a5abdfe73daa38906` [48590649224](https://github.com/Aliz-f/planforge/actions/runs/48590649224) failed typecheck on an unused import; corrected. Final follow-up preserves unknown operation journal linkage and verifies it in existing unit test; exact final head CI required.

The original preview remains design-only. Real Workspace is separate and reuses the established design tokens and components; detailed execution and roadmap remain staged. See [WEB2_WORKSPACE](WEB2_WORKSPACE.md).
