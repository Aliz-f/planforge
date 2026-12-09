# Microservices and distributed systems

Source-ID: architecture-microservices
Source-URL: https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/microservices
Reviewed: 2026-12-09

## Independent deployment {#fit}

Microservices divide a system by business capability into autonomous services with explicit interfaces and independent deployment. Consider this approach when teams or workloads genuinely need separate ownership and scaling.

## Distributed complexity {#cost}

Network failures, retries, distributed data consistency, service discovery and observability increase operational work. Independent service releases require compatible API contracts and infrastructure.

## Data autonomy {#data}

Prefer clear service ownership of data and avoid accidental coupling through shared database schemas. Cross-service workflows may need explicit consistency and failure-handling strategies.
