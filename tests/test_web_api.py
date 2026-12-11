"""HTTP regression tests using real Workspace/RunManager and temporary stores."""
import asyncio
import json
import socket
from threading import Event, Thread
import httpx
import uvicorn
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from planforge.api.app import create_app
from planforge.config import Settings
from planforge.journal import new_id
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from planforge.run_manager import RunManager
from planforge.workspace import Workspace
from test_run_manager import failure
from test_workspace import until
from test_orchestration import local_gateway
from planforge.orchestration import _result


class WebApiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY": "synthetic-web-private"}),
                                journal_db_path=root/"journal.db", db_path=root/"project.db")
        self.calls = []
        self.hold = False
        async def runner(request, *args, **kwargs):
            self.calls.append(request)
            await asyncio.sleep(30 if self.hold else .05)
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
        schema = self.client.get("/api/v1/openapi.json").json()
        self.assertEqual(schema["paths"]["/api/v1/runs"]["post"]["security"], [{"LocalCSRF":[]}])
        raw_headers={**self.headers,"Content-Type":"application/json"}
        for raw in ('{"request":"one","request":"two"}', '{"capacity_hours":NaN}', "{"):
            self.assertEqual(self.client.post("/api/v1/runs",content=raw,headers=raw_headers).status_code,422)
        self.assertEqual(self.client.post("/api/v1/runs",content=b"x"*131073,headers=raw_headers).status_code,413)
        self.assertEqual(self.client.post("/api/v1/runs",content="x",headers=self.headers).status_code,415)

    def test_bridge_headers_do_not_grant_local_authority(self):
        port = self.settings.ui_port
        # Simulated bridge Host and untrusted forwarding headers. The actual
        # Uvicorn launcher disables proxy-header processing independently.
        for host in (f"172.18.0.2:{port}", f"planforge:{port}", "127.0.0.1",
                     f"127.0.0.1:{port + 1}"):
            response = self.client.get("/health", headers={
                "Host": host, "X-Forwarded-Host": f"127.0.0.1:{port}",
                "X-Forwarded-For": "127.0.0.1", "X-Forwarded-Proto": "http"})
            self.assertEqual(response.status_code, 403, host)
        self.assertEqual(self.client.get("/health", headers={
            "Host": f"localhost:{port}", "Origin": f"http://localhost:{port}"}).status_code, 200)
        self.assertEqual(self.client.get("/health", headers={
            "Host": f"localhost:{port}", "Origin": self.origin}).status_code, 403)
        self.assertEqual(self.client.get("/health", headers={
            "Sec-Fetch-Site": "cross-site"}).status_code, 403)
        self.assertEqual(self.post("/runs", {}, headers={
            "Origin": self.origin, "X-Forwarded-For": "127.0.0.1"}).status_code, 403)
        self.assertEqual(self.calls, [])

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
        frames = [frame for frame in stream.text.split("\n\n") if "event: page" in frame]
        self.assertTrue(frames)
        records = [json.loads(next(line[6:] for line in frame.splitlines() if line.startswith("data: ")))
                   for frame in frames]
        self.assertEqual([e["seq"] for record in records for e in record["events"]],
                         [e["seq"] for e in events["events"]])
        reconnect = self.client.get(path+"/stream",headers={"Last-Event-ID":str(events["cursor"])})
        self.assertEqual(reconnect.status_code,200)
        page = json.loads(next(line[6:] for line in reconnect.text.splitlines() if line.startswith("data: ")))
        self.assertEqual(page["events"],[])
        self.assertEqual(page["cursor"],events["cursor"])
        exported = self.client.get(path+"/export")
        self.assertEqual(exported.status_code, 200)
        self.assertEqual(exported.json()["run"]["run_id"], rid)
        self.assertNotIn(self.settings.api_key, exported.text)
        self.assertEqual(self.client.get("/api/v1/runs/missing").status_code, 404)
        self.assertEqual(self.post("/runs/"+rid+"/save", {"approved":False}).status_code, 422)

    def test_invalid_unicode_and_core_clarification_limits(self):
        raw_headers = {**self.headers, "Content-Type":"application/json"}
        raw = '{"request":"\\ud800","capacity_hours":10,"submission_id":"'+new_id()+'"}'
        for body in (raw.encode(), b'{"capacity_hours":1e999}',
                     '{"request":"Plan"}'.encode("utf-16")):
            response = self.client.post("/api/v1/runs", content=body, headers=raw_headers)
            self.assertEqual(response.status_code, 422, response.text)
        for answers in (["x"]*4, ["x"*1001], ["  "], ["bad"+chr(10)+"line"]):
            result = self.post("/runs/missing/answer", {"answers":answers, "submission_id":new_id()})
            self.assertEqual(result.status_code, 422, result.text)
        result = self.post("/projects", {"project_id":"p1","name":" "})
        self.assertEqual(result.status_code, 422, result.text)
        limits = self.client.get("/api/v1/workspace").json()["limits"]
        self.assertEqual(limits["max_clarification_questions"], 3)
        self.assertEqual(limits["max_clarification_answer_chars"], 1000)
        self.assertEqual(self.calls, [])

    def test_cursor_ahead_and_keyset_lists(self):
        store = JournalStore.from_settings(self.settings)
        ids = []
        for project in ("p1","p2","p1"):
            rid = store.create_run(project_id=project)["run_id"]
            store.finalize(rid, state="completed", outcome="complete", elapsed_ms=123)
            ids.append(rid)
        first = self.client.get("/api/v1/runs", params={"limit":1}).json()
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["outcome"], "complete")
        self.assertEqual(first[0]["elapsed_ms"], 123)
        second = self.client.get("/api/v1/runs", params={"before_id":first[0]["run_id"]}).json()
        self.assertEqual(set(x["run_id"] for x in first+second), set(ids))
        self.assertEqual(len(second), 2)
        filtered = self.client.get("/api/v1/runs", params={"project_id":"p1"}).json()
        self.assertEqual(len(filtered), 2)
        self.assertEqual(self.client.get("/api/v1/runs",params={"before_id":"missing"}).status_code,422)
        self.assertEqual(self.client.get("/api/v1/runs",params={"limit":101}).status_code,422)
        path = "/api/v1/runs/" + ids[0]
        self.assertEqual(self.client.get(path+"/events", params={"after_seq":2000}).status_code,422)
        self.assertEqual(self.client.get(path+"/stream", headers={"Last-Event-ID":"2000"}).status_code,422)
        repo = ProjectRepository.from_settings(self.settings)
        for project in ("a","b","c"):
            repo.create(project, "Synthetic")
        first = self.client.get("/api/v1/projects", params={"limit":2}).json()
        self.assertEqual([x["id"] for x in first], ["a","b"])
        second = self.client.get("/api/v1/projects", params={"after_id":"b"}).json()
        self.assertEqual([x["id"] for x in second], ["c"])

    def test_historical_operation_does_not_wait_for_unrelated_planning(self):
        store = JournalStore.from_settings(self.settings)
        rid = store.create_run(project_id="p1",
            settings_snapshot={"operation":"create_project"})["run_id"]
        store.finalize(rid, state="completed", outcome="complete", elapsed_ms=123)
        self.hold = True
        started = self.post("/runs", {"request":"Plan", "capacity_hours":10,
                                     "submission_id":new_id()})
        self.assertEqual(started.status_code, 202, started.text)
        active = started.json()["run_id"]
        until(lambda: self.calls)
        path = "/api/v1/runs/" + rid
        historical = self.client.get(path).json()
        self.assertFalse(historical["workspace_idle"])
        self.assertFalse(historical["operation_settlement_unknown"])
        self.assertEqual(self.client.get(path+"/export").status_code, 200)
        self.assertEqual(self.client.get(path+"/stream").status_code, 200)
        self.assertEqual(self.post("/runs/"+active+"/cancel", {"approved":True}).status_code, 200)

    def test_retained_recovery_successor_does_not_alias_exact_record(self):
        store = JournalStore.from_settings(self.settings)
        session = new_id()
        parent = store.create_run(session_id=session,
            settings_snapshot={"managed":True})["run_id"]
        store.finalize(parent, state="incomplete", outcome="incomplete")
        child = store.create_run(session_id=session, parent_run_id=parent, attempt=2,
            settings_snapshot={"managed":True,"recovery_from_run_id":parent})["run_id"]
        store.finalize(child, state="failed", outcome="error")
        manual = store.create_run(parent_run_id=parent,
            settings_snapshot={"managed":True})["run_id"]
        store.finalize(manual, state="failed", outcome="error")
        detail = self.client.get("/api/v1/runs/"+parent).json()
        self.assertEqual(detail["run"]["run_id"], parent)
        self.assertEqual(detail["successor_run_id"], child)
        self.assertIsNone(detail["result"])
        self.assertEqual(self.post("/runs/"+parent+"/cancel",{"approved":True}).status_code,409)

    def test_projects_and_confirmation(self):
        self.assertEqual(self.client.get("/api/v1/projects").json(), [])
        ProjectRepository.from_settings(self.settings).create("sample", "Synthetic")
        self.assertEqual(self.client.get("/api/v1/projects/sample").json()["revision"], 0)
        self.assertEqual(self.client.get("/api/v1/projects/sample/revisions/0").json()["id"], "sample")
        self.assertEqual(self.client.get("/api/v1/projects/sample/revisions/1").status_code, 404)
        self.assertEqual(self.post("/journal/purge", {"confirmation":"yes"}).status_code, 422)
        self.assertEqual(self.post("/journal/missing/delete", {"confirmation":"other"}).status_code, 422)


class NativeWebApiTests(unittest.TestCase):
    def test_native_mcp_save_restart_and_immutable_revision(self):
        with tempfile.TemporaryDirectory() as folder, local_gateway("critic_fixed") as (gateway, _):
            gateway.memory_calls = [("get_project", {})]
            root = Path(folder)
            settings = replace(Settings.from_env({"LEHMUS_API_KEY": "synthetic-web-private"}),
                               journal_db_path=root/"journal.db", db_path=root/"project.db",
                               base_url=gateway.base_url)
            origin = f"http://127.0.0.1:{settings.ui_port}"
            body = {"request": "Plan selected project", "capacity_hours": 10,
                    "critic_enabled": True, "project_id": "p1", "submission_id": new_id()}
            def authorize(client):
                return {"Origin": origin, "X-PlanForge-CSRF":
                        client.get("/api/v1/workspace").json()["csrf_token"]}
            with TestClient(create_app(settings), base_url=origin) as client:
                headers = authorize(client)
                created = client.post("/api/v1/projects", json={"project_id":"p1",
                    "name":"Synthetic task manager", "capture_mode":"detailed"}, headers=headers)
                self.assertEqual(created.status_code, 200, created.text)
                self.assertEqual(created.json()["status"], "committed", created.text)
                first = client.post("/api/v1/runs", json=body, headers=headers)
                self.assertEqual(first.status_code, 202, first.text)
                rid = first.json()["run_id"]
                path = "/api/v1/runs/" + rid
                def done():
                    value = client.get(path).json()
                    return value if value["result"] is not None and not value["live_pending"] else None
                state = until(done, timeout=20)
                self.assertIsNone(gateway.failure)
                self.assertEqual(state["result"]["status"], "complete", state)
                self.assertTrue(state["save_available"])
                deletion = client.post("/api/v1/journal/"+rid+"/delete", json={"confirmation":rid}, headers=headers)
                self.assertEqual(deletion.status_code, 409, deletion.text)
                self.assertTrue(client.get(path).json()["save_available"])
                self.assertEqual(state["result"]["critic_review"]["verdict"], "approve")
                self.assertEqual(client.get("/api/v1/projects/p1").json()["revision"], 0)
                self.assertEqual(client.post(path+"/save", json={"approved":1}, headers=headers).status_code,422)
                saved = client.post(path+"/save", json={"approved":True}, headers=headers)
                self.assertEqual(saved.status_code, 200, saved.text)
                self.assertEqual(saved.json()["status"], "committed", saved.text)
                revision = client.get("/api/v1/projects/p1/revisions/1").json()
                self.assertEqual(revision["run_id"], rid)
                self.assertEqual(revision["tasks"], state["result"]["tasks"])
                self.assertEqual(client.post(path+"/save",json={"approved":True},headers=headers).status_code,409)
                recorded = client.get(path+"/recorded-result")
                self.assertEqual(recorded.status_code,200,recorded.text)
                self.assertEqual(recorded.json()["provenance"], "recorded")
            with TestClient(create_app(settings), base_url=origin) as client:
                headers = authorize(client)
                self.assertEqual(client.get("/api/v1/projects/p1/revisions/1").json(),revision)
                self.assertFalse(client.get(path).json()["save_available"])
                self.assertIsNone(client.get(path).json()["result"])
                self.assertEqual(client.post("/api/v1/runs",json=body,headers=headers).status_code,409)
                self.assertEqual(client.post(path+"/save",json={"approved":True},headers=headers).status_code,409)

    def test_clarify_retry_and_cancel_use_real_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-web-private"}),
                journal_db_path=root/"journal.db", db_path=root/"project.db")
            calls = []
            async def runner(request,*args,**kwargs):
                calls.append(request)
                if len(calls)==1:
                    return _result("incomplete",10,"Question","Answer it",
                                   clarification_questions=["Which database?"])
                if len(calls)==2:
                    return failure()
                await asyncio.sleep(30)
            app = create_app(settings,workspace_factory=lambda s:Workspace(s,
                manager_factory=lambda v:RunManager(v,runner=runner)))
            origin = f"http://127.0.0.1:{settings.ui_port}"
            with TestClient(app,base_url=origin) as client:
                headers={"Origin":origin,"X-PlanForge-CSRF":client.get("/api/v1/workspace").json()["csrf_token"]}
                def post(path, body):
                    result=client.post("/api/v1"+path,json=body,headers=headers)
                    self.assertLess(result.status_code,300,result.text)
                    return result.json()
                def read(rid):
                    return client.get("/api/v1/runs/"+rid).json()
                rid=post("/runs",{"request":"Plan","capacity_hours":10,"interactive":True,
                                   "submission_id":new_id()})["run_id"]
                until(lambda:read(rid)["control"]["session_state"]=="waiting_for_input" and not read(rid)["live_pending"])
                child=post("/runs/"+rid+"/answer",{"answers":["SQLite"],"submission_id":new_id()})["run_id"]
                until(lambda:read(child)["run"]["state"]=="incomplete" and not read(child)["live_pending"])
                retry=post("/runs/"+child+"/retry",{"request":"Retry","capacity_hours":10,
                                                   "submission_id":new_id()})["run_id"]
                until(lambda:read(retry)["run"]["state"]=="running")
                post("/runs/"+retry+"/cancel",{"approved":True})
                until(lambda:read(retry)["run"]["state"]=="cancelled" and not read(retry)["live_pending"])
                self.assertEqual(read(child)["run"]["parent_run_id"],rid)
                self.assertEqual(read(retry)["run"]["parent_run_id"],child)


class LoopbackHttpTests(unittest.TestCase):
    def test_real_uvicorn_lost_response_and_same_intent_reconciliation(self):
        with tempfile.TemporaryDirectory() as folder, socket.socket() as listener:
            root = Path(folder)
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-web-private"}),
                journal_db_path=root/"journal.db", db_path=root/"project.db", ui_port=port)
            calls = []
            async def runner(request,*args,**kwargs):
                calls.append(request)
                return failure()

            admitted = Event()

            class SlowAdmission(Workspace):
                async def _dispatch(self, action, args):
                    if action == "start":
                        admitted.set()
                        await asyncio.sleep(.3)
                    return await super()._dispatch(action, args)

            app = create_app(settings, workspace_factory=lambda s: SlowAdmission(s,
                manager_factory=lambda v: RunManager(v, runner=runner)))
            server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port,
                log_level="error", access_log=False, proxy_headers=False))
            thread = Thread(target=server.run, kwargs={"sockets":[listener]}, daemon=True)
            thread.start()
            try:
                until(lambda:server.started, timeout=10)
                origin = f"http://127.0.0.1:{port}"
                with httpx.Client(base_url=origin, trust_env=False, timeout=10) as client:
                    self.assertEqual(client.get("/health").json(),{"ready":True})
                    token = client.get("/api/v1/workspace").json()["csrf_token"]
                    headers = {"Origin":origin,"X-PlanForge-CSRF":token}
                    body = {"request":"Plan","capacity_hours":10,"submission_id":new_id()}
                    # Request reaches the owner before the client read timeout;
                    # the same explicit intent must reconcile to one run.
                    with self.assertRaises(httpx.ReadTimeout):
                        client.post("/api/v1/runs",json=body,headers=headers,timeout=.1)
                    self.assertTrue(admitted.wait(3))
                    result = client.post("/api/v1/runs",json=body,headers=headers)
                    self.assertEqual(result.status_code,202,result.text)
                    rid = result.json()["run_id"]
                    until(lambda:not client.get("/api/v1/runs/"+rid).json()["live_pending"])
                    self.assertEqual(calls,["Plan"])
                    self.assertEqual(len(client.get("/api/v1/runs").json()),1)
            finally:
                server.should_exit = True
                thread.join(15)
                self.assertFalse(thread.is_alive())


class RetainedCursorTests(unittest.TestCase):
    def test_metadata_omission_multi_page_stream_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-web-private"}),
                journal_db_path=root/"journal.db", db_path=root/"project.db")
            store = JournalStore.from_settings(settings)
            rid = store.create_run(capture_mode="metadata")["run_id"]
            for n in range(205):
                store.append_event(rid,kind="feedback",payload={"index":n})
            artifact = store.put_artifact(rid,kind="plan_result",validation_status="accepted",
                payload={"status":"complete","markdown":"private content"})
            store.finalize(rid,state="completed",outcome="complete",
                metadata_summary={"status":"complete","result_artifact_id":artifact["artifact_id"]})
            origin = f"http://127.0.0.1:{settings.ui_port}"
            with TestClient(create_app(settings),base_url=origin) as client:
                path = "/api/v1/runs/" + rid
                first = client.get(path+"/events").json()
                self.assertTrue(first["more"])
                self.assertEqual(len(first["events"]),100)
                response = client.get(path+"/stream")
                self.assertEqual(response.status_code,200)
                pages = [json.loads(line[6:]) for line in response.text.splitlines()
                         if line.startswith("data: ")]
                exported = client.get(path+"/export").json()
                self.assertEqual([e for page in pages for e in page["events"]],exported["events"])
                self.assertEqual([a for page in pages for a in page["artifacts"]],exported["artifacts"])
                self.assertFalse(pages[-1]["more"])
                self.assertEqual(client.get(path+"/recorded-result").status_code,404)
                self.assertNotIn("private content",json.dumps(exported))
                self.assertIsNone(client.get(path).json()["result"])
                self.assertFalse(client.get(path).json()["save_available"])
