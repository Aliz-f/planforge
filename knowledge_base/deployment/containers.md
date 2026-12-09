# Docker volumes and persistent storage

Source-ID: deployment-containers
Source-URL: https://docs.docker.com/engine/storage/volumes/
Reviewed: 2026-12-09

## Persistent container data {#volumes}

Docker volumes are managed storage that can outlive an individual container. Mount a volume at the path where application or database data must persist across container replacement.

## Container replacement and backup {#lifecycle}

Keep durable state separate from disposable container layers. Verify that data remains available after recreation and plan backup and restore; a volume alone is not a backup.

## Deployment scope {#tradeoffs}

Container packaging can simplify reproducible local deployment. Select only the services required by the architecture and document runtime configuration, ports and storage rather than adding orchestration without need.
