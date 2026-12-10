"""HTTP regression tests using real Workspace/RunManager and temporary stores."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from planforge.api.app import create_app
from planforge.config import Settings
from planforge.journal import new_id
from planforge.memory import ProjectRepository
from planforge.run_manager import RunManager
from planforge.workspace import Workspace
from test_run_manager import failure
from test_ui_workspace import until


class WebApiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY": "synthetic-web-private"}),
                                journal_db_path=root/"journal.db", db_path=root/"project.db")
        self.calls = []
        async def runner(request, *args, **kwargs):
            self.calls.append(request)
            await asyncio.sleep(.05)
            return failure()
        self.app = create_app(self.settings, workspace_factory=lambda settings: Workspace(
            settings, manager_factory=lambda s: RunManager(s, runner=runner)))
        self.origin = f"http://127.0.0.1:{self.settings.ui_port}"
        self.client = TestClient(self.app, base_url=self.origin)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        response = self.client.get("/api/v1/workspace")
        self.assertEqual(response.status_code, 200, response.text)
        self.headers = {"Origin": self.origin, "X-PlanForge-CSRF": response.json()["csrf_token"]}

    def post(self, path, body, **kwargs):
        return self.client.post("/api/v1" + path, json=body, headers=kwargs.pop("headers", self.headers), **kwargs)

    def test_security_and_safe_validation(self):
        self.assertEqual(self.client.get("/health").json(), {"ready": True})
        self.assertEqual(self.client.get("/health", headers={"Host": "evil.invalid"}).status_code, 403)
        self.assertEqual(self.client.get("/health", headers={"Origin": "https://evil.invalid"}).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/workspace").headers["cache-control"], "no-store")
        self.assertEqual(self.post("/runs", {}, headers={}).status_code, 403)
        self.assertEqual(self.post("/runs", {}, headers={**self.headers, "Origin":"https://evil.invalid"}).status_code, 403)
        base = {"request": "plan", "capacity_hours": 10, "submission_id": new_id()}
        for invalid in ({"capacity_hours": True}, {"critic_enabled": "true"}, {"extra": "value"},
                        {"request": self.settings.api_key}, {"capacity_hours": "10"}):
            result = self.post("/runs", {**base, **invalid})
            self.assertEqual(result.status_code, 422, result.text)
            self.assertNotIn(self.settings.api_key, result.text)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.client.get("/api/v1/openapi.json").status_code, 200)

    def test_submission_idempotency_exact_history_stream_and_export(self):
        body = {"request": "plan", "capacity_hours": 10, "submission_id": new_id()}
        first = self.post("/runs", body)
        self.assertEqual(first.status_code, 202, first.text)
        rid = first.json()["run_id"]
        self.assertEqual(self.post("/runs", body).json()["run_id"], rid)
        self.assertEqual(self.post("/runs", {**body,"request":"different"}).status_code, 409)
        def done():
            value = self.client.get("/api/v1/runs/" + rid).json()
            return value if value["run"]["state"] == "incomplete" and not value["live_pending"] else None
        state = until(done)
        self.assertEqual(state["run"]["run_id"], rid)
        self.assertEqual(self.calls, ["plan"])
        path = "/api/v1/runs/" + rid
        events = self.client.get(path+"/events").json()
        self.assertGreater(events["cursor"], 0)
        self.assertEqual(self.client.get(path+"/events", params={"after_seq":events["cursor"]}).json()["events"], [])
        stream = self.client.get(path+"/stream")
        self.assertEqual(stream.status_code, 200)
        self.assertIn("event: page", stream.text)
        exported = self.client.get(path+"/export")
        self.assertEqual(exported.status_code, 200)
        self.assertEqual(exported.json()["run"]["run_id"], rid)
        self.assertNotIn(self.settings.api_key, exported.text)
        self.assertEqual(self.client.get("/api/v1/runs/missing").status_code, 404)
        self.assertEqual(self.post("/runs/"+rid+"/save", {"approved":False}).status_code, 422)

    def test_projects_and_confirmation(self):
        self.assertEqual(self.client.get("/api/v1/projects").json(), [])
        ProjectRepository.from_settings(self.settings).create("sample", "Synthetic")
        self.assertEqual(self.client.get("/api/v1/projects/sample").json()["revision"], 0)
        self.assertEqual(self.client.get("/api/v1/projects/sample/revisions/0").json()["id"], "sample")
        self.assertEqual(self.client.get("/api/v1/projects/sample/revisions/1").status_code, 404)
        self.assertEqual(self.post("/journal/purge", {"confirmation":"yes"}).status_code, 422)
        self.assertEqual(self.post("/journal/missing/delete", {"confirmation":"other"}).status_code, 422)
