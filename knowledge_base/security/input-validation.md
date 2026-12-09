# Input validation and safe boundaries

Source-ID: security-validation
Source-URL: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
Reviewed: 2026-12-09

## Syntactic and semantic validation {#syntax}

Validate incoming values against expected type, length, format and business constraints. Validate at the trusted server boundary even when the client performs its own checks.

## Allowlist and bounds {#allowlist}

Prefer explicit allowed formats and ranges to attempting to enumerate every dangerous input. Keep parsing and validation bounded, and reject malformed values before downstream processing.

## Other security controls {#limits}

Input validation complements output encoding, parameterized database access and authorization; it is not a replacement for them. Test both valid and invalid inputs at application boundaries.
