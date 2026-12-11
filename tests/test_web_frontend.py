"""Compiled UI routing, containment and HTTP policy regressions."""
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from planforge.api.app import create_app
from planforge.api.frontend import FrontendBuild, FrontendBuildError
from planforge.api.security import API_CSP, UI_CSP
from planforge.config import Settings

ENTRY = b'<html><head><link rel="icon" href="/favicon.png"><link rel="stylesheet" href="/assets/index-12345678.css"></head><body><script type="module" src="/assets/index-12345678.js"></script></body></html>'


class WebFrontendTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.dist = self.root / "dist"
        self.dist.mkdir()
        (self.dist / "assets").mkdir()
        (self.dist / "index.html").write_bytes(ENTRY)
        (self.dist / "favicon.png").write_bytes(b"fixture-icon")
        (self.dist / "assets/index-12345678.js").write_bytes(b"export {};")
        (self.dist / "assets/index-12345678.css").write_bytes(b"body{}")
        (self.dist / "assets/index-12345678.js.map").write_text("private-map")
        (self.dist / "preview.html").write_text("private-preview")
        (self.root / ".env").write_text("private-test-value")
        self.settings = replace(Settings.from_env({}),
                                db_path=self.root / "project.db",
                                journal_db_path=self.root / "journal.db")
        self.origin = f"http://127.0.0.1:{self.settings.ui_port}"

    def client(self, enabled=True):
        return TestClient(create_app(self.settings, frontend_root=self.dist if enabled else None),
                          base_url=self.origin)

    def test_compiled_ui_announces_configured_loopback_url(self):
        for port in (8501, 18501):
            with self.subTest(port=port):
                settings = replace(self.settings, ui_port=port)
                output = StringIO()
                with redirect_stdout(output):
                    with TestClient(create_app(settings, frontend_root=self.dist),
                                    base_url=f"http://127.0.0.1:{port}") as client:
                        self.assertEqual(client.get("/health").json(), {"ready": True})
                self.assertIn(f"PlanForge UI: Open http://127.0.0.1:{port} in your browser.",
                              output.getvalue())
                self.assertNotIn("0.0.0.0", output.getvalue())

    def test_api_only_does_not_announce_ui(self):
        output = StringIO()
        with redirect_stdout(output):
            with self.client(enabled=False):
                pass
        self.assertNotIn("PlanForge UI:", output.getvalue())

    def test_failed_workspace_does_not_announce_ui(self):
        def fail(_settings):
            raise RuntimeError("Test-only workspace startup failure")
        output = StringIO()
        with redirect_stdout(output), self.assertRaises(RuntimeError):
            with TestClient(create_app(self.settings, workspace_factory=fail, frontend_root=self.dist),
                            base_url=self.origin):
                pass
        self.assertNotIn("PlanForge UI:", output.getvalue())

    def test_exact_document_routes_and_head(self):
        with self.client() as client:
            for path in ("/", "/planning/new?context=standalone", "/settings/", "/history",
                         "/execution", "/roadmap", "/runs/r/execution/live",
                         "/runs/r/roadmap", "/projects/p/runs/r/execution/events",
                         "/projects/p/runs/r/roadmap/save", "/projects/p/revisions/0/roadmap",
                         "/projects/p/revisions/1/roadmap/tasks", "/projects/p/revisions/compare",
                         "/projects/p/revisions/9007199254740991/roadmap"):
                with self.subTest(path=path):
                    response = client.get(path, follow_redirects=False)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.content, ENTRY)
                    self.assertEqual(response.headers["content-security-policy"], UI_CSP.decode())
                    self.assertEqual(response.headers["cache-control"], "no-store")
                    head = client.head(path, follow_redirects=False)
                    self.assertEqual(head.status_code, 200)
                    self.assertEqual(head.content, b"")
                    self.assertEqual(int(head.headers["content-length"]), len(ENTRY))

    def test_assets_and_unknown_routes_never_fallback(self):
        with self.client() as client:
            for path, data, mime in (("/favicon.png", b"fixture-icon", "image/png"),
                                     ("/assets/index-12345678.js", b"export {};", "text/javascript"),
                                     ("/assets/index-12345678.css", b"body{}", "text/css")):
                response = client.get(path)
                self.assertEqual(response.content, data)
                self.assertTrue(response.headers["content-type"].startswith(mime))
                self.assertEqual(response.headers["content-security-policy"], API_CSP.decode())
                head = client.head(path)
                self.assertEqual(head.content, b"")
                self.assertEqual(int(head.headers["content-length"]), len(data))
            for path in ("/index.html", "/preview.html", "/src/main.tsx", "/.env",
                         "/assets/index-12345678.js.map", "/assets/absent-12345678.js",
                         "/assets/%2e%2e%2findex.html", "/assets/%69ndex-12345678.js",
                         "/runs/bad.id/execution", "/runs/r/execution/unknown",
                         "/projects/p/revisions/01/roadmap", "/projects/p/revisions/9007199254740992/roadmap",
                         "/missing", "/api/v1/missing", "/health/missing"):
                with self.subTest(path=path):
                    response = client.get(path, follow_redirects=False)
                    self.assertEqual(response.status_code, 404)
                    self.assertIn("application/json", response.headers["content-type"])
                    self.assertEqual(response.headers["content-security-policy"], API_CSP.decode())
                    self.assertNotIn("private-", response.text)

    def test_existing_http_security_and_schema(self):
        with self.client() as client:
            for headers in ({"Host": "evil.invalid"}, {"Origin": "https://evil.invalid"},
                            {"Sec-Fetch-Site": "cross-site"}):
                result = client.get("/", headers=headers)
                self.assertEqual(result.status_code, 403)
                self.assertEqual(result.headers["content-security-policy"], API_CSP.decode())
            self.assertEqual(client.post("/", json={}).status_code, 403)
            status = client.get("/api/v1/workspace")
            self.assertEqual(status.status_code, 200)
            self.assertEqual(status.headers["content-security-policy"], API_CSP.decode())
            headers = {"Origin": self.origin, "X-PlanForge-CSRF": status.json()["csrf_token"]}
            self.assertEqual(client.post("/", json={}, headers=headers).status_code, 405)
            self.assertEqual(client.post("/api/v1/runs", json={}, headers={}).status_code, 403)
            self.assertEqual(client.get("/health").json(), {"ready": True})
            schema = client.get("/api/v1/openapi.json").json()
            self.assertEqual(schema, create_app(self.settings).openapi())
            self.assertNotIn("/", schema["paths"])

    def test_missing_invalid_or_symlink_build_rejected_before_owner(self):
        for root in (self.root / "missing", self.dist):
            if root == self.dist:
                (root / "assets/index-12345678.js").unlink()
            with self.assertRaises(FrontendBuildError):
                create_app(self.settings, frontend_root=root,
                           workspace_factory=lambda _: self.fail("owner constructed"))
        (self.dist / "assets/index-12345678.js").symlink_to(self.root / ".env")
        with self.assertRaises(FrontendBuildError):
            FrontendBuild.load(self.dist)

    def test_snapshot_and_api_only_mode(self):
        with self.client() as client:
            (self.dist / "assets/index-12345678.js").write_bytes(b"changed")
            self.assertEqual(client.get("/assets/index-12345678.js").content, b"export {};")
        with self.client(False) as client:
            self.assertEqual(client.get("/").status_code, 404)
            self.assertEqual(client.get("/health").status_code, 200)

    def test_defense_in_depth_headers_and_ambiguous_browser_metadata(self):
        with self.client() as client:
            for path in ("/", "/health", "/api/v1/workspace", "/missing"):
                result = client.get(path)
                self.assertEqual(result.headers["x-frame-options"], "DENY")
                self.assertEqual(result.headers["cross-origin-resource-policy"], "same-origin")
                self.assertEqual(result.headers["x-content-type-options"], "nosniff")
                self.assertEqual(result.headers["referrer-policy"], "no-referrer")
                self.assertNotIn("access-control-allow-origin", result.headers)
                if path == "/":
                    for directive in ("script-src-attr 'none'", "worker-src 'none'", "frame-src 'none'"):
                        self.assertIn(directive, result.headers["content-security-policy"])
            for headers in ([("Sec-Fetch-Site", "same-origin"), ("Sec-Fetch-Site", "same-origin")],
                            [("Origin", self.origin), ("Origin", self.origin)],
                            [("Host", "evil.invalid")]):
                denied = client.get("/", headers=headers)
                self.assertEqual(denied.status_code, 403)
                self.assertEqual(denied.headers["content-security-policy"], API_CSP.decode())
            self.assertEqual(client.options("/api/v1/workspace").status_code, 405)
