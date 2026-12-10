"""Native/MCP project workspace integration and maintenance tests."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
from threading import Event
import unittest

from planforge.config import Settings
from planforge.journal import new_id
from planforge.memory import ProjectRepository
from planforge.run_manager import RunManager, RunOptions
from planforge.workspace import Workspace, WorkspaceError
from test_orchestration import local_gateway
import test_project_save
from test_schemas import sample
from test_workspace import until
from test_run_manager import success


class ProjectWorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-private-key"}),
            journal_db_path=root/"journal.db",db_path=root/"project.db")

    def worker(self,settings=None,runner=None):
        worker = Workspace(settings or self.settings,manager_factory=lambda s:RunManager(s,runner=runner))
        self.addCleanup(worker.close)
        return worker

    def complete(self,worker):
        rid = worker.submit("start","Plan selected project",RunOptions(10,critic_enabled=True,project_id="p1"),new_id()).result(5)
        def done():
            data = worker.query("snapshot",rid)
            return data if data["result"] is not None and not data["live_pending"] else None
        state = until(done)
        self.assertEqual(state["result"]["status"],"complete",state)
        self.assertTrue(state["save_available"])
        return rid,state

    def test_native_create_save_restart_continuation_compare(self):
        with local_gateway("critic_fixed") as (gateway,_):
            gateway.memory_calls = [("get_project",{})]
            worker = self.worker(replace(self.settings,base_url=gateway.base_url))
            created = worker.submit("create_project","p1","Synthetic task manager","detailed").result(15)
            self.assertEqual(created["status"],"committed",created)
            self.assertEqual(worker.query("project_revision","p1",None)["revision"],0)
            rid,state = self.complete(worker)
            self.assertEqual(worker.query("project_revision","p1",None)["revision"],0)
            denied = worker.submit("save_project",rid,False).result(15)
            self.assertEqual(denied["status"],"not_authorized")
            self.assertTrue(worker.query("snapshot",rid)["save_available"])
            saved = worker.submit("save_project",rid,True).result(15)
            self.assertEqual(saved["status"],"committed",saved)
            self.assertFalse(worker.query("snapshot",rid)["save_available"])
            first = worker.query("project_revision","p1",1)
            self.assertEqual(first["run_id"],rid)
            self.assertEqual(first["tasks"],state["result"]["tasks"])
            journal = worker.query("journal_export",saved["journal_run_id"])
            self.assertEqual(journal["run"]["parent_run_id"],rid)
            with self.assertRaises(WorkspaceError):
                worker.submit("save_project",rid,True).result(5)
            worker.close()
        with local_gateway("critic_fixed") as (gateway,_):
            gateway.memory_calls = [("get_project",{})]
            test_project_save.ProjectSaveTests.add_requirement(gateway.candidate)
            reopened = self.worker(replace(self.settings,base_url=gateway.base_url))
            self.assertFalse(reopened.query("snapshot",rid)["save_available"])
            self.assertIsNone(reopened.query("snapshot",rid)["result"])
            with self.assertRaises(WorkspaceError):
                reopened.submit("save_project",rid,True).result(5)
            child,state = self.complete(reopened)
            self.assertEqual(state["result"]["base_revision"],1)
            saved = reopened.submit("save_project",child,True).result(15)
            self.assertEqual(saved["status"],"committed",saved)
            self.assertEqual(saved["revision"],2)
            self.assertEqual(reopened.query("project_revision","p1",1),first)
            second = reopened.query("project_revision","p1",2)
            self.assertEqual(second["revision"], 2)
            self.assertEqual(second["run_id"], child)
            self.assertEqual(second["requirements"][:len(first["requirements"])], first["requirements"])
            self.assertIn({"id":"R3","description":"Search tasks","priority":"must"}, second["requirements"])
            task = next(t for t in second["tasks"] if t["id"] == "T2")
            self.assertEqual(task["title"], "Add search")
            self.assertEqual(task["depends_on"], ["T1"])
            self.assertIn("R3", task["requirement_ids"])
            self.assertEqual(reopened.query("compare_run",rid)["artifact"]["payload"]["status"],"complete")

    def test_revision_conflict_consumes_attempt_and_no_overwrite(self):
        with local_gateway("fixed_selection") as (gateway,_):
            gateway.memory_calls = [("get_project",{})]
            worker = self.worker(replace(self.settings,base_url=gateway.base_url))
            self.assertEqual(worker.submit("create_project","p1","Selected","metadata").result(15)["status"],"committed")
            rid = worker.submit("start","Plan selected project",RunOptions(10,project_id="p1"),new_id()).result(5)
            self.assertTrue(until(lambda:worker.query("snapshot",rid)["save_available"]))
            repo = ProjectRepository.from_settings(self.settings)
            competing = repo.save("p1",0,sample(),capacity_hours=10,run_id="2"*32)
            denied = worker.submit("save_project",rid,True).result(15)
            self.assertEqual(denied["error_code"],"revision_conflict")
            self.assertFalse(worker.query("snapshot",rid)["save_available"])
            with self.assertRaises(WorkspaceError):
                worker.submit("save_project",rid,True).result(5)
            self.assertEqual(repo.get("p1"),competing)

    def test_maintenance_confirmation_and_idle_guard_preserves_projects(self):
        release = Event()
        async def runner(*args,**kwargs):
            while not release.is_set():
                await asyncio.sleep(.025)
            return success()
        worker = self.worker(runner=runner)
        created = worker.submit("create_project","p1","Selected","detailed").result(15)
        prior = worker.query("project_revision","p1",0)
        rid = worker.submit("start","Plan",RunOptions(10),new_id()).result(5)
        self.assertFalse(worker.query("idle"))
        for action,args in (("journal_delete",(created["journal_run_id"],True)),("journal_purge",(True,)),
                            ("create_project",("other","Not idle","detailed"))):
            with self.assertRaises(WorkspaceError):
                worker.submit(action,*args).result(5)
        release.set()
        self.assertTrue(until(lambda:worker.query("idle")))
        with self.assertRaises(WorkspaceError):
            worker.submit("journal_delete",rid,False).result(5)
        with self.assertRaises(WorkspaceError):
            worker.submit("journal_purge",False).result(5)
        self.assertTrue(worker.submit("journal_delete",rid,True).result(5)["deleted"])
        self.assertIsNone(worker.query("inspection",rid,0))
        self.assertEqual(worker.query("project_revision","p1",0),prior)
        self.assertIn("retention_days",worker.query("journal_health"))
        self.assertEqual(worker.submit("journal_purge",True).result(5)["operation"],"purge")
