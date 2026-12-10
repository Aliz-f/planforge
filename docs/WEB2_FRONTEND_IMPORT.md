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
