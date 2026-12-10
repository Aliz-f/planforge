"""Cursor, projection, privacy and native replay tests using temporary SQLite."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from planforge.config import Settings
from planforge.journal import JournalError, new_id
from planforge.journal_store import JournalStore
from planforge.run_manager import RunManager, RunOptions
from planforge.ui.inspection import (JournalView, observed_metrics, observed_spans, graph_dot,
    filtered, artifact_diff, comparable_artifacts, historical_result, journal_bytes, journal_jsonl)
from planforge.ui.workspace import Workspace, WorkspaceError
from test_orchestration import local_gateway
from test_ui_workspace import until
from test_run_manager import success


class InspectorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-private-key"}),
            journal_db_path=root/"journal.db",db_path=root/"project.db")
        self.store = JournalStore.from_settings(self.settings)

    def test_bounded_cursor_atomic_artifact_pages_and_expiry(self):
        rid = self.store.create_run()["run_id"]
        for n in range(103):
            self.store.append_event(rid,kind="feedback",payload={"index":n})
        a = self.store.put_artifact(rid,kind="candidate",validation_status="rejected",
            payload={"candidate":{"tasks":[]}})
        view = JournalView(rid)
        first = self.store.inspection_page(rid,limit=100)
        self.assertTrue(first["more"])
        view.append(first)
        view.append(first)
        self.assertEqual(len(view.events),100)
        self.assertEqual(view.artifacts,[])
        self.store.finalize(rid,state="incomplete",outcome="incomplete")
        view.refresh(lambda _,run,cursor:self.store.inspection_page(run,after_seq=cursor))
        self.assertEqual([e["seq"] for e in view.events],list(range(1,106)))
        self.assertEqual(view.artifacts,[a])
        self.assertFalse(view.more)
        export = self.store.export_run(rid)
        self.assertEqual(view.events,export["events"])
        self.assertEqual(view.artifacts,export["artifacts"])
        self.assertEqual(json.loads(journal_bytes(export)),export)
        rows = [json.loads(line) for line in journal_jsonl(export).splitlines()]
        rebuilt = {**rows[0]['data'], 'events':[x['data'] for x in rows if x['type']=='event'],
                   'artifacts':[x['data'] for x in rows if x['type']=='artifact']}
        self.assertEqual(rebuilt,export)
        with self.assertRaises(JournalError):
            self.store.inspection_page(rid,limit=101)
        self.assertTrue(self.store.delete_run(rid,confirm=True))
        view.refresh(lambda _,run,cursor:self.store.inspection_page(run,after_seq=cursor))
        self.assertIsNone(view.run)
        self.assertEqual(view.events,[])
        self.assertEqual(view.artifacts,[])

    def test_observed_graph_and_filter_no_invented_nodes(self):
        rid = self.store.create_run()["run_id"]
        def emit(kind,actor,span,parent=None,status="started",payload=None):
            return self.store.append_event(rid,kind=kind,actor=actor,span_id=span,
                 parent_span_id=parent,status=status,payload=payload)
        emit("agent_start","RequirementsEngineer","a")
        emit("tool_requested","RequirementsEngineer","t","a",payload={"tool_name":"consult_architect"})
        emit("agent_start","SoftwareArchitect","b","t")
        emit("agent_end","SoftwareArchitect","b","t","ok",{"duration_ms":9})
        emit("tool_end","RequirementsEngineer","t","a","ok",{"duration_ms":11,"dispatched":True})
        emit("tool_requested","RequirementsEngineer","x","a",payload={"tool_name":'bad"; n99 -> n0; "'})
        emit("tool_blocked","RequirementsEngineer","x","a","blocked",{"dispatched":False})
        events = self.store.events(rid)
        nodes = observed_spans(events)
        self.assertEqual([n["id"] for n in nodes],["a","t","b","x"])
        self.assertEqual([n["status"] for n in nodes],["open","ok","ok","blocked"])
        self.assertEqual(nodes[2]["parent"],"t")
        self.assertEqual(nodes[2]["duration_ms"],9)
        self.assertFalse(nodes[3]["dispatched"])
        dot = graph_dot(nodes)
        self.assertIn("n0 -> n1;",dot)
        self.assertIn("n1 -> n2;",dot)
        self.assertNotIn("PlanCritic",dot)
        self.assertEqual(observed_spans(events,terminal=True)[0]["status"],"end unavailable")
        self.assertEqual(len(filtered(events,actors=["SoftwareArchitect"],statuses=["ok"])),1)
        self.assertEqual(len(filtered(events,kinds=["tool_requested"],search="CONSULT_ARCHITECT")),1)

    def test_partial_usage_and_recorded_summary_precedence(self):
        rid = self.store.create_run()["run_id"]
        self.store.append_event(rid,kind="model_request")
        self.store.append_event(rid,kind="model_response",payload={"usage":{"input_token_count":12,
            "output_token_count":None,"total_token_count":None}})
        self.store.append_event(rid,kind="model_request")
        events = self.store.events(rid)
        live = observed_metrics(self.store.get_run(rid),events)["metrics"]
        self.assertEqual(live["model_turns"],2)
        self.assertIsNone(live["token_usage"]["input_token_count"])
        self.assertEqual(live["usage_observed_subtotal"]["input_token_count"],12)
        self.assertIsNone(live["runtime_counters"]["charged_model_turns"])
        final = self.store.finalize(rid,state="incomplete",summary={"metrics":{"model_turns":3,
            "token_usage":{"total_token_count":None}}})
        replay = observed_metrics(final,events,partial=True)
        self.assertEqual(replay["source"],"Recorded summary")
        self.assertEqual(replay["metrics"]["model_turns"],3)
        self.assertIsNone(replay["metrics"]["token_usage"]["total_token_count"])

    def test_metadata_and_redacted_artifacts_no_reconstruction(self):
        rid = self.store.create_run(capture_mode="metadata")["run_id"]
        a = self.store.put_artifact(rid,kind="plan_result",validation_status="accepted",
            payload={"status":"complete","markdown":"private content"})
        self.store.append_event(rid,kind="model_request",payload={"text":"private prompt"})
        self.store.finalize(rid,state="completed",outcome="complete",
            metadata_summary={"status":"complete","result_artifact_id":a["artifact_id"],
                              "metrics":{"model_turns":1}})
        view = JournalView(rid).refresh(lambda _,run,cursor:self.store.inspection_page(run,after_seq=cursor))
        self.assertEqual(comparable_artifacts(view.artifacts),[])
        self.assertEqual(historical_result(view)["payload"],{"omitted":"metadata_only"})
        self.assertNotIn("private",journal_bytes(self.store.export_run(rid)).decode())
        self.assertEqual(observed_metrics(view.run,view.events)["metrics"]["model_turns"],1)
        other = self.store.create_run()["run_id"]
        before = self.store.put_artifact(other,kind="candidate",validation_status="rejected",
            payload={"tasks":["old"],"secret":self.settings.api_key,"text":"<think>private-hidden</think>"})
        after = self.store.put_artifact(other,kind="candidate",validation_status="accepted",
            payload={"tasks":["new"]})
        result = artifact_diff(before,after)
        self.assertIn("old",result)
        self.assertIn("new",result)
        self.assertNotIn(self.settings.api_key,result)
        self.assertNotIn("private-hidden",result)
        with self.assertRaises(ValueError):
            artifact_diff(a,after)

    def test_exact_native_replay_and_export_after_worker_restart(self):
        with local_gateway("critic_fixed") as (gateway,_):
            settings = replace(self.settings,base_url=gateway.base_url)
            worker = Workspace(settings)
            self.addCleanup(worker.close)
            rid = worker.submit("start","Plan synthetic task manager",RunOptions(10,critic_enabled=True),new_id()).result(5)
            def done():
                state = worker.query("snapshot",rid)
                return state if state["result"] is not None and not state["live_pending"] else None
            self.assertEqual(until(done)["run"]["state"],"completed")
            view = JournalView(rid).refresh(worker.query)
            self.assertFalse(view.more)
            data = worker.query("journal_export",rid)
            self.assertEqual(view.events,data["events"])
            self.assertEqual(view.artifacts,data["artifacts"])
            self.assertEqual(len([s for s in observed_spans(view.events) if s["kind"]=="agent"]),4)
            self.assertTrue(any(a["kind"]=="review" and a["validation_status"]=="accepted" for a in view.artifacts))
            self.assertEqual(historical_result(view)["payload"]["status"],"complete")
            calls = gateway.wire_requests
            worker.close()
            reopened = Workspace(settings)
            self.addCleanup(reopened.close)
            replay = JournalView(rid).refresh(reopened.query)
            self.assertEqual(replay.events,view.events)
            self.assertEqual(replay.artifacts,view.artifacts)
            self.assertIsNone(reopened.query("snapshot",rid)["result"])
            self.assertEqual(reopened.query("journal_export",rid),data)
            self.assertEqual(gateway.wire_requests,calls)

    def test_live_cursor_reads_do_not_start_or_export_active(self):
        async def runner(*args,**kwargs):
            capture = kwargs["run_context"]
            capture.emit("feedback",payload={"text":"visible marker"})
            await asyncio.sleep(.2)
            return success()
        worker = Workspace(self.settings,manager_factory=lambda s:RunManager(s,runner=runner))
        self.addCleanup(worker.close)
        rid = worker.submit("start","Plan",RunOptions(10),new_id()).result(5)
        view = JournalView(rid)
        def seen():
            view.refresh(worker.query)
            return any(e["kind"]=="feedback" for e in view.events)
        self.assertTrue(until(seen))
        with self.assertRaises(WorkspaceError):
            worker.query("journal_export",rid)
        before = view.cursor
        def ended():
            view.refresh(worker.query)
            return view.run["state"]=="completed"
        self.assertTrue(until(ended))
        self.assertGreater(view.cursor,before)
        self.assertEqual(len({e["seq"] for e in view.events}),len(view.events))
        self.assertEqual(len(worker.query("journal_runs")),1)
