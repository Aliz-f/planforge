"""Local-only HTTP boundary. Not production authentication."""
import hmac
import json
import math
from starlette.responses import JSONResponse

MAX_BODY = 128 * 1024
API_CSP = b"default-src 'none'; frame-ancestors 'none'"
UI_DOCUMENT_SCOPE = "planforge.compiled_ui_document"
# React schedule geometry and chart libraries require inline styles, not scripts.
UI_CSP = (b"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
          b"connect-src 'self'; img-src 'self' data:; font-src 'self'; "
          b"script-src-attr 'none'; worker-src 'none'; frame-src 'none'; "
          b"object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def error(status, code, message):
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


class LocalSecurity:
    def __init__(self, app, *, port, token):
        self.app = app
        self.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.token = token

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        def values(name):
            # ASGI recommends lowercase field names but does not require them.
            # HTTP field names are case-insensitive, including duplicate checks.
            return [value.decode("latin1") for key, value in scope["headers"] if key.lower() == name]

        started = False
        finished = False

        async def secured_send(message):
            nonlocal started, finished
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                finished = True
            if message["type"] == "http.response.start":
                started = True
                headers = [(key, value) for key, value in message.get("headers", [])
                           if key.lower() not in (b"cache-control", b"x-content-type-options",
                                                  b"referrer-policy", b"content-security-policy",
                                                  b"x-frame-options", b"cross-origin-resource-policy")]
                headers.extend([
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"x-frame-options", b"DENY"),
                    (b"cross-origin-resource-policy", b"same-origin"),
                    (b"content-security-policy", UI_CSP if (
                        scope.get(UI_DOCUMENT_SCOPE) is True and message["status"] == 200
                        and scope["method"] in ("GET", "HEAD")) else API_CSP),
                ])
                message = {**message, "headers": headers}
            await send(message)

        async def deny(status, code, message):
            await error(status, code, message)(scope, receive, secured_send)

        host = values(b"host")
        origin = values(b"origin")
        site = values(b"sec-fetch-site")
        if len(host) != 1 or host[0] not in self.hosts:
            return await deny(403, "host_denied", "Untrusted local host.")
        if (len(origin) > 1 or (origin and origin[0] != "http://" + host[0])
                or len(site) > 1 or any(item not in ("same-origin", "none") for item in site)):
            return await deny(403, "origin_denied", "Untrusted origin.")
        method = scope["method"]
        if method not in ("GET", "HEAD", "POST"):
            return await deny(405, "method_denied", "Method not supported.")
        if method == "POST":
            tokens = values(b"x-planforge-csrf")
            types = values(b"content-type")
            if (not origin or len(tokens) != 1
                    or not hmac.compare_digest(tokens[0].encode("latin1"), self.token.encode("ascii"))):
                return await deny(403, "csrf_denied", "Local write authorization required.")
            if len(types) != 1 or types[0].split(";", 1)[0].strip().lower() != "application/json":
                return await deny(415, "media_type", "JSON request required.")
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > MAX_BODY:
                    return await deny(413, "body_limit", "Request too large.")
                body.extend(chunk)
                if not message.get("more_body", False):
                    break
            def unique(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("Duplicate field")
                    result[key] = value
                return result

            def invalid_constant(value):
                raise ValueError("Invalid constant")

            def finite_float(value):
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError("Nonfinite number")
                return number

            try:
                # Decode explicitly: RFC JSON over HTTP is UTF-8. Reject
                # escaped lone surrogates before sending data to SQLite/SDK.
                decoded = json.loads(body.decode("utf-8"), object_pairs_hook=unique,
                                     parse_constant=invalid_constant, parse_float=finite_float)
                json.dumps(decoded, ensure_ascii=False, allow_nan=False).encode("utf-8")
            except (ValueError, RecursionError, OverflowError):
                return await deny(422, "invalid_request", "Invalid JSON request.")
            original_receive = receive
            delivered = False

            async def receive():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}
                return await original_receive()
        try:
            return await self.app(scope, receive, secured_send)
        except Exception:
            # Never log raw request validation, provider payload or exception text.
            if not started:
                return await deny(503, "unavailable", "Local service unavailable.")
            if not finished:
                return await secured_send({"type": "http.response.body", "body": b"", "more_body": False})
            return
