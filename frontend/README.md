# PlanForge custom frontend (planned)

The approved 17-screen [Figma design](https://www.figma.com/design/1S8Q8q1ivYX6TQUTZ0x01y) is the visual specification. This directory is reserved for the React/TypeScript application; it is not runnable yet. Start only after the versioned API foundation is integrated. See [migration plan](../docs/PHASE_04_WEB.md) and [implemented API](../docs/WEB_API.md).

Planned structure: src/app (routes/layout/context), src/features/execution, src/features/roadmap, src/features/projects, src/features/history, src/features/planning, src/shared (components/API/types). Use npm with a committed package-lock.json and npm ci; add manifest and real generated lock together in WEB.2. Never add mock runs to production views, provider keys, generated bundles, dependencies or real diagnostic exports to Git. Test fixtures must be synthetic and clearly marked. API calls go to the local same-origin service (development proxy); no direct browser access to provider, SQLite or MCP.

## WEB.2 handover

WEB.1 local API accepted via #106 (472 offline tests on exact PR/main). Read `docs/WEB_API.md` and `docs/openapi.json` from current main before implementing the shell; generate types from the accepted schema. After verified #108/#109 audit integration (see [audit](../docs/PRE_WEB2_AUDIT.md)), start a scoped WEB.2 branch, choose supported Node LTS/npm and generated lock, validate dev proxy exact local origin/Host/CSRF without widening the trust boundary. No navigation-driven model invocation or mock runtime data. Preserve existing CLI and temporary Streamlit until WEB.5.

Use typed PlanResult/project fields, paginated lists, real elapsed/outcomes, read-only safe settings/help and latest native continuation. Do not copy sample settings from Figma. Validate original browser Host/Origin at loopback dev proxy before controlled upstream rewrite; forward CSRF unchanged. See WEB_API for full requirements.
