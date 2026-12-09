# Cache-aside and cache consistency

Source-ID: reliability-cache
Source-URL: https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside
Reviewed: 2026-12-09

## Cache-aside {#pattern}

A cache-aside application checks a cache for requested data, loads from durable storage on a miss and populates the cache for subsequent reads. This can reduce repeated expensive reads.

## Invalidation and expiration {#consistency}

Cached data can become stale. Choose expiration and invalidation according to tolerated staleness and write behavior; consider misses and unavailable cache dependencies.

## When caching is worthwhile {#decision}

Caching introduces state and operational complexity. Measure a real bottleneck and decide whether the expected benefit outweighs invalidation and maintenance work.
