# Build-only frontend toolchain; the final image receives only dist/.
FROM node:22.16.0-bookworm-slim@sha256:048ed02c5fd52e86fda6fbd2f6a76cf0d4492fd6c6fee9e2c463ed5108da0e34 AS frontend-build
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN test "$(node --version)" = v22.16.0 \
    && test "$(npm --version)" = 10.9.2 \
    && sha256sum package.json package-lock.json > /tmp/frontend-lock.sha256 \
    && npm ci --no-audit --no-fund \
    && sha256sum -c /tmp/frontend-lock.sha256
COPY docs/openapi.json /build/docs/openapi.json
COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/dev/localProxy.ts ./dev/
COPY frontend/scripts/generate-api.mjs frontend/scripts/verify-production.mjs ./scripts/
COPY frontend/public/favicon.png ./public/
COPY frontend/src/ ./src/
RUN npm run verify:api && npm run typecheck && npm run build \
    && npm run verify:production && sha256sum -c /tmp/frontend-lock.sha256

# Use the same Python base for dependency installation and runtime. Python
# patch updates within the documented 3.12 line are allowed only through
# a reviewed digest update and regression build. Pins from CI 48681354547.
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS python-base
FROM python-base AS python-build
COPY --from=ghcr.io/astral-sh/uv:0.13.9@sha256:d3b601f0c7b118bc1753febf7c41cc80981df678445e0254284eecf84db79a7d /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /build
COPY pyproject.toml uv.lock ./
RUN test "$(uv --version | cut -d ' ' -f 2)" = 0.13.9 \
    && sha256sum pyproject.toml uv.lock > /tmp/python-lock.sha256 \
    && uv sync --locked --no-dev --python /usr/local/bin/python3.12 \
    && sha256sum -c /tmp/python-lock.sha256

# Application source and dependencies are root-owned and readable by the
# unprivileged runtime. Only data and private temporary/home storage need writes.
FROM python-base AS runtime
ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/home/planforge
RUN groupadd --gid 10001 planforge \
    && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /home/planforge --shell /usr/sbin/nologin planforge \
    && install -d -m 0700 -o 10001 -g 10001 /home/planforge /app/data
WORKDIR /app
COPY --from=python-build /opt/venv /opt/venv
COPY planforge/*.py ./planforge/
COPY planforge/api/*.py ./planforge/api/
COPY prompts/*.md ./prompts/
COPY knowledge_base/README.md ./knowledge_base/
COPY knowledge_base/architecture/*.md ./knowledge_base/architecture/
COPY knowledge_base/backend/*.md ./knowledge_base/backend/
COPY knowledge_base/databases/*.md ./knowledge_base/databases/
COPY knowledge_base/deployment/*.md ./knowledge_base/deployment/
COPY knowledge_base/reliability/*.md ./knowledge_base/reliability/
COPY knowledge_base/security/*.md ./knowledge_base/security/
COPY knowledge_base/testing/*.md ./knowledge_base/testing/
COPY --from=frontend-build /build/frontend/dist/ ./frontend/dist/
# COPY can preserve restrictive permissions from an owner's local checkout.
# Normalize only immutable, explicitly packaged application files; leave the
# virtualenv executables, private data directory and runtime home untouched.
RUN find /app/planforge /app/prompts /app/knowledge_base /app/frontend -type d -exec chmod 0755 {} + \
    && find /app/planforge /app/prompts /app/knowledge_base /app/frontend -type f -exec chmod 0644 {} +
USER 10001:10001
EXPOSE 8501
# Do not publish this port publicly. Compose will restrict host publication
# to loopback; the explicit listener is not public authentication.
CMD ["/opt/venv/bin/python", "-m", "planforge.api", "--serve-ui", "--container"]
