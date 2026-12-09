# Asynchronous background work

Source-ID: backend-async
Source-URL: https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply
Reviewed: 2026-12-09

## Asynchronous request reply {#fit}

When processing exceeds a reasonable interactive request duration, accept the request, provide a status location and perform work independently. A queue can separate the HTTP-facing component from workers.

## Job status and failures {#state}

Persist meaningful job state, including failure information, and define how clients check progress. Avoid silently reporting success before the job actually finishes.

## Complexity and retry {#tradeoffs}

Background jobs add lifecycle, retry and monitoring concerns. Use them for a genuine long-running workload rather than requiring a queue for every simple CRUD operation.
