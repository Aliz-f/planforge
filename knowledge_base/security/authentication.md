# Authentication and session safety

Source-ID: security-authentication
Source-URL: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
Reviewed: 2026-12-09

## Identity verification {#identity}

Authentication establishes user identity; it is separate from permission checks on individual resources. Use framework-supported authentication facilities and secure transport rather than inventing a new login protocol.

## Login and recovery {#login}

Use generic login and recovery error responses where account enumeration is a risk. Consider throttling and stronger authentication according to the threat model.

## Session lifecycle {#lifecycle}

Plan login, logout, expiration and reauthentication for sensitive actions. Test failure and recovery paths in addition to the successful login flow.
