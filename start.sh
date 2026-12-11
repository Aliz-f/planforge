#!/usr/bin/env bash
# Host-side entry point: start the local Compose service and print its URL.
set -euo pipefail

usage() {
    printf '%s\n' 'Usage: bash start.sh [--demo] [--no-build]' \
        '  --demo      Prepare the verified sample seed and use the separate demo workspace.' \
        '  --no-build  Use the existing local image instead of rebuilding.'
}

demo=false
build=--build
while (( $# )); do
    case "$1" in
        --demo) demo=true ;;
        --no-build) build=--no-build ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

# Locate Compose and its .env from the repository root, not the caller's cwd.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
compose=(docker compose -p planforge -f compose.yml)
if "$demo"; then
    # A Docker-only normal launch does not need host Python or ACL tooling.
    # Demo preparation runs before Compose, with no provider call.
    if ! command -v python3 >/dev/null 2>&1; then
        printf '%s\n' 'Demo mode requires host Python 3.11+ for seed preparation.' >&2
        exit 1
    fi
    PLANFORGE_DEMO_SEED=$(python3 scripts/prepare_demo_seed.py)
    export PLANFORGE_DEMO_SEED
    compose=(docker compose -p planforge-demo -f compose.yml -f compose.demo.yml)
fi

if "${compose[@]}" up "$build" -d --wait --wait-timeout 90; then
    :
else
    result=$?
    printf '%s\n' 'PlanForge did not become ready. No workspace was removed.' >&2
    exit "$result"
fi

# Read only the published port metadata, never render the Compose environment
# or inspect container configuration (which can include provider credentials).
container=$("${compose[@]}" ps -q planforge)
if [[ ! "$container" =~ ^[[:xdigit:]]{12,64}$ ]]; then
    printf '%s\n' 'Cannot identify the running PlanForge container.' >&2
    exit 1
fi
binding=$(docker inspect --format '{{range $port, $bindings := .NetworkSettings.Ports}}{{range $bindings}}{{printf "%s %s %s\n" $port .HostIp .HostPort}}{{end}}{{end}}' "$container")
if [[ ! "$binding" =~ ^([0-9]+)/tcp\ 127\.0\.0\.1\ ([0-9]+)$ ]] ||
   [[ "${BASH_REMATCH[1]}" != "${BASH_REMATCH[2]}" ]]; then
    printf '%s\n' 'Unexpected port publication. No browser URL advertised; inspect the local deployment.' >&2
    exit 1
fi

printf '\nPlanForge is ready!\nOpen in your browser: http://127.0.0.1:%s\n\n' "${BASH_REMATCH[2]}"
