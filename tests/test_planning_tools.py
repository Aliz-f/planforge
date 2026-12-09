"""Pure draft validation and real SDK advisory dispatch, no live provider."""
import asyncio
import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from planforge.config import Settings
from planforge.journal_store import JournalStore
from planforge.observed import run_observed_plan
from planforge.planning_tools import (architecture_coverage, task_schedule,
                                      advisory_arguments_valid, advisory_argument_errors, STATUS_TOOL,
                                      COVERAGE_TOOL, SCHEDULE_TOOL)
from planforge.runtime import RunState
from agent_framework import MiddlewareTermination
from test_orchestration import local_gateway
from test_schemas import sample


class PlanningToolTests(unittest.TestCase):
    def test_coverage_is_draft_relative_and_does_not_mutate(self):
        c = sample()
        old = copy.deepcopy(c)
        result = architecture_coverage(c["requirements"],c["architecture"])
        self.assertTrue(result["valid"])
        self.assertEqual(result["basis"],"supplied_draft_requirements")
        self.assertEqual(result["covered_requirement_ids"],["R1"])
        self.assertEqual(result["unmapped_optional"],["R2"])
        self.assertEqual(c,old)
        self.assertNotIn("candidate_ref",result)
        c["requirements"][1]["priority"] = "must"
        c["architecture"]["components"][0]["requirement_ids"].append("R99")
        result = architecture_coverage(c["requirements"],c["architecture"])
        self.assertFalse(result["valid"])
        self.assertEqual(result["unmapped_mandatory"],["R2"])
        self.assertEqual(result["unknown_reference_ids"],["R99"])

    def test_schedule_within_and_over_capacity(self):
        tasks = sample()["tasks"]
        old = copy.deepcopy(tasks)
        result = task_schedule(tasks,10)
        self.assertTrue(result["valid"])
        self.assertEqual(result["planning_analysis"]["critical_path"],["T1"])
        result = task_schedule(tasks,7)
        self.assertFalse(result["valid"])
        self.assertTrue(result["graph_valid"])
        self.assertEqual(result["planning_analysis"]["remaining_capacity_hours"],-1)
        self.assertEqual(tasks,old)
        tasks[0]["depends_on"] = ["T1"]
        result = task_schedule(tasks,10)
        self.assertFalse(result["graph_valid"])
        self.assertNotIn("planning_analysis",result)

    def test_invalid_args_and_secret_never_echoed(self):
        c = sample()
        self.assertFalse(advisory_arguments_valid(STATUS_TOOL,{"capacity_hours":100}))
        self.assertFalse(advisory_arguments_valid(SCHEDULE_TOOL,{"tasks":c["tasks"],"capacity_hours":100}))
        c["tasks"][0]["estimated_hours"] = True
        self.assertFalse(advisory_arguments_valid(SCHEDULE_TOOL,{"tasks":c["tasks"]}))
        c = sample()
        c["architecture"]["rationale"] = "synthetic-secret"
        result = architecture_coverage(c["requirements"],c["architecture"],secret="synthetic-secret")
        self.assertFalse(result["ok"])
        self.assertNotIn("synthetic-secret",json.dumps(result))
        self.assertFalse(advisory_arguments_valid(COVERAGE_TOOL,{"requirements":c["requirements"],
            "architecture":c["architecture"]},"synthetic-secret"))
        self.assertFalse(task_schedule(sample()["tasks"]*129,10)["ok"])

    def test_budget_counts_invalid_and_refused_calls(self):
        s = RunState(max_tool_calls=4,max_revisions=2,timeout=60)
        self.assertFalse(s.admit(STATUS_TOOL,arguments_valid=False))
        self.assertTrue(s.admit(STATUS_TOOL))
        self.assertFalse(s.admit(STATUS_TOOL))
        self.assertEqual(s.calls,3)
        self.assertEqual(s.advisory_attempts[STATUS_TOOL],2)
        self.assertEqual(s.advisory_status()["advisory_attempts_remaining"][STATUS_TOOL],0)
        self.assertFalse(s.advisory_status()["candidate_available"])
        self.assertEqual(s.validation_attempts,0)
        self.assertTrue(s.admit(COVERAGE_TOOL))
        with self.assertRaises(MiddlewareTermination):
            s.admit(SCHEDULE_TOOL)
        self.assertEqual(s.calls,4)

    def invoke(self, scenario, *, status_calls=1, critic=False, malformed=False, coverage_sequence=()):
        with tempfile.TemporaryDirectory() as folder, local_gateway(scenario) as (gateway,_):
            gateway.advisory = True
            gateway.advisory_status_calls = status_calls
            gateway.advisory_malformed = malformed
            gateway.advisory_coverage_sequence = coverage_sequence
            settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                base_url=gateway.base_url,journal_db_path=Path(folder)/"execution.db")
            store = JournalStore.from_settings(settings)
            result = asyncio.run(run_observed_plan("Plan tasks",None,False,settings,
                capacity_hours=10,critic_enabled=critic,store=store))
            data = store.export_run(result.run["run_id"])
            self.assertIsNone(gateway.failure)
        return result.result,data

    def test_real_sdk_normal_and_critic_advisory_calls(self):
        for scenario,critic in (("success",False),("critic_fixed",True)):
            with self.subTest(critic=critic):
                result,data = self.invoke(scenario,critic=critic)
                self.assertEqual(result["status"],"complete",result)
                calls = [e for e in data["events"] if e["kind"]=="tool_end"]
                for name,owner in ((STATUS_TOOL,"RequirementsEngineer"),
                                   (COVERAGE_TOOL,"SoftwareArchitect"),
                                   (SCHEDULE_TOOL,"ProjectPlanner")):
                    matches = [e for e in calls if e["payload"]["tool_name"]==name]
                    self.assertEqual(len(matches),1)
                    self.assertEqual(matches[0]["actor"],owner)
                    self.assertEqual(matches[0]["status"],"ok")
                    self.assertTrue(matches[0]["payload"]["dispatched"])
                # The actual model-facing envelope must retain both the
                # current-tool scalar and the full application-owned map.
                expected = {STATUS_TOOL:2,COVERAGE_TOOL:2,SCHEDULE_TOOL:2}
                for name in (STATUS_TOOL,COVERAGE_TOOL,SCHEDULE_TOOL):
                    expected[name] -= 1
                    end = next(e for e in calls if e["payload"]["tool_name"]==name)
                    envelope = end["payload"]["result"][0]["text"]
                    self.assertEqual(envelope["advisory_attempts_remaining"],1)
                    self.assertEqual(envelope["advisory_attempts_remaining_by_tool"],expected)
                metrics = data["run"]["summary"]["metrics"]
                self.assertEqual(metrics["runtime_counters"]["advisory_attempts"],
                                 {STATUS_TOOL:1,COVERAGE_TOOL:1,SCHEDULE_TOOL:1})
                self.assertEqual(metrics["validation_callbacks"],1)
                self.assertEqual(metrics["planner_publications"],1)
                if critic:
                    self.assertEqual(result["critic_review"]["verdict"],"approve")

    def test_real_sdk_third_status_attempt_blocked(self):
        result,data = self.invoke("critic_fixed",status_calls=3,critic=True)
        self.assertEqual(result["status"],"complete",result)
        events = [e for e in data["events"] if e["kind"]=="tool_blocked"
                  and e["payload"]["tool_name"]==STATUS_TOOL]
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["payload"]["reason_code"],"advisory_attempt_limit")
        self.assertFalse(events[0]["payload"]["dispatched"])
        notice = events[0]["payload"]["result"][0]["text"]
        self.assertEqual(notice["advisory_attempts_remaining_by_tool"],
                         {STATUS_TOOL:0,COVERAGE_TOOL:2,SCHEDULE_TOOL:2})
        self.assertEqual(notice["advisory_attempts_remaining"],0)
        counters = data["run"]["summary"]["metrics"]["runtime_counters"]
        self.assertEqual(counters["advisory_attempts"][STATUS_TOOL],2)
        self.assertEqual(counters["charged_tool_calls"],9)


    def test_native_malformed_advisory_arguments_are_refused_and_redacted(self):
        result,data = self.invoke("critic_fixed",critic=True,malformed=True)
        self.assertEqual(result["status"],"complete",result)
        events = [e for e in data["events"] if e["kind"]=="tool_blocked"]
        rejected = [e for e in events if e["payload"]["tool_name"] in
                    (STATUS_TOOL,COVERAGE_TOOL,SCHEDULE_TOOL)]
        self.assertEqual(len(rejected),3)
        self.assertTrue(all(not e["payload"]["dispatched"] and
                            e["payload"]["reason_code"]=="invalid_tool_arguments"
                            for e in rejected))
        self.assertNotIn("synthetic-key",json.dumps(data))
        self.assertEqual(data["run"]["summary"]["metrics"]["validation_callbacks"],1)
        self.assertEqual(result["critic_review"]["verdict"],"approve")

    def test_status_advice_cannot_bypass_native_acceptance(self):
        result,data = self.invoke("no_delegation")
        self.assertNotEqual(result["status"],"complete")
        self.assertEqual(result["tasks"],[])
        counters = data["run"]["summary"]["metrics"]
        self.assertEqual(counters["runtime_counters"]["advisory_attempts"],{STATUS_TOOL:1})
        self.assertEqual(counters["validation_callbacks"],0)
        self.assertEqual(counters["planner_publications"],0)


    def test_exact_live_bad_requirement_shapes_have_safe_diagnostics(self):
        c = sample()
        for requirements in ([{"id":"R1","type":"must","private-marker":"secret"}], ["R1"]):
            args = {"requirements":requirements,"architecture":c["architecture"]}
            errors = advisory_argument_errors(COVERAGE_TOOL,args)
            self.assertFalse(advisory_arguments_valid(COVERAGE_TOOL,args))
            self.assertIn("id, description, priority",errors[0])
            self.assertIn("requirements[0]",errors[1])
            self.assertNotIn("private-marker",json.dumps(errors))
        errors = advisory_argument_errors(SCHEDULE_TOOL,{"tasks":[{"id":"T1"}]})
        self.assertIn("estimated_hours",errors[0])
        self.assertIn("tasks[0]",errors[1])

    def test_native_bad_coverage_shape_repaired_within_existing_limit(self):
        result,data = self.invoke("critic_fixed",critic=True,coverage_sequence=["type","valid"])
        self.assertEqual(result["status"],"complete",result)
        events = [e for e in data["events"] if e["kind"] in ("tool_blocked","tool_end")
                  and e["payload"]["tool_name"]==COVERAGE_TOOL]
        self.assertEqual([e["status"] for e in events],["blocked","ok"])
        bad,good = [e["payload"]["result"][0]["text"] for e in events]
        self.assertEqual(bad["error_code"],"invalid_tool_arguments")
        self.assertIn("id, description, priority",bad["errors"][0])
        self.assertEqual(bad["advisory_attempts_remaining"],1)
        self.assertEqual(good["advisory_attempts_remaining"],0)
        self.assertTrue(good["valid"])
        self.assertIn("Do not call this optional tool again",good["next_action"])
        self.assertNotIn("candidate_ref",good)
        self.assertEqual(result["critic_review"]["verdict"],"approve")

    def test_native_exhausted_optional_coverage_does_not_prevent_required_work(self):
        result,data = self.invoke("critic_fixed",critic=True,coverage_sequence=["type","ids","type"])
        self.assertEqual(result["status"],"complete",result)
        events = [e for e in data["events"] if e["kind"]=="tool_blocked"
                  and e["payload"]["tool_name"]==COVERAGE_TOOL]
        notices = [e["payload"]["result"][0]["text"] for e in events]
        self.assertEqual([n["error_code"] for n in notices],
                         ["invalid_tool_arguments","invalid_tool_arguments","advisory_attempt_limit"])
        self.assertEqual([n["advisory_attempts_remaining"] for n in notices],[1,0,0])
        self.assertTrue(all(n["errors"] for n in notices))
        self.assertIn("Do not call this optional tool again",notices[-1]["next_action"])
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["runtime_counters"]["advisory_attempts"][COVERAGE_TOOL],2)
        self.assertEqual(metrics["validation_callbacks"],1)
        self.assertEqual(metrics["planner_publications"],1)
        self.assertEqual(result["critic_review"]["verdict"],"approve")

    def test_native_repeated_capped_advice_still_stops_fail_closed(self):
        result,data = self.invoke("critic_fixed",critic=True,
                                  coverage_sequence=["type","ids","type","type"])
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(result["reason"],"Repeated unsuccessful action without progress")
        self.assertEqual(result["tasks"],[])
        metrics = data["run"]["summary"]["metrics"]
        self.assertEqual(metrics["runtime_counters"]["advisory_attempts"][COVERAGE_TOOL],2)
        self.assertEqual(metrics["runtime_counters"]["charged_tool_calls"],6)
        self.assertEqual(metrics["validation_callbacks"],0)
        self.assertIsNone(metrics["workflow_recovery_code"])
