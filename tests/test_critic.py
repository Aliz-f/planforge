"""Independent native Critic review and exact final-candidate evidence."""
import asyncio
import copy
import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from agent_framework import Agent

from planforge.agents import ARCHITECT_TOOL, PLANNER_TOOL, VALIDATION_TOOL, CRITIC_TOOL, CRITIC, build_agents
from planforge.config import Settings
from planforge.critic import normalize_review_text, validate_review, review_errors
from planforge.orchestration import run_plan
from test_orchestration import local_gateway
from test_schemas import sample


def review():
    return {"verdict":"approve","summary":"No material gap found.","findings":[]}


def finding():
    return {"severity":"major","issue":"Missing test","recommendation":"Test rejection",
            "task_ids":["T1"],"requirement_ids":["R1"]}


class CriticTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"})

    def run_review(self, scenario, **overrides):
        settings = replace(self.settings, **overrides)
        with local_gateway(scenario) as (gateway,client), patch("planforge.agents.create_client",return_value=client):
            result = asyncio.run(run_plan("Build a task manager",None,False,settings,
                                          capacity_hours=10,critic_enabled=True))
            self.assertIsNone(gateway.failure)
        return result,gateway

    def test_contract_approve_and_revision(self):
        c = sample()
        self.assertTrue(validate_review(review(),c))
        r = review()
        r["findings"] = [finding()]
        self.assertFalse(validate_review(r,c))
        r["verdict"] = "revise"
        self.assertTrue(validate_review(r,c))
        r["findings"] = []
        self.assertFalse(validate_review(r,c))
        r["verdict"] = "approve"
        r["findings"] = [{**finding(),"severity":"minor"}]
        self.assertTrue(validate_review(r,c))

    def test_contract_rejects_malformed_and_unknown_refs(self):
        c = sample()
        for value in (None, [], {}, {**review(),"extra":True},
                      {**review(),"summary":"x"*1201},
                      {**review(),"summary":"line\nbreak"},
                      {**review(),"verdict":"maybe"},
                      {**review(),"findings":[{**finding(),"severity":"minor","task_ids":["T99"]}]},
                      {**review(),"findings":[{**finding(),"severity":"minor","requirement_ids":["R1","R1"]}]},
                      {**review(),"findings":[{**finding(),"severity":"minor","issue":""}]},
                      {**review(),"findings":[{**finding(),"severity":"minor"}]*6}):
            with self.subTest(value=value):
                self.assertFalse(validate_review(value,c))
        self.assertFalse(validate_review({**review(),"summary":"synthetic-key"},c,"synthetic-key"))

    def test_opt_in_four_native_agents_no_critic_tools(self):
        with local_gateway("critic_approve") as (_,client):
            default = build_agents(self.settings,capacity_hours=10,client=client)
            bundle = build_agents(self.settings,capacity_hours=10,client=client,critic_enabled=True)
        self.assertIsNone(default.critic)
        self.assertEqual([t.name for t in default.supervisor.default_options["tools"]],[ARCHITECT_TOOL,PLANNER_TOOL,"get_run_status"])
        agents = (bundle.supervisor,bundle.architect,bundle.planner,bundle.critic)
        self.assertTrue(all(isinstance(a,Agent) for a in agents))
        self.assertEqual(len({id(a) for a in agents}),4)
        self.assertEqual(bundle.critic.name,CRITIC)
        self.assertFalse(bundle.critic.default_options.get("tools"))
        self.assertEqual([t.name for t in bundle.supervisor.default_options["tools"]],
                         [ARCHITECT_TOOL,PLANNER_TOOL,"get_run_status",CRITIC_TOOL])

    def test_native_approval_and_exact_wire_candidate(self):
        result,gateway = self.run_review("critic_approve")
        self.assertEqual(result["status"],"complete",result)
        self.assertTrue(result["critic_requested"])
        self.assertEqual(result["critic_review"]["verdict"],"approve")
        self.assertEqual(gateway.requests,{"supervisor":4,"architect":1,"planner":2,"critic":1})
        self.assertEqual(gateway.critic_tool_names,[set()])
        context = next(m["content"] for m in gateway.critic_messages[0]
                       if "Application-supplied exact candidate and review context" in str(m.get("content")))
        data = json.loads(context.split("\n",1)[1])
        self.assertEqual(data["candidate"],gateway.candidate)
        self.assertEqual(data["request"],"Build a task manager")
        self.assertEqual(data["capacity_hours"],10)
        self.assertEqual(data["risk_register"],result["risk_register"])
        self.assertEqual(data["planning_analysis"],result["planning_analysis"])
        self.assertIn("## Independent Critic review",result["markdown"])
        self.assertEqual([e["tool_name"] for e in result["trace"] if e["event"]=="tool_start"],
                         [ARCHITECT_TOOL,PLANNER_TOOL,VALIDATION_TOOL,CRITIC_TOOL])
        self.assertNotIn(gateway.reference,json.dumps(result))

    def test_premature_completion_recovers_with_native_review(self):
        result,gateway = self.run_review("critic_recover",max_tool_calls=4,max_revisions=0)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["critic_review"]["verdict"],"approve")
        self.assertEqual(gateway.requests,{"supervisor":5,"architect":1,"planner":2,"critic":1})
        self.assertIn("premature final selection",json.dumps(gateway.supervisor_messages[3]))
        self.assertIn(gateway.reference,json.dumps(gateway.supervisor_messages[3]))
        handoffs = [json.loads(v) for v in gateway.tool_results if isinstance(v,str) and '"review_required": true' in v]
        self.assertTrue(handoffs)
        self.assertEqual(handoffs[0]["candidate_ref"],gateway.reference)
        self.assertEqual([e["tool_name"] for e in result["trace"] if e["event"]=="tool_start"],
                         [ARCHITECT_TOOL,PLANNER_TOOL,VALIDATION_TOOL,CRITIC_TOOL])
        self.assertNotIn(gateway.reference,json.dumps(result))

    def test_premature_completion_recovery_is_bounded_and_fail_closed(self):
        result,gateway = self.run_review("critic_skip")
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(gateway.requests["supervisor"],4)
        self.assertEqual(gateway.requests["critic"],0)
        self.assertIsNone(result["critic_review"])
        result,gateway = self.run_review("critic_recover",max_tool_calls=3)
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(gateway.requests["supervisor"],3)
        self.assertEqual(gateway.requests["critic"],0)
        result,gateway = self.run_review("critic_recover_forged")
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(gateway.requests["supervisor"],3)
        self.assertEqual(gateway.requests["critic"],0)

    def test_review_diagnostics_are_specific_and_do_not_echo_values(self):
        c = sample()
        bad = {**review(), "findings":[{**finding(),"severity":"minor",
                                      "task_ids":["private-unknown-marker"]}]}
        errors = review_errors(bad,c)
        self.assertIn("critic.findings[0].task_ids", errors[0])
        self.assertNotIn("private-unknown-marker",json.dumps(errors))
        self.assertEqual(review_errors({**review(),"private-extra-marker":True},c),
                         ["critic: expected exactly verdict, summary and findings"])
        self.assertEqual(review_errors({**review(),"summary":"synthetic-key"},c,"synthetic-key"),
                         ["critic: unsafe credential content"])

    def test_native_rejected_review_recovers_with_safe_feedback(self):
        result,gateway = self.run_review("critic_format_repair",max_revisions=2)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["critic_review"]["verdict"],"approve")
        self.assertEqual(gateway.requests["critic"],3)
        envelopes = [json.loads(v) for v in gateway.tool_results if isinstance(v,str)
                     and '"critic_attempts_remaining"' in v]
        failed = [e for e in envelopes if e.get("valid") is False]
        self.assertEqual(sorted({e["critic_attempts_remaining"] for e in failed}),[1,2])
        self.assertTrue(all("tool_calls_remaining" in e for e in failed))
        self.assertIn("expected one strict JSON object",json.dumps(gateway.critic_messages[1]))
        self.assertIn("critic.findings[0].task_ids",json.dumps(gateway.critic_messages[2]))
        self.assertNotIn("Review budget exhausted",json.dumps(gateway.critic_messages[2]))
        self.assertNotIn("private-unknown-marker",json.dumps(gateway.critic_messages[2]))
        self.assertNotIn("private-format-marker",json.dumps(gateway.supervisor_messages))
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==CRITIC_TOOL and e["event"]=="tool_end"],
                         ["error","error","ok"])

    def test_rejected_review_at_cap_reports_zero_and_stays_incomplete(self):
        result,gateway = self.run_review("critic_bad",max_revisions=0)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIsNone(result["critic_review"])
        envelopes = [json.loads(v) for v in gateway.tool_results if isinstance(v,str)
                     and '"critic_attempts_remaining"' in v]
        self.assertTrue(envelopes)
        self.assertTrue(all(e["critic_attempts_remaining"] == 0 for e in envelopes))
        self.assertIn("critic.findings[0].task_ids",json.dumps(result["validation"]["errors"]))

    def test_native_revision_revalidates_and_reviews_exact_new_candidate(self):
        result,gateway = self.run_review("critic_revise")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":6,"architect":1,"planner":4,"critic":2})
        self.assertEqual(result["critic_review"]["verdict"],"approve")
        self.assertIn("Unauthorized access rejected",result["tasks"][0]["acceptance_criteria"])
        self.assertIn("Application-supplied prior validated candidate",json.dumps(gateway.planner_messages[2]))
        self.assertIn("Access checks not explicit",json.dumps(gateway.planner_messages[2]))
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==CRITIC_TOOL and e["event"]=="tool_end"],["ok","ok"])

    def test_unreviewed_or_major_candidate_cannot_complete(self):
        for scenario in ("critic_skip","critic_major","critic_changed"):
            with self.subTest(scenario=scenario):
                result,_ = self.run_review(scenario)
                self.assertEqual(result["status"],"incomplete",result)
                self.assertTrue(result["critic_requested"])
                self.assertIsNone(result["critic_review"])
                self.assertIn("Final candidate lacks an approving native Critic review",result["validation"]["errors"])
                self.assertEqual(result["tasks"],[])

    def test_revision_cannot_downgrade_reviewed_requirements(self):
        result,_ = self.run_review("critic_downgrade")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertIn("Critic revision changed previously reviewed requirements",result["validation"]["errors"])

    def test_malformed_and_credential_review_rejected(self):
        for scenario in ("critic_bad","critic_secret"):
            result,gateway = self.run_review(scenario)
            self.assertEqual(result["status"],"incomplete",result)
            self.assertIsNone(result["critic_review"])
            self.assertNotIn("synthetic-key",json.dumps(result))
            self.assertNotIn("synthetic-key",json.dumps(gateway.supervisor_messages))
            self.assertIn("consult_critic returned no accepted specialist artifact",result["validation"]["errors"])

    def test_premature_critic_interception_preserves_attempt_budget(self):
        result,gateway = self.run_review("critic_first",max_revisions=0,max_tool_calls=5)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["critic"],1)
        self.assertEqual([e["status"] for e in result["trace"] if e["tool_name"]==CRITIC_TOOL and e["event"]=="tool_end"],["error","ok"])

    def test_critic_cap_and_aggregate_budget(self):
        result,gateway = self.run_review("critic_cap",max_revisions=0)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(gateway.requests["critic"],1)
        self.assertEqual(result["reason"],"Specialist revision limit exhausted")
        result,gateway = self.run_review("critic_approve",max_tool_calls=3)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(gateway.requests["critic"],0)
        self.assertEqual(result["reason"],"Tool-call budget exhausted")

    def test_critic_receives_reduced_scope(self):
        result,gateway = self.run_review("critic_scope")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["scope_optimization"]["removed_task_ids"],["T2"])
        context = next(m["content"] for m in gateway.critic_messages[0]
                       if "Application-supplied exact candidate" in str(m.get("content")))
        data = json.loads(context.split("\n",1)[1])
        self.assertEqual([t["id"] for t in data["candidate"]["tasks"]],["T1"])
        self.assertEqual(data["candidate"]["deferred_requirements"],result["deferred_requirements"])

    def test_horizontal_space_normalization_is_narrow_and_nonmutating(self):
        raw = {**review(),"summary":"29\u202fh of 30\u00a0h",
               "findings":[{**finding(),"severity":"minor","issue":"One\u202fgap",
                            "recommendation":"Test\u00a0rejection"}]}
        canonical = normalize_review_text(raw)
        self.assertEqual(canonical["summary"],"29 h of 30 h")
        self.assertEqual(canonical["findings"][0]["issue"],"One gap")
        self.assertEqual(canonical["findings"][0]["recommendation"],"Test rejection")
        self.assertTrue(validate_review(canonical,sample()))
        self.assertIn("\u202f",raw["summary"])
        for bad in ("a\nb","a\tb","a\u200bb","a\u202eb","\u202f"*2,"x"*1201):
            self.assertFalse(validate_review(normalize_review_text({**review(),"summary":bad}),sample()))
        self.assertFalse(validate_review(normalize_review_text({**review(),"verdict":"approve\u202f"}),sample()))
        self.assertFalse(validate_review(normalize_review_text({**review(),"findings":[
            {**finding(),"severity":"minor","task_ids":["T1\u202f"]}]}),sample()))
        self.assertFalse(validate_review(normalize_review_text({**review(),"summary":"synthetic-key"}),
                                         sample(),"synthetic-key"))

    def test_native_malformed_delegation_does_not_spend_specialist_attempt(self):
        for scenario in ("critic_argument_recovery","critic_argument_missing","critic_argument_type"):
            with self.subTest(scenario=scenario):
                result,gateway = self.run_review(scenario,max_revisions=0,max_tool_calls=6)
                self.assertEqual(result["status"],"complete",result)
                self.assertEqual(gateway.requests["architect"],1)
                self.assertEqual(gateway.requests["critic"],1)
                self.assertEqual(result["critic_review"]["summary"],"The plan fits 29 h of 30 h.")
                notices = [json.loads(v) for v in gateway.tool_results if isinstance(v,str)
                           and '"invalid_tool_arguments"' in v]
                self.assertTrue(notices)
                self.assertTrue(all(v["specialist_attempts_remaining"]==1 for v in notices))
                self.assertTrue(all(v["expected_arguments"]=={"task":"string"} for v in notices))

    def test_malformed_delegation_still_charges_aggregate_budget(self):
        result,gateway = self.run_review("critic_argument_recovery",max_revisions=0,max_tool_calls=5)
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(gateway.requests["critic"],0)
        self.assertEqual(result["reason"],"Tool-call budget exhausted")

    def test_fixed_signal_and_live_wrong_echo_recovery(self):
        for scenario in ("critic_fixed","critic_echo"):
            with self.subTest(scenario=scenario):
                result,gateway = self.run_review(scenario,max_revisions=0,max_tool_calls=4)
                self.assertEqual(result["status"],"complete",result)
                self.assertEqual(result["tasks"],gateway.candidate["tasks"])
                self.assertEqual(result["critic_review"]["verdict"],"approve")
                self.assertEqual(gateway.requests,{"supervisor":4,"architect":1,"planner":2,"critic":1})
                self.assertNotIn("CAND-"+"f"*24,json.dumps(gateway.supervisor_messages))
                envelopes = [json.loads(v) for v in gateway.tool_results if isinstance(v,str)
                             and '"publication_mode"' in v]
                self.assertTrue(envelopes)
                self.assertEqual(envelopes[0]["publication_mode"],
                                 "application_managed" if scenario=="critic_fixed" else "recovered_reference_echo")
                self.assertEqual(envelopes[0]["candidate_ref"],gateway.reference)

    def test_publication_rejects_stale_ambiguous_failed_and_blocked_outputs(self):
        cases = {"critic_ambiguous":"planner_candidate_ambiguous",
                 "critic_latest_failed":"planner_latest_validation_failed",
                 "critic_stale_ref":"planner_reference_invalid_or_stale",
                 "critic_declined":"planner_declined_publication",
                 "critic_no_validation":"planner_validation_missing",
                 "critic_malformed_echo":"planner_reference_invalid_or_stale"}
        for scenario,code in cases.items():
            with self.subTest(scenario=scenario):
                result,gateway = self.run_review(scenario)
                self.assertEqual(result["status"],"incomplete",result)
                self.assertEqual(gateway.requests["critic"],0)
                self.assertIsNone(result["critic_review"])
                notices = [json.loads(v) for v in gateway.tool_results if isinstance(v,str)
                           and '"planner_attempts_remaining"' in v]
                self.assertTrue(any(v.get("error_code")==code and v["valid"] is False
                                    and "candidate_ref" not in v and "validation_attempts_remaining" in v
                                    for v in notices),notices)
                self.assertIn(code,result["validation"]["errors"])

    def test_exact_latest_reference_and_identical_duplicate_validation(self):
        for scenario in ("critic_multi_exact","critic_duplicate_same"):
            with self.subTest(scenario=scenario):
                result,gateway = self.run_review(scenario)
                self.assertEqual(result["status"],"complete",result)
                self.assertEqual(gateway.requests["planner"],3)
                self.assertEqual(gateway.requests["critic"],1)
                self.assertEqual(result["critic_review"]["verdict"],"approve")
                if scenario=="critic_multi_exact":
                    self.assertIn("Second distinct candidate",result["tasks"][0]["acceptance_criteria"])

    def test_recovered_echo_preserves_scope_optimization(self):
        result,gateway = self.run_review("critic_echo_scope",max_revisions=0,max_tool_calls=4)
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["scope_optimization"]["removed_task_ids"],["T2"])
        self.assertEqual([t["id"] for t in result["tasks"]],["T1"])
        context = next(m["content"] for m in gateway.critic_messages[0]
                       if "Application-supplied exact candidate" in str(m.get("content")))
        self.assertEqual(json.loads(context.split("\n",1)[1])["candidate"]["tasks"],result["tasks"])

    def test_fixed_final_signal_requires_actual_approval_and_rejects_unknown_supervisor_ref(self):
        for scenario in ("critic_echo_bad_review","critic_echo_skip","critic_forged_supervisor"):
            with self.subTest(scenario=scenario):
                result,gateway = self.run_review(scenario,max_tool_calls=4 if scenario!="critic_echo_skip" else 3)
                self.assertEqual(result["status"],"incomplete",result)
                self.assertIsNone(result["critic_review"])
                self.assertEqual(result["tasks"],[])
        result,gateway = self.run_review("critic_fixed_recover")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["critic"],1)


    def test_original_request_is_supplied_to_both_native_specialists(self):
        result,gateway = self.run_review("critic_approve")
        self.assertEqual(result["status"],"complete")
        for messages in (gateway.architect_messages[0],gateway.planner_messages[0]):
            original = next(m["content"] for m in messages if
                            "Application-supplied original project context" in str(m.get("content")))
            data = json.loads(original.split("\n",1)[1])
            self.assertEqual(data["request"],"Build a task manager")
            self.assertEqual(data["capacity_hours"],10)
            self.assertEqual(data["clarification_history"],[])

    def test_old_approved_candidate_cannot_be_selected_after_new_publication(self):
        result,gateway = self.run_review("critic_stale_approved")
        self.assertEqual(result["status"],"incomplete",result)
        self.assertEqual(gateway.requests["critic"],1)
        self.assertEqual(len(gateway.received_refs),2)
        self.assertIn("Final candidate is not the latest accepted planner artifact",result["validation"]["errors"])
        self.assertEqual(result["tasks"],[])

    def test_unsafe_architecture_never_forwarded_to_supervisor(self):
        result,gateway = self.run_review("unsafe_architecture")
        self.assertNotEqual(result["status"],"complete")
        self.assertNotIn("synthetic-key",json.dumps(gateway.supervisor_messages))
        self.assertNotIn("synthetic-key",json.dumps(result))
        self.assertIn("architecture: unsafe credential content",result["validation"]["errors"])
