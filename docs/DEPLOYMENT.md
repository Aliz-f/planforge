# Running and deploying PlanForge

## 1. Local-only deployment

PlanForge targets a trusted operator on one POSIX local machine. Use Docker Engine 28+ and Compose v2 with --wait support, or native Python 3.12 and the compiled frontend. It is not a public service. Do not publish port 8501 to all host interfaces, attach untrusted peers or expose it through a public reverse proxy.

### Docker startup: choose normal or demo

~~~bash
test -f .env || cp .env.example .env
bash start.sh
# Reuse existing image when intentional
bash start.sh --no-build
~~~

This is normal mode, without imported sample projects. The first volume starts empty; subsequent starts retain your own data. The launcher uses Compose project planforge and prints the actual healthy loopback address. Shell values override .env. The normal named data volume retains both databases and lease. The container runs a single nonroot Uvicorn worker; the explicit internal listener binds all interfaces inside the container but the host mapping is restricted to 127.0.0.1. No public authentication is implied.

### Docker startup with existing sample projects

An optional demo mode uses the original reviewed historical seed, not synthetic preview fixtures. It contains the empty project, Task manager (2 accepted revisions), Library catalog (3), Inventory tracker (4) and Support desk (5), totaling 19 snapshots and 35 journals. Each has a revision 0. Read [sample project details and verified seed preparation](DEMO_SAMPLES.md).

~~~bash
docker compose -p planforge -f compose.yml stop
LEHMUS_API_KEY= bash start.sh --demo
~~~

The seed is not tracked or bundled. Demo mode requires host Python 3.11+ and setfacl for automatic preparation. The launcher checks an explicit seed, a verified cache, the exact local archive in data/, or downloads the pinned demo-samples-v1 release asset. The published private sample release is available to authorized readers; authenticate gh when required, or use the exact local archive for offline preparation. See the demo guide for manual UID mapping and overrides. Demo bootstraps a dedicated fresh volume once; later launches reopen it. The default mount is data/demo-auto-seed; explicit manual mounts require their configured path. Browsing uses no model calls. Configure a key and omit the empty override for new planning. Both modes use the same port by default and can use --no-build. Stop one before starting the other unless ports differ.

~~~bash
docker compose -p planforge-demo -f compose.yml -f compose.demo.yml stop
~~~

Keep a custom seed path configured when using a manual override. Normal and demo data are separate; switching modes does not migrate or overwrite either.

### Stop and recreate normal mode

~~~bash
docker compose -p planforge -f compose.yml stop
docker compose -p planforge -f compose.yml up -d --force-recreate --wait
docker compose -p planforge -f compose.yml down
~~~

These commands preserve the named volume. Never use down --volumes on retained data. Do not delete the manager lease to bypass a live owner. Stop other deployments on the same port first. Native data is not automatically migrated to Docker.

## 2. Image design

~~~mermaid
flowchart LR
    A["Pinned Node build + npm ci"] --> B["Compiled React dist"]
    C["Pinned Python + uv sync locked"] --> D["Runtime virtualenv"]
    B --> E["Nonroot runtime image"]
    D --> E
    F["Python modules + prompts + bundled corpus"] --> E
    E --> G["Local named data volume"]
~~~

We use multi-stage builds to exclude development tooling, source preview and build dependencies from runtime. Pinned image digests, frozen npm/uv locks and compile/schema verification reproduce the build. The runtime has read-only root filesystem, UID/GID 10001, dropped capabilities, no-new-privileges and private temporary/home storage. Only explicitly packaged modules, prompts, curated knowledge and compiled frontend are included. No .env, private exports, optional imported corpus or demo DB is baked into the image.

## 3. Native deployment and development

Follow the [main README](../README.md) to sync uv, build the frontend and launch python -m planforge.api --serve-ui. Development can use separate Vite on loopback with the API-only command. Do not run simultaneous managers on one journal. No public or production hot reload. See [frontend guide](../frontend/README.md).

## 4. Existing private demo

A separate Compose overlay and named demo volume support a verified local seed. Use [demo setup](DEMO_SAMPLES.md), not normal startup or sample regeneration. The seed must match the pinned original manifest and is initialized only into a fresh demo workspace. A valid existing volume is reopened, not overwritten. The copy mount is read-only; the mutable copy is in its own volume.

## 5. Troubleshooting

| Symptom | Check |
|---|---|
| App not reachable | Printed port, container readiness, competing local service |
| Missing native frontend build | npm ci and npm run build in frontend, then restart |
| Provider not configured | Set key privately in .env; restart |
| Provider HTTP404 or timeout | Model availability, VPN, DNS/TLS and sanitized error; do not retry repeatedly or increase limits blindly |
| Workspace busy | Stop other managers; inspect actual active operation, never remove lease |
| Demo refuses startup | Verify original seed, pin, permissions and fresh isolated volume; do not reset existing data |
| Unknown save outcome | Inspect actual current revision and operation records; do not repeat automatically |

Use [configuration](CONFIGURATION.md), [data](DATA.md) and [security](SECURITY.md) for detailed boundaries. Docker CI passed actual build, local launch, persistence, native test-gateway planning/save and signal recovery; live provider quality is a separate evaluation.
