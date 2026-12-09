# Modular monolith and layered application

Source-ID: architecture-monolith
Source-URL: https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/cloud-native/plan-cloud-native-solutions
Reviewed: 2026-12-09

## Fit for small teams {#fit}

A single deployable application with internal modules can suit a small CRUD product and a limited development budget. Separate web handlers, domain or service logic, and persistence behind interfaces without requiring a network boundary for every component.

## Tradeoffs and growth {#tradeoffs}

A monolith has a shared release and scaling boundary. Maintain module boundaries and avoid uncontrolled dependencies. Reconsider service extraction when measured scaling, isolation or independent release needs justify additional operational complexity.

## Planning implications {#planning}

A small team can first deliver the core user workflow with a database, authentication and automated tests. Treat separate services as a design option rather than an automatic requirement.
