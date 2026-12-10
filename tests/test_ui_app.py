"""Streamlit AppTest uses actual worker/manager with synthetic runner fixtures."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
from threading import Event
from time import monotonic, sleep
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from planforge.config import ROOT, Settings
from planforge.orchestration import _result
from planforge.run_manager import RunManager
from planforge.ui.workspace import Workspace
from test_run_manager import success, failure


class AppTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-private-key"}),
            journal_db_path=root/"journal.db",db_path=root/"project.db")

    def app(self,runner,settings=None):
        worker = Workspace(settings or self.settings,manager_factory=lambda s:RunManager(s,runner=runner))
        self.addCleanup(worker.close)
        patcher = patch("planforge.ui.app.get_workspace",return_value=worker)
        patcher.start()
        self.addCleanup(patcher.stop)
        at = AppTest.from_file(str(ROOT/"app.py"),default_timeout=15).run()
        self.assertFalse(at.exception,at.exception)
        return at,worker

    def button(self,at,label):
        return next(b for b in at.button if b.label==label)

    def refresh_until(self,at,condition):
        end = monotonic()+12
        while monotonic()<end:
            at.run()
            self.assertFalse(at.exception,at.exception)
            if condition():
                return
            sleep(.05)
        self.fail("Expected UI state not reached")

    def test_missing_credential_and_help_navigation(self):
        async def runner(*args,**kwargs):
            self.fail("No credential must not dispatch")
        at,worker = self.app(runner,replace(self.settings,api_key=""))
        self.assertTrue(self.button(at,"Start planning").disabled)
        self.assertEqual(worker.query("runs"),[])
        at.radio[0].set_value("Help & settings").run()
        self.assertFalse(at.exception)
        self.assertTrue(any(x.value=="Help & settings" for x in at.header))

    def test_submit_rerun_result_and_no_duplicate(self):
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append(request)
            await asyncio.sleep(.2)
            return success()
        at,worker = self.app(runner)
        at.text_area[0].set_value("Build a task manager")
        at.number_input[0].set_value(10.0)
        self.button(at,"Start planning").click().run()
        self.refresh_until(at,lambda:bool(at.success))
        self.assertEqual(calls,["Build a task manager"])
        self.assertEqual(len(worker.query("runs")),1)
        at.run()
        self.assertFalse(at.exception)
        self.assertEqual(len(calls),1)
        self.assertTrue(any(x.label=="Estimated effort" for x in at.metric))
        elapsed = next(x.value for x in at.metric if x.label=="Elapsed")
        self.assertTrue(elapsed.endswith(" s"),elapsed)

    def test_clarification_then_cancel(self):
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append(kwargs.get("clarification_history"))
            if len(calls)==1:
                return _result("incomplete",10,"Need detail","Answer",
                    clarification_questions=["Which database?"])
            await asyncio.sleep(30)
            return failure()
        at,worker = self.app(runner)
        at.text_area[0].set_value("Build a task manager")
        at.number_input[0].set_value(10.0)
        next(c for c in at.checkbox if c.label=="Allow clarification questions").check()
        self.button(at,"Start planning").click().run()
        self.refresh_until(at,lambda:any(b.label=="Continue planning" for b in at.button))
        self.assertTrue(self.button(at,"Start planning").disabled)
        at.text_input[0].set_value("SQLite")
        self.button(at,"Continue planning").click().run()
        self.refresh_until(at,lambda:any(b.label=="Cancel run" and not b.disabled for b in at.button))
        self.button(at,"Cancel run").click().run()
        self.refresh_until(at,lambda:any(m.label=="Run state" and m.value=="Cancelled" for m in at.metric))
        self.assertEqual(len(calls),2)
        self.assertEqual(calls[1],[[{"question":"Which database?","answer":"SQLite"}]])
        self.assertEqual(len(worker.query("runs")),2)

    def test_reconnect_and_retry_explicit_resupplied_request(self):
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append(request)
            return failure()
        at,worker = self.app(runner)
        at.text_area[0].set_value("Original synthetic request")
        self.button(at,"Start planning").click().run()
        self.refresh_until(at,lambda:any(m.label=="Run state" and m.value=="Incomplete" for m in at.metric))
        original = worker.query("runs")[0]["run_id"]
        other = AppTest.from_file(str(ROOT/"app.py"),default_timeout=15).run()
        self.assertFalse(other.exception)
        self.button(other,"Open run").click().run()
        self.refresh_until(other,lambda:any(m.label=="Run state" and m.value=="Incomplete" for m in other.metric))
        self.assertEqual(other.text_area[0].value,"")
        self.assertEqual(calls,["Original synthetic request"])
        other.text_area[0].set_value("Explicit revised request")
        self.button(other,"Retry selected run").click().run()
        self.refresh_until(other,lambda:len(worker.query("runs"))==2 and
            any(m.label=="Run state" and m.value=="Incomplete" for m in other.metric))
        self.assertEqual(calls,["Original synthetic request","Explicit revised request"])
        child = worker.query("runs")[0]["run_id"]
        self.assertEqual(worker.query("snapshot",child)["run"]["parent_run_id"],original)

    def test_inspector_retained_filters_artifacts_and_export(self):
        from planforge.journal_store import JournalStore
        async def runner(*args,**kwargs):
            self.fail("Replay must not invoke provider")
        store = JournalStore.from_settings(self.settings)
        rid = store.create_run()["run_id"]
        store.append_event(rid,kind="agent_start",actor="RequirementsEngineer",span_id="agent")
        store.append_event(rid,kind="model_request",actor="RequirementsEngineer",
            span_id="model",parent_span_id="agent",payload={"text":"synthetic unique marker"})
        store.put_artifact(rid,kind="candidate",validation_status="rejected",payload={"task":"old"})
        store.put_artifact(rid,kind="candidate",validation_status="accepted",payload={"task":"new"})
        store.finalize(rid,state="incomplete",outcome="incomplete")
        at,worker = self.app(runner)
        at.radio[0].set_value("Execution inspector").run()
        self.assertFalse(at.exception,at.exception)
        def select(view):
            next(r for r in at.radio if r.label=="Inspector view").set_value(view).run()
            self.assertFalse(at.exception,at.exception)
        select("Activity")
        next(t for t in at.text_input if t.label=="Search recorded events").set_value("unique marker").run()
        self.assertFalse(at.exception,at.exception)
        self.assertTrue(any("1 matching recorded events" in c.value for c in at.caption))
        select("Feedback & revisions")
        self.assertTrue(any(x.value=="Compare recorded artifacts" for x in at.subheader))
        self.assertTrue(any("old" in x.value and "new" in x.value for x in at.code))
        select("Metrics")
        self.assertEqual(next(m.value for m in at.metric if m.label=="Total tokens"),"Unavailable")
        select("Export")
        self.button(at,"Prepare redacted journal").click().run()
        self.assertFalse(at.exception,at.exception)
        self.assertTrue(at.get("download_button"))
        self.assertEqual(len(worker.query("journal_runs")),1)

    def test_inspector_live_events_increment_without_duplicate(self):
        release = Event()
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append(request)
            capture = kwargs["run_context"]
            capture.emit("feedback",payload={"text":"live marker one"})
            while not release.is_set():
                await asyncio.sleep(.025)
            capture.emit("feedback",payload={"text":"live marker two"})
            return success()
        at,worker = self.app(runner)
        at.text_area[0].set_value("Live synthetic request")
        self.button(at,"Start planning").click().run()
        self.refresh_until(at,lambda:any(r.label=="Inspector view" for r in at.radio)
            and any(m.label=="Run state" and m.value=="Running" for m in at.metric))
        next(r for r in at.radio if r.label=="Inspector view").set_value("Activity").run()
        next(t for t in at.text_input if t.label=="Search recorded events").set_value("live marker").run()
        self.refresh_until(at,lambda:any("1 matching recorded events" in c.value for c in at.caption))
        release.set()
        self.refresh_until(at,lambda:bool(at.success))
        self.assertTrue(any("2 matching recorded events" in c.value for c in at.caption))
        self.assertEqual(calls,["Live synthetic request"])
        self.assertEqual(len(worker.query("journal_runs")),1)
