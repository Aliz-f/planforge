"""Offline UI bridge tests; actual manager, temporary SQLite, no campus calls."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
from threading import Event, get_ident
from time import monotonic, sleep
import unittest

from planforge.config import Settings
from planforge.journal import new_id
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from planforge.orchestration import _result
from planforge.run_manager import RunManager, RunOptions
from planforge.ui.workspace import Workspace, WorkspaceError
from test_run_manager import failure, success
from test_orchestration import local_gateway


def until(fn,timeout=10):
    end = monotonic()+timeout
    while monotonic()<end:
        result = fn()
        if result:
            return result
        sleep(.025)
    raise AssertionError("Expected condition was not observed")


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-private-key"}),
            journal_db_path=root/"journal.db",db_path=root/"project.db")

    def workspace(self,runner=None,settings=None):
        worker = Workspace(settings or self.settings,
            manager_factory=lambda s:RunManager(s,runner=runner))
        self.addCleanup(worker.close)
        return worker

    def terminal(self,worker,rid):
        def read():
            state = worker.query("snapshot",rid)
            return state if state and state["result"] is not None and not state["live_pending"] else None
        return until(read)

    def test_owner_thread_idempotency_polling_and_cancel(self):
        started = Event()
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append((request,get_ident()))
            started.set()
            await asyncio.sleep(30)
        worker = self.workspace(runner)
        opts,key = RunOptions(10),new_id()
        rid = worker.submit("start","Plan",opts,key).result(5)
        self.assertTrue(started.wait(5))
        self.assertEqual(worker.submit("start","Plan",opts,key).result(5),rid)
        first = worker.query("snapshot",rid)
        self.assertEqual(first["run"]["state"],"running")
        self.assertIsNone(first["result"])
        self.assertNotEqual(calls[0][1],get_ident())
        self.assertEqual(len(calls),1)
        worker.submit("cancel",rid).result(5)
        state = self.terminal(worker,rid)
        self.assertEqual(state["run"]["state"],"cancelled")
        self.assertIsInstance(state["elapsed_ms"],int)
        self.assertNotEqual(state["result"]["status"],"complete")
        state["run"]["state"]="forged"
        self.assertEqual(worker.query("snapshot",rid)["run"]["state"],"cancelled")

    def test_clarification_and_explicit_retry_use_same_manager(self):
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append((request,kwargs.get("clarification_history")))
            if len(calls)==1:
                return _result("incomplete",10,"Question","Answer it",
                    clarification_questions=["Which database?"])
            return failure()
        worker = self.workspace(runner)
        options = RunOptions(10,interactive=True,capture_mode="metadata")
        rid = worker.submit("start","Initial request",options,new_id()).result(5)
        first = self.terminal(worker,rid)
        self.assertEqual(first["control"]["session_state"],"waiting_for_input")
        self.assertEqual(first["result"]["clarification_questions"],["Which database?"])
        key = new_id()
        child = worker.submit("answer",rid,["SQLite"],key).result(5)
        self.assertEqual(worker.submit("answer",rid,["SQLite"],key).result(5),child)
        second = self.terminal(worker,child)
        self.assertEqual(second["run"]["parent_run_id"],rid)
        self.assertEqual(second["run"]["capture_mode"],"metadata")
        self.assertEqual(calls[1][1],[[{"question":"Which database?","answer":"SQLite"}]])
        third = worker.submit("retry",child,"Revised explicit request",RunOptions(10),new_id()).result(5)
        final = self.terminal(worker,third)
        self.assertEqual(final["run"]["parent_run_id"],child)
        self.assertNotEqual(final["run"]["session_id"],second["run"]["session_id"])
        self.assertEqual(calls[2],("Revised explicit request",None))

    def test_read_only_projects_and_retained_run_selection(self):
        worker = self.workspace(lambda *a,**k:None)
        self.assertEqual(worker.query("projects"),[])
        self.assertFalse(self.settings.db_path.exists())
        ProjectRepository.from_settings(self.settings).create("p1","Synthetic")
        self.assertEqual(worker.query("projects")[0]["id"],"p1")
        self.assertEqual(worker.query("runs"),[])
        with self.assertRaises(WorkspaceError):
            worker.query("start","Plan",RunOptions(10),new_id())

    def test_validation_prevents_dispatch_and_metadata_upgrade(self):
        async def runner(*args,**kwargs):
            self.fail("Invalid submission must never dispatch")
        worker = self.workspace(runner,replace(self.settings,journal_mode="metadata"))
        for request,options in (("",RunOptions(10)),("x"*(self.settings.max_input_chars+1),RunOptions(10)),
                (self.settings.api_key,RunOptions(10)),("Plan",RunOptions(float("nan"))),
                ("Plan",RunOptions(10,interactive=True,project_id="p1")),
                ("Plan",RunOptions(10,capture_mode="detailed"))):
            with self.subTest(request_len=len(request),options=options),self.assertRaises(WorkspaceError):
                worker.submit("start",request,options,new_id()).result(5)
        self.assertEqual(worker.query("runs"),[])
        no_key = self.workspace(runner,replace(self.settings,api_key="",
            journal_db_path=self.settings.journal_db_path.with_name("no-key.db")))
        with self.assertRaises(WorkspaceError):
            no_key.submit("start","Plan",RunOptions(10),new_id()).result(5)

    def test_actual_native_loopback_plan_through_worker(self):
        with local_gateway("critic_fixed") as (gateway,_):
            worker = self.workspace(settings=replace(self.settings,base_url=gateway.base_url))
            rid = worker.submit("start","Plan task manager",
                RunOptions(10,critic_enabled=True),new_id()).result(5)
            final = self.terminal(worker,rid)
            self.assertIsNone(gateway.failure)
            self.assertEqual(final["result"]["status"],"complete",final)
            self.assertEqual(final["run"]["state"],"completed")
            self.assertTrue(final["result"]["validation"]["valid"])
            self.assertEqual(final["result"]["critic_review"]["verdict"],"approve")
            metrics = final["run"]["summary"]["metrics"]
            self.assertEqual(metrics["transport_attempts"],gateway.wire_requests)
            self.assertEqual(metrics["session_usage"]["charged_model_turns"],8)
            self.assertEqual(metrics["session_usage"]["charged_tool_calls"],4)
            self.assertEqual(metrics["validations_ok"],1)
            self.assertEqual(worker.query("runs")[0]["run_id"],rid)

    def test_existing_project_native_read_does_not_save(self):
        repo = ProjectRepository.from_settings(self.settings)
        before = repo.create("p1","Synthetic task manager")
        with local_gateway("critic_fixed") as (gateway,_):
            gateway.memory_calls = [("get_project",{})]
            worker = self.workspace(settings=replace(self.settings,base_url=gateway.base_url))
            rid = worker.submit("start","Plan selected project",
                RunOptions(10,critic_enabled=True,project_id="p1"),new_id()).result(5)
            final = self.terminal(worker,rid)
            self.assertIsNone(gateway.failure)
            self.assertEqual(final["result"]["status"],"complete",final)
            self.assertEqual(final["result"]["base_revision"],0)
            self.assertEqual(final["run"]["project_id"],"p1")
            self.assertEqual(final["result"]["critic_review"]["verdict"],"approve")
            self.assertEqual(repo.get("p1"),before)
            self.assertEqual(len(worker.query("runs")),1)

    def test_terminal_elapsed_matches_journal_in_both_modes_and_after_restart(self):
        async def runner(*args,**kwargs):
            await asyncio.sleep(.05)
            return success()
        worker = self.workspace(runner)
        ids = []
        for mode in ("detailed","metadata"):
            rid = worker.submit("start","Plan",RunOptions(10,capture_mode=mode),new_id()).result(5)
            state = self.terminal(worker,rid)
            store = JournalStore.from_settings(self.settings)
            terminal = store.events(rid)[-1]
            self.assertEqual(terminal["kind"],"run_end")
            self.assertEqual(state["elapsed_ms"],terminal["elapsed_ms"])
            self.assertGreater(state["elapsed_ms"],0)
            ids.append((rid,terminal["elapsed_ms"]))
        worker.close()
        reopened = self.workspace(runner)
        for rid,elapsed in ids:
            state = reopened.query("snapshot",rid)
            self.assertIsNone(state["result"])
            self.assertEqual(state["elapsed_ms"],elapsed)

    def test_close_releases_lease_without_replaying(self):
        async def runner(*args,**kwargs):
            await asyncio.sleep(30)
        worker = self.workspace(runner)
        rid = worker.submit("start","Plan",RunOptions(10),new_id()).result(5)
        worker.close()
        with self.assertRaises(WorkspaceError):
            worker.query("snapshot",rid)
        reopened = self.workspace(runner)
        state = reopened.query("snapshot",rid)
        self.assertEqual(state["run"]["state"],"cancelled")
        self.assertIsNone(state["result"])
