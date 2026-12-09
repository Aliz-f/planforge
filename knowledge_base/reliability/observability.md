# Observability with logs metrics and traces

Source-ID: reliability-telemetry
Source-URL: https://opentelemetry.io/docs/concepts/signals/
Reviewed: 2026-12-09

## Observability signals {#signals}

Logs describe events, metrics quantify measurements, and traces represent the path of operations through components. These signals can help diagnose errors and latency.

## Operational instrumentation {#planning}

Choose useful signals for critical user operations and dependencies. For a small system, start with structured errors and meaningful timings before introducing a complex telemetry backend.

## Telemetry boundaries {#tradeoffs}

Avoid logging passwords, tokens or unnecessary personal data. Bound retention and volume. Instrumentation is evidence about observed execution, not a guarantee of application correctness.
