"""Phase 06: direct ASGI admission tests; no provider or persistent state."""
import json
import unittest

from planforge.api.security import LocalSecurity, MAX_BODY


class Phase06HTTPBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, headers, messages):
        dispatched = []
        sent = []
        queue = iter(messages)

        async def receive():
            return next(queue)

        async def send(message):
            sent.append(message)

        async def app(scope, receive, send):
            dispatched.append(await receive())
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        await LocalSecurity(app, port=8501, token="fixture-csrf")(
            {"type": "http", "method": "POST", "headers": headers}, receive, send)
        return dispatched, sent

    def headers(self):
        return [(b"host", b"127.0.0.1:8501"),
                (b"origin", b"http://127.0.0.1:8501"),
                (b"x-planforge-csrf", b"fixture-csrf"),
                (b"content-type", b"application/json")]

    def assert_denied(self, dispatched, sent, status, code):
        self.assertEqual(dispatched, [])
        self.assertEqual(sent[0]["status"], status)
        self.assertEqual(json.loads(sent[1]["body"])["error"]["code"], code)
        self.assertIn((b"cache-control", b"no-store"), sent[0]["headers"])

    async def test_fragmented_body_limit_before_dispatch(self):
        result = await self.exercise(self.headers(), [
            {"type": "http.request", "body": b"x" * MAX_BODY, "more_body": True},
            {"type": "http.request", "body": b"x", "more_body": False},
        ])
        self.assert_denied(*result, 413, "body_limit")

    async def test_fragmented_valid_json_delivered_once(self):
        dispatched, sent = await self.exercise(self.headers(), [
            {"type": "http.request", "body": b'{"a":', "more_body": True},
            {"type": "http.request", "body": b'1}', "more_body": False},
        ])
        self.assertEqual(dispatched, [
            {"type": "http.request", "body": b'{"a":1}', "more_body": False}])
        self.assertEqual(sent[0]["status"], 200)

    async def test_disconnect_before_complete_body_never_dispatches(self):
        dispatched, sent = await self.exercise(self.headers(), [
            {"type": "http.request", "body": b'{', "more_body": True},
            {"type": "http.disconnect"},
        ])
        self.assertEqual(dispatched, [])
        self.assertEqual(sent, [])

    async def test_duplicate_security_headers_fail_before_body_read(self):
        for name, value, status, code in (
            (b"host", b"127.0.0.1:8501", 403, "host_denied"),
            (b"origin", b"http://127.0.0.1:8501", 403, "origin_denied"),
            (b"x-planforge-csrf", b"fixture-csrf", 403, "csrf_denied"),
            (b"content-type", b"application/json", 415, "media_type"),
        ):
            with self.subTest(header=name):
                result = await self.exercise(self.headers() + [(name, value)], [])
                self.assert_denied(*result, status, code)

    async def test_mixed_case_http_field_names_and_duplicates(self):
        headers = [(key.title(), value) for key, value in self.headers()]
        dispatched, sent = await self.exercise(headers, [
            {"type": "http.request", "body": b'{"a":1}', "more_body": False},
        ])
        self.assertEqual(len(dispatched), 1)
        self.assertEqual(sent[0]["status"], 200)
        for name, value, status, code in (
            (b"Host", b"untrusted.example", 403, "host_denied"),
            (b"Origin", b"http://untrusted.example", 403, "origin_denied"),
            (b"X-Planforge-Csrf", b"wrong", 403, "csrf_denied"),
            (b"Content-Type", b"text/plain", 415, "media_type"),
            (b"Sec-Fetch-Site", b"cross-site", 403, "origin_denied"),
        ):
            with self.subTest(header=name):
                base = self.headers() + [(b"sec-fetch-site", b"same-origin")]
                result = await self.exercise(base + [(name, value)], [])
                self.assert_denied(*result, status, code)
