"""Actual native SDK observable journal regressions using loopback gateway."""
import asyncio
from collections import Counter
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agent_framework import Content, Message

from planforge.cli import main
from planforge.config import Settings
from planforge.journal import JournalPolicy, MIB
from planforge.journal_capture import visible_messages, usage_fields
from planforge.journal_store import JournalStore
from planforge.observed import run_observed_plan
from test_orchestration import local_gateway


class CaptureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                                journal_db_path=Path(folder.name)/"execution.db")
        self.store = JournalStore.from_settings(self.settings)

    def invoke(self, scenario="critic_approve", *, critic=True, stream_usage=False,
               mode=None, store=None, history=None, capacity=10):
        store = store or self.store
        with local_gateway(scenario) as (gateway,client), patch("planforge.agents.create_client",return_value=client):
            gateway.stream_usage = stream_usage
            observed = asyncio.run(run_observed_plan("Plan a task manager",None,False,self.settings,
                capacity_hours=capacity, critic_enabled=critic, store=store,
                capture_mode=mode, clarification_history=history))
            self.assertIsNone(gateway.failure)
        return observed, store.export_run(observed.run["run_id"]), gateway

    def test_native_four_agent_messages_tool_io_and_exact_review_alias(self):
        observed,data,gateway = self.invoke()
        self.assertEqual(observed.result["status"],"complete",observed.result)
        events = data["events"]
        self.assertEqual([e["seq"] for e in events],list(range(1,len(events)+1)))
        self.assertEqual(events[0]["kind"],"run_start")
        self.assertEqual(events[-1]["kind"],"run_end")
        requests = [e for e in events if e["kind"]=="model_request"]
        responses = [e for e in events if e["kind"]=="model_response"]
        self.assertEqual(len(requests),sum(gateway.requests.values()),data["run"]["summary"])
        self.assertEqual(len(responses),len(requests))
        counts = Counter(e["actor"] for e in requests)
        self.assertEqual(counts,{"RequirementsEngineer":4,"SoftwareArchitect":1,
                                 "ProjectPlanner":2,"PlanCritic":1})
        self.assertTrue(all(e["parent_span_id"] for e in requests))
        starts = {e["span_id"]:e for e in events if e["kind"] in ("agent_start","model_request","tool_requested")}
        for event in starts.values():
            if event["parent_span_id"]:
                self.assertIn(event["parent_span_id"],starts)
        tools = [e for e in events if e["kind"]=="tool_requested"]
        self.assertEqual([e["payload"]["tool_name"] for e in tools],
                         ["consult_architect","consult_planner","check_candidate","consult_critic"])
        self.assertTrue(all("arguments" in e["payload"] for e in tools))
        self.assertEqual(len([e for e in events if e["kind"]=="tool_result"]),4)
        self.assertEqual(len([e for e in events if e["kind"]=="tool_end"]),4)
        exported = json.dumps(data)
        self.assertIn("Independent PlanCritic",exported)
        for actor, wire_messages in (("RequirementsEngineer",gateway.supervisor_messages),
                                     ("SoftwareArchitect",gateway.architect_messages),
                                     ("ProjectPlanner",gateway.planner_messages),
                                     ("PlanCritic",gateway.critic_messages)):
            first = next(e for e in requests if e["actor"]==actor)
            recorded = first["payload"]["system_instructions"]
            self.assertTrue(recorded, actor)
            self.assertEqual(recorded[0]["role"],"system")
            # Role marker is actual SDK options instruction text, matching
            # the beginning of the synthetic gateway's actual system message.
            wire_system = next(m["content"] for m in wire_messages[0] if m["role"]=="system")
            self.assertEqual(recorded[0]["contents"][0]["text"].splitlines()[0],
                             wire_system.splitlines()[0])
        self.assertIn("Review or prepare the actual project candidate.",exported)
        self.assertIn("check_candidate",exported)
        self.assertIn("application_envelope",exported)
        self.assertNotIn("synthetic-key",exported)
        self.assertNotIn(gateway.reference,exported)
        candidates = [a for a in data["artifacts"] if a["kind"]=="candidate"
                      and a["payload"].get("stage")=="planner_validation"]
        review = next(a for a in data["artifacts"] if a["kind"]=="review")
        self.assertEqual(review["payload"]["reviewed_candidate_ref"],candidates[0]["artifact_id"])
        self.assertEqual(candidates[0]["validation_status"],"accepted")
        self.assertEqual(review["validation_status"],"accepted")
        self.assertEqual(data["run"]["state"],"completed")
        self.assertEqual(data["run"]["summary"]["metrics"]["tool_ok"],4)
        self.assertIsNone(data["run"]["summary"]["metrics"]["transport_attempts"])
        self.assertEqual(observed.result["critic_review"]["verdict"],"approve")

    def test_complete_token_usage_once_per_chat_turn(self):
        observed,data,gateway = self.invoke(stream_usage=True)
        self.assertEqual(observed.result["status"],"complete")
        metrics = data["run"]["summary"]["metrics"]
        n = sum(gateway.requests.values())
        self.assertEqual(metrics["model_turns"],n)
        self.assertEqual(metrics["token_usage"],{"input_token_count":10*n,
                         "output_token_count":10*n,"total_token_count":20*n})
        self.assertEqual(metrics["usage_coverage"]["total_token_count"],{"observed_turns":n,"total_turns":n})

    def test_partial_usage_is_not_fabricated(self):
        observed,data,gateway = self.invoke(stream_usage=False)
        self.assertEqual(observed.result["status"],"complete")
        metrics = data["run"]["summary"]["metrics"]
        coverage = metrics["usage_coverage"]["total_token_count"]
        self.assertLess(coverage["observed_turns"],coverage["total_turns"])
        self.assertIsNone(metrics["token_usage"]["total_token_count"])
        self.assertEqual(metrics["usage_observed_subtotal"]["total_token_count"],
                         20*coverage["observed_turns"] if coverage["observed_turns"] else None)

    def test_rejected_architecture_and_revised_review_retained(self):
        observed,data,_ = self.invoke("architect_gate_repair",critic=False)
        self.assertEqual(observed.result["status"],"complete")
        artifacts = [a for a in data["artifacts"] if a["kind"]=="architecture"]
        self.assertEqual([a["validation_status"] for a in artifacts],["rejected","accepted"])
        self.assertIn("rejected-raw-marker",json.dumps(artifacts[0]))
        self.assertTrue(any(e["kind"]=="tool_blocked" for e in data["events"]))
        observed,data,_ = self.invoke("critic_revise")
        self.assertEqual(observed.result["status"],"complete")
        reviews = [a for a in data["artifacts"] if a["kind"]=="review"]
        self.assertEqual(len(reviews),2)
        self.assertNotEqual(reviews[0]["payload"]["reviewed_candidate_ref"],
                            reviews[1]["payload"]["reviewed_candidate_ref"])
        self.assertIn("Access checks not explicit",json.dumps(reviews[0]))
        self.assertIn("Unauthorized access rejected",json.dumps(data["artifacts"]))

    def test_rejected_review_redacts_secret_even_in_native_result(self):
        observed,data,_ = self.invoke("critic_secret")
        self.assertEqual(observed.result["status"],"incomplete")
        review = next(a for a in data["artifacts"] if a["kind"]=="review")
        self.assertEqual(review["validation_status"],"rejected")
        self.assertNotIn("synthetic-key",json.dumps(data))
        self.assertNotIn(b"synthetic-key",self.settings.journal_db_path.read_bytes())

    def test_projection_excludes_reasoning_and_raw_fields(self):
        message = Message("assistant", contents=[Content.from_text("visible answer"),
                       Content.from_text_reasoning(text="hidden-text",protected_data="private-protected")],
                       additional_properties={"secret":"private-additional"},
                       raw_representation={"secret":"private-raw"})
        data = json.dumps(visible_messages([message]))
        self.assertIn("visible answer",data)
        self.assertIn("hidden_reasoning",data)
        for marker in ("hidden-text","private-protected","private-additional","private-raw"):
            self.assertNotIn(marker,data)
        self.assertEqual(usage_fields({"input_token_count":3,"total_token_count":-1}),
                         {"input_token_count":3,"output_token_count":None,"total_token_count":None})

    def test_preflight_has_terminal_no_provider_call(self):
        observed = asyncio.run(run_observed_plan("Missing capacity",None,False,self.settings,store=self.store))
        data = self.store.export_run(observed.run["run_id"])
        self.assertEqual(observed.result["status"],"incomplete")
        self.assertEqual(data["run"]["state"],"incomplete")
        self.assertEqual(data["run"]["summary"]["metrics"]["model_turns"],0)
        self.assertFalse(any(e["kind"]=="model_request" for e in data["events"]))

    def test_metadata_mode_retains_counts_not_conversation(self):
        observed,data,gateway = self.invoke(mode="metadata")
        self.assertEqual(observed.result["status"],"complete")
        self.assertEqual(data["run"]["journal_status"],"metadata")
        raw = json.dumps(data)
        self.assertNotIn("Plan a task manager",raw)
        self.assertNotIn("Independent PlanCritic",raw)
        self.assertEqual(data["run"]["summary"]["metadata"]["metrics"]["model_turns"],sum(gateway.requests.values()))
        self.assertIn("consult_critic",raw)

    def test_quota_failure_fails_closed_and_reserves_terminal(self):
        small = JournalStore(Path(self.settings.journal_db_path).with_name("small.db"),
                policy=JournalPolicy(max_events=5,max_bytes=MIB,run_bytes=MIB,max_payload_bytes=1024),
                secret=self.settings.api_key)
        observed,data,_ = self.invoke(store=small)
        self.assertEqual(observed.result["status"],"error")
        self.assertEqual(data["run"]["journal_status"],"failed")
        self.assertEqual(data["events"][-1]["kind"],"run_end")

    def test_cli_replay_without_provider_and_linked_clarifications(self):
        with local_gateway("clarification") as (gateway,client), \
             patch("planforge.agents.create_client",return_value=client), \
             patch("planforge.cli.load_settings",return_value=self.settings), \
             patch("sys.stdin",io.StringIO("SQLite please\n")), \
             contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            code = main(["--sample","--interactive","--capacity-hours","10"])
        self.assertEqual(code,0)
        runs = self.store.list_runs()
        self.assertEqual(len(runs),2)
        newest = next(r for r in runs if r["attempt"]==2)
        previous = next(r for r in runs if r["attempt"]==1)
        self.assertEqual(newest["session_id"],previous["session_id"])
        self.assertEqual(newest["parent_run_id"],previous["run_id"])
        self.assertIn("SQLite please",json.dumps(self.store.export_run(newest["run_id"])))
        output = io.StringIO()
        with patch("planforge.cli.load_settings",return_value=self.settings), \
             patch("planforge.orchestration.build_agents") as build, \
             contextlib.redirect_stdout(output):
            self.assertEqual(main(["--journal-show",newest["run_id"]]),0)
        build.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["run"]["run_id"],newest["run_id"])

    def test_cancelled_observed_run_finalizes_without_success(self):
        async def cancelled(*args,**kwargs):
            raise asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            asyncio.run(run_observed_plan("Plan",None,False,self.settings,capacity_hours=10,
                                         store=self.store,runner=cancelled))
        row = self.store.list_runs()[0]
        self.assertEqual(row["state"],"cancelled")
        self.assertEqual(self.store.events(row["run_id"])[-1]["kind"],"run_end")

    def test_native_critic_format_repair_retains_all_attempts(self):
        observed,data,gateway = self.invoke("critic_format_repair")
        self.assertEqual(observed.result["status"],"complete")
        reviews = [a for a in data["artifacts"] if a["kind"]=="review"]
        self.assertEqual([a["validation_status"] for a in reviews],["rejected","rejected","accepted"])
        self.assertEqual(len({a["payload"]["reviewed_candidate_ref"] for a in reviews}),1)
        self.assertIn("private-format-marker",json.dumps(reviews[0]))
        self.assertEqual(data["run"]["summary"]["metrics"]["tool_error"],2)
        self.assertEqual(data["run"]["summary"]["metrics"]["specialist_artifact_rejections"],2)
        self.assertEqual(data["run"]["summary"]["metrics"]["agent_errors"],0)
        self.assertEqual(gateway.requests["critic"],3)
        failures = [e for e in data["events"] if e["kind"]=="tool_end"
                    and e["status"]=="error"
                    and e["payload"].get("tool_name")=="consult_critic"]
        self.assertEqual(len(failures),2)
        self.assertTrue(all(e["payload"].get("reason_code")=="invalid_critic_output"
                            for e in failures))

    def test_active_run_query_and_cursor_before_terminal(self):
        # Actual stored events are readable while the provider turn is pending.
        from planforge.orchestration import _result
        captured = {}
        async def runner(*args,run_context,**kwargs):
            captured["run_id"] = run_context.run_id
            other = JournalStore(self.settings.journal_db_path)
            row = other.get_run(run_context.run_id)
            self.assertEqual(row["state"],"running")
            first = other.events(run_context.run_id,limit=1)
            self.assertEqual(first[0]["kind"],"run_start")
            rest = other.events(run_context.run_id,after_seq=first[0]["seq"])
            self.assertEqual([e["kind"] for e in rest],["request"])
            return _result("incomplete",10,"No plan","Clarify")
        created = []
        observed = asyncio.run(run_observed_plan("Plan",None,False,self.settings,capacity_hours=10,
            store=self.store,runner=runner,on_created=lambda record: created.append(record["run_id"])))
        self.assertEqual(created,[captured["run_id"]])
        self.assertEqual(observed.run["state"],"incomplete")
        self.assertEqual(self.store.events(created[0])[-1]["kind"],"run_end")

    def test_live_failure_recovery_journal_classifies_argument_rejection(self):
        observed,data,gateway = self.invoke("critic_argument_recovery")
        self.assertEqual(observed.result["status"],"complete",observed.result)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["tool_requests"],6)
        self.assertEqual(metrics["tool_admitted"],4)
        self.assertEqual(metrics["tool_dispatched"],4)
        self.assertEqual(metrics["tool_native_returned"],4)
        self.assertEqual(metrics["tool_accepted"],4)
        self.assertEqual(metrics["tool_argument_rejected"],2)
        self.assertEqual(metrics["runtime_counters"]["charged_tool_calls"],6)
        self.assertEqual(metrics["runtime_counters"]["specialist_attempts"],
                         {"consult_architect":1,"consult_planner":1,"consult_critic":1})
        rejects = [e for e in data["events"] if e["kind"]=="tool_blocked" and
                   e["payload"].get("reason_code")=="invalid_tool_arguments"]
        self.assertEqual(len(rejects),2)
        self.assertTrue(all(not e["payload"]["dispatched"] for e in rejects))
        self.assertTrue(all(e["payload"]["result"][0]["text"]["error_code"]=="invalid_tool_arguments"
                            for e in rejects))
        review = next(a for a in data["artifacts"] if a["kind"]=="review")
        self.assertIn("29\u202fh",review["payload"]["response"][0]["text"]["summary"])
        self.assertEqual(observed.result["critic_review"]["summary"],"The plan fits 29 h of 30 h.")

    def test_model_turn_limit_records_actual_usage_and_charged_budget(self):
        settings = replace(self.settings,max_model_turns=4)
        with local_gateway("critic_approve") as (gateway,client), patch("planforge.agents.create_client",return_value=client):
            observed = asyncio.run(run_observed_plan("Plan",None,False,settings,
                capacity_hours=10,critic_enabled=True,store=self.store))
            self.assertIsNone(gateway.failure)
        data = self.store.export_run(observed.run["run_id"])
        self.assertEqual(observed.result["reason"],"Model-turn budget exhausted")
        self.assertEqual(data["run"]["settings_snapshot"]["max_model_turns"],4)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["model_turns"],sum(gateway.requests.values()))
        self.assertEqual(metrics["model_turns"],4)
        self.assertEqual(metrics["runtime_counters"]["charged_model_turns"],4)
        self.assertEqual(metrics["runtime_counters"]["model_turn_budget"],4)
        self.assertTrue(any(e["kind"]=="limit" for e in data["events"]))

    def test_recovered_reference_echo_is_separate_from_raw_rejection(self):
        observed,data,gateway = self.invoke("critic_echo")
        self.assertEqual(observed.result["status"],"complete",observed.result)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["planner_publications"],1)
        self.assertEqual(metrics["planner_reference_recoveries"],1)
        self.assertEqual(metrics["planner_publication_rejections"],0)
        self.assertEqual(metrics["tool_accepted"],4)
        rejected = [a for a in data["artifacts"] if a["kind"]=="candidate" and a["validation_status"]=="rejected"]
        self.assertEqual(len(rejected),1)
        raw_ref = rejected[0]["payload"]["response"][0]["text"]["candidate_ref"]
        event = next(e for e in data["events"] if e["kind"]=="feedback" and
                     e["payload"].get("stage")=="candidate_publication")
        self.assertEqual(event["status"],"accepted")
        self.assertEqual(event["payload"]["reason_code"],"recovered_reference_echo")
        self.assertNotEqual(raw_ref,event["payload"]["candidate_ref"])
        review = next(a for a in data["artifacts"] if a["kind"]=="review")
        self.assertEqual(event["payload"]["candidate_ref"],review["payload"]["reviewed_candidate_ref"])
        self.assertNotIn(gateway.reference,json.dumps(data))

    def test_failed_publication_structured_reason_and_no_critic_dispatch(self):
        observed,data,gateway = self.invoke("critic_latest_failed")
        self.assertEqual(observed.result["status"],"incomplete",observed.result)
        self.assertEqual(gateway.requests["critic"],0)
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["planner_publications"],0)
        self.assertEqual(metrics["planner_publication_rejections"],1)
        end = next(e for e in data["events"] if e["kind"]=="tool_end" and
                   e["payload"].get("tool_name")=="consult_planner")
        self.assertEqual(end["payload"]["reason_code"],"planner_latest_validation_failed")
        envelope = end["payload"]["result"][0]["text"]
        self.assertFalse(envelope["valid"])
        self.assertNotIn("candidate_ref",envelope)
        self.assertEqual(envelope["error_code"],"planner_latest_validation_failed")
        blocked = next(e for e in data["events"] if e["kind"]=="tool_blocked" and
                       e["payload"].get("tool_name")=="consult_critic")
        self.assertEqual(blocked["payload"]["reason_code"],"missing_published_candidate")


    def test_strict_validation_rejects_extra_fields_and_never_uses_stale_receipt(self):
        for scenario,expected in (("validation_extra_repair","complete"),
                                  ("validation_extra_after_success","incomplete")):
            with self.subTest(scenario=scenario):
                observed,data,_ = self.invoke(scenario,critic=False)
                self.assertEqual(observed.result["status"],expected,observed.result)
                metrics = data["run"]["summary"]["metrics"]
                self.assertEqual(metrics["runtime_counters"]["validation_attempts"],2)
                self.assertEqual(metrics["validation_callbacks"],1)
                self.assertEqual(metrics["tool_argument_rejected"],1)
                refused = [e for e in data["events"] if e["kind"]=="tool_end"
                           and e["payload"]["tool_name"]=="check_candidate"
                           and e["payload"]["reason_code"]=="invalid_tool_arguments"]
                self.assertEqual(len(refused),1)
                self.assertFalse(refused[0]["payload"]["dispatched"])
                self.assertEqual(metrics["planner_publications"],int(expected=="complete"))
                if expected=="complete":
                    self.assertEqual(observed.result["validation"]["capacity_hours"],10)
                    self.assertIn("Unallocated effort reserve: 20.00%",observed.result["markdown"])
                else:
                    self.assertEqual(observed.result["tasks"],[])

    def test_phase01_rejects_invented_architect_source_before_planning(self):
        observed,data,gateway = self.invoke("invented_architecture_source",critic=False)
        self.assertEqual(observed.result["status"],"incomplete")
        self.assertIn("Unobserved knowledge source",observed.result["validation"]["errors"])
        self.assertEqual(gateway.requests["planner"],0)
        self.assertEqual([a["validation_status"] for a in data["artifacts"] if a["kind"]=="architecture"],["rejected"])

    def test_unsafe_delegation_not_dispatched_or_retried(self):
        observed,data,gateway = self.invoke("unsafe_delegation",critic=False)
        self.assertNotEqual(observed.result["status"],"complete")
        self.assertIsNone(observed.recovery_code)
        self.assertEqual(gateway.requests["architect"],0)
        self.assertNotIn("synthetic-key",json.dumps(data))
        self.assertEqual(data["run"]["summary"]["metrics"]["tool_argument_rejected"],1)
