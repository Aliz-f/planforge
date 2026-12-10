"""Trusted create/save, restart continuation and ambiguous-write reconciliation."""
import asyncio
from contextlib import asynccontextmanager, redirect_stdout, redirect_stderr
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from planforge.cli import main
from planforge.config import ROOT, Settings
from planforge.rag import KnowledgeRetriever
from planforge.journal import new_id
from planforge.journal_store import JournalStore
from planforge.mcp_client import open_project_client
from planforge.mcp_contract import failure
from planforge.memory import ProjectRepository
from planforge.orchestration import _result
from planforge.run_manager import ManagerError, RunManager, RunOptions
from test_orchestration import local_gateway
from test_schemas import sample


class ProjectSaveTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
            db_path=root/"project.db",journal_db_path=root/"execution.db")
        self.repo = ProjectRepository.from_settings(self.settings)
        self.repo.create("other","Private other project")

    async def plan(self, manager, *, changed=None, project="p1"):
        with local_gateway("fixed_selection") as (gateway,client):
            gateway.memory_calls = [("get_project",{})]
            if changed is not None:
                changed(gateway.candidate)
            with patch("planforge.agents.create_client",return_value=client):
                rid = manager.start("Continue the project",RunOptions(10,project_id=project),new_id())
                observed = await manager.wait(rid)
            self.assertIsNone(gateway.failure)
            self.assertEqual(observed.result["status"],"complete",observed.result)
        return observed

    @staticmethod
    def add_requirement(candidate):
        candidate["requirements"].append({"id":"R3","description":"Search tasks","priority":"must"})
        candidate["architecture"]["components"][0]["requirement_ids"].append("R3")
        candidate["tasks"].append({"id":"T2","title":"Add search","estimated_hours":1,
            "priority":"must","depends_on":["T1"],"requirement_ids":["R3"],
            "acceptance_criteria":["Find a task"]})

    async def test_native_save_and_restart_continuation(self):
        async with RunManager(self.settings) as manager:
            created = await manager.create_project("p1","Task manager")
            self.assertEqual(created["status"],"committed",created)
            self.assertEqual(self.repo.get("p1")["revision"],0)
            first = await self.plan(manager)
            self.assertEqual(first.result["base_revision"],0)
            with self.assertRaises(ManagerError):
                manager.maintain_journal("delete", confirmed=True, run_id=first.run["run_id"])
            self.assertTrue(manager.save_available(first.run["run_id"]))
            saved = await manager.save_project_plan(first.run["run_id"],approved=True)
            self.assertEqual(saved["status"],"committed",saved)
            self.assertEqual(saved["revision"],1)
            first_record = self.repo.get("p1")
            self.assertEqual(first_record["run_id"],first.run["run_id"])
            journal = manager.store.export_run(saved["journal_run_id"])
            self.assertEqual(journal["run"]["parent_run_id"],first.run["run_id"])
            self.assertTrue(any(e["kind"]=="tool_end" and e["status"]=="ok"
                and e["payload"].get("tool_name")=="save_project_plan" for e in journal["events"]))
        async with RunManager(self.settings) as manager:
            second = await self.plan(manager,changed=self.add_requirement)
            self.assertEqual(second.result["base_revision"],1)
            saved = await manager.save_project_plan(second.run["run_id"],approved=True)
            self.assertEqual(saved["status"],"committed",saved)
            self.assertEqual(saved["revision"],2)
        reopened = ProjectRepository.from_settings(self.settings)
        self.assertEqual(reopened.get_revision("p1",1),first_record)
        self.assertEqual(reopened.get("p1")["requirements"][:2],first_record["requirements"])
        self.assertEqual(reopened.get("p1")["requirements"][2]["id"],"R3")
        self.assertEqual(reopened.get("other")["revision"],0)

    async def test_critic_and_current_cited_rows_saved_under_metadata_policy(self):
        self.repo.create("p1","Selected")
        settings = replace(self.settings,journal_mode="metadata")
        index = KnowledgeRetriever.from_directory(ROOT/"knowledge_base",include_imported=False)
        async with RunManager(settings) as manager:
            with local_gateway("critic_fixed") as (gateway,client):
                gateway.memory_calls = [("get_project",{})]
                gateway.rag_queries = [{"query":"SQLite concurrent writes","top_k":2}]
                gateway.rag_cite = True
                with patch("planforge.agents.create_client",return_value=client), \
                     patch("planforge.rag.KnowledgeRetriever.from_settings",return_value=index):
                    rid = manager.start("Private synthetic request",RunOptions(10,critic_enabled=True,project_id="p1"),new_id())
                    observed = await manager.wait(rid)
                self.assertIsNone(gateway.failure)
                self.assertEqual(observed.result["status"],"complete",observed.result)
                self.assertEqual(observed.result["critic_review"]["verdict"],"approve")
                self.assertTrue(observed.result["knowledge_sources"])
            saved = await manager.save_project_plan(rid,approved=True)
            self.assertEqual(saved["status"],"committed",saved)
            record = self.repo.get("p1")
            self.assertEqual(record["knowledge_sources"],observed.result["knowledge_sources"])
            self.assertEqual(record["architecture"]["source_ids"],[x["id"] for x in record["knowledge_sources"]])
            journal = manager.store.export_run(saved["journal_run_id"])
            self.assertEqual(journal["run"]["journal_status"],"metadata")
            self.assertNotIn(record["knowledge_sources"][0]["text"],json.dumps(journal))
            self.assertNotIn("Private synthetic request",json.dumps(journal))
        async with RunManager(settings) as manager:
            with self.assertRaises(ManagerError):
                await manager.save_project_plan(rid,approved=True)
        self.assertEqual(self.repo.get("p1")["revision"],1)

    async def test_declined_consent_never_dispatches_write(self):
        self.repo.create("p1","Selected")
        async with RunManager(self.settings) as manager:
            observed = await self.plan(manager)
            with patch("planforge.project_actions.open_project_client") as open_client:
                declined = await manager.save_project_plan(observed.run["run_id"],approved=False)
            open_client.assert_not_called()
            self.assertEqual(declined["status"],"not_authorized")
            journal = manager.store.export_run(declined["journal_run_id"])
            self.assertFalse(any(e["kind"]=="tool_start" for e in journal["events"]))
            self.assertTrue(any(e["kind"]=="feedback" and e["payload"].get("stage")=="project_consent"
                and e["payload"].get("approved") is False for e in journal["events"]))
        self.assertEqual(self.repo.get("p1")["revision"],0)

    async def test_mutated_result_cannot_authorize_save(self):
        self.repo.create("p1","Selected")
        async with RunManager(self.settings) as manager:
            observed = await self.plan(manager)
            observed.result["tasks"][0]["estimated_hours"] = 1
            with patch("planforge.project_actions.open_project_client") as open_client:
                with self.assertRaises(ManagerError):
                    await manager.save_project_plan(observed.run["run_id"],approved=True)
            open_client.assert_not_called()
        self.assertEqual(self.repo.get("p1")["revision"],0)

    async def test_conflict_and_no_replay(self):
        self.repo.create("p1","Selected")
        async with RunManager(self.settings) as manager:
            observed = await self.plan(manager)
            competing = self.repo.save("p1",0,sample(),capacity_hours=10,run_id="2"*32)
            denied = await manager.save_project_plan(observed.run["run_id"],approved=True)
            self.assertEqual(denied["status"],"rejected",denied)
            self.assertEqual(denied["error_code"],"revision_conflict")
            with self.assertRaises(ManagerError):
                await manager.save_project_plan(observed.run["run_id"],approved=True)
        self.assertEqual(self.repo.get("p1"),competing)

    async def test_lost_reply_and_cancel_after_real_commit_are_reconciled_without_replay(self):
        for cancel in (False,True):
            with self.subTest(cancel=cancel):
                ident = "cancelled" if cancel else "lost"
                self.repo.create(ident,"Selected")
                calls = []
                @asynccontextmanager
                async def interrupted(*args,**kwargs):
                    async with open_project_client(*args,**kwargs) as actual:
                        class Proxy:
                            async def list_tools(self):
                                return await actual.list_tools()
                            async def call(self,name,arguments):
                                result = await actual.call(name,arguments)
                                calls.append(name)
                                if name=="save_project_plan":
                                    if not result["ok"]:
                                        raise AssertionError("fixture failed to save")
                                    if cancel:
                                        raise asyncio.CancelledError
                                    return failure("protocol_error")
                                return result
                        yield Proxy()
                async with RunManager(self.settings) as manager:
                    observed = await self.plan(manager,project=ident)
                    with patch("planforge.project_actions.open_project_client",side_effect=interrupted):
                        saved = await manager.save_project_plan(observed.run["run_id"],approved=True)
                    self.assertEqual(saved["status"],"committed",saved)
                    self.assertTrue(saved["reconciled"])
                    self.assertEqual(calls,["save_project_plan"])
                    self.assertEqual(self.repo.get(ident)["run_id"],observed.run["run_id"])

    async def test_forged_complete_result_has_no_native_acceptance(self):
        self.repo.create("p1","Selected")
        fake = _result("complete",10,"Fake","Review",candidate=sample(),
            validation={"valid":True,"total_hours":8,"capacity_hours":10,"errors":[]})
        fake.update(project_id="p1",base_revision=0)
        async with RunManager(self.settings,runner=AsyncMock(return_value=fake)) as manager:
            rid = manager.start("Continue",RunOptions(10,project_id="p1"),new_id())
            observed = await manager.wait(rid)
            self.assertNotEqual(observed.result["status"],"complete")
            with self.assertRaises(ManagerError):
                await manager.save_project_plan(rid,approved=True)
        self.assertEqual(self.repo.get("p1")["revision"],0)


class ProjectCliTests(unittest.TestCase):
    def test_explicit_create_review_save_and_history_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                db_path=Path(folder)/"project.db",journal_db_path=Path(folder)/"execution.db")
            with patch("planforge.cli.load_settings",return_value=settings):
                out = io.StringIO()
                with redirect_stdout(out),redirect_stderr(io.StringIO()):
                    code = main(["--project-create","p1","--project-name","Task manager"])
                self.assertEqual(code,0)
                self.assertEqual(json.loads(out.getvalue())["status"],"committed")
                out,err = io.StringIO(),io.StringIO()
                with local_gateway("fixed_selection") as (gateway,client):
                    gateway.memory_calls = [("get_project",{})]
                    with patch("planforge.agents.create_client",return_value=client), \
                         patch("sys.stdin",io.StringIO("SAVE\n")), \
                         redirect_stdout(out),redirect_stderr(err):
                        code = main(["--request","Continue","--project","p1",
                            "--capacity-hours","10","--save","--format","json"])
                self.assertEqual(code,0,err.getvalue())
                result = json.loads(out.getvalue())
                self.assertEqual(result["persistence"]["status"],"committed")
                self.assertIn("Development tasks",err.getvalue())
                self.assertIn("Type SAVE",err.getvalue())
                out = io.StringIO()
                with redirect_stdout(out),redirect_stderr(io.StringIO()):
                    code = main(["--project-show","p1","--revision","1"])
                self.assertEqual(code,0)
                self.assertEqual(json.loads(out.getvalue())["revision"],1)
