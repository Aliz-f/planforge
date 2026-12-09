# API integration testing with FastAPI

Source-ID: testing-api
Source-URL: https://fastapi.tiangolo.com/tutorial/testing/
Reviewed: 2026-12-09

## Request-level integration tests {#client}

FastAPI supports a TestClient that exercises application endpoints without starting an external HTTP server. This can cover request parsing, response status and payload behavior.

## Functional test cases {#cases}

Test the main create, read, update and delete operations along with invalid input and access-control cases. Isolate test data and verify the resulting database state when persistence matters.

## Testing layers {#scope}

Use pure unit tests for deterministic logic and integration tests for interactions between routing, services and persistence. A passing request-level test does not by itself establish deployment readiness.
