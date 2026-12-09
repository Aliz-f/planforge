# REST API design

Source-ID: backend-rest
Source-URL: https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design
Reviewed: 2026-12-09

## Resource modeling {#resources}

Model REST endpoints around resources and select HTTP methods that match the intended operation. Stable representations and explicit request and response schemas make client integration easier.

## Responses and errors {#errors}

Use HTTP status codes to distinguish success, invalid input, missing resources and conflicts. Keep error formats consistent and avoid exposing internal implementation details.

## API evolution {#contracts}

Document endpoint behavior and consider backward compatibility when changing public contracts. Test clients against actual API behavior rather than only testing internal service functions.
