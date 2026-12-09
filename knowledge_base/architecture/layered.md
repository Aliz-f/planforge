# Layered and N-tier architecture

Source-ID: architecture-layered
Source-URL: https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/n-tier
Reviewed: 2026-12-09

## Logical layers {#layers}

Separate presentation, application logic and data access by responsibility. Logical layers need not be physically separate deployments. Keep business decisions out of transport and persistence adapters.

## Physical deployment tradeoffs {#tiers}

Physical tiers may provide isolation and scaling boundaries, but remote calls, deployment and coordination add complexity. A layered monolith can preserve separation of concerns with simpler operations.

## Requirement mapping {#mapping}

Map components to concrete requirements such as request validation, business rules and storage. Avoid generic layers that have no responsibility in the selected system.
