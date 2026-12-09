"""Interactive clarification tests with actual SDK dispatch to synthetic HTTP.

No university credentials or live provider are used. The existing one-shot suite
continues to cover the unchanged default route.
"""
import asyncio
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from planforge.agents import ARCHITECT_TOOL, PLANNER_TOOL, VALIDATION_TOOL
from planforge.clarification import MAX_ROUNDS, validate_history, valid_notice
from planforge.cli import main
from planforge.config import Settings
from planforge.orchestration import run_plan
from test_orchestration import local_gateway


QUESTION = "Should the app use SQLite or PostgreSQL?"
ANSWER = "SQLite for local development."
REQUEST = "Plan a task manager."


class ClarificationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                                journal_db_path=Path(folder.name)/"execution.db")

    def test_notice_shape_and_bounds(self):
        good = {"reason":"Missing database choice.", "next_action":"Answer.", "questions":[QUESTION]}
        self.assertTrue(valid_notice(good))
        for bad in ([], "", ["", QUESTION], ["x"*301], ["A","a"], ["a","b","c","d"],
                    ["\x1b[31mquestion"], [17], ["line\nbreak"]):
            self.assertFalse(valid_notice({**good, "questions":bad}),bad)
        self.assertFalse(valid_notice({**good,"status":"complete"}))

    def test_history_shape_and_bounds(self):
        pair = {"question":QUESTION,"answer":ANSWER}
        self.assertTrue(validate_history([]))
        self.assertTrue(validate_history([[pair]]))
        for bad in ("not a history", [pair], [[]], [[pair,pair]], [[pair]]*3,
                    [[{**pair,"answer":"x"*1001}]], [[{**pair,"answer":""}]],
                    [[{**pair,"status":"complete"}]], [[{**pair,"question":"line\nbreak"}]]):
            self.assertFalse(validate_history(bad),bad)

    def invoke(self, scenario, history=None, capacity=10):
        with local_gateway(scenario) as (gateway,client):
            with patch("planforge.agents.create_client",return_value=client):
                result = asyncio.run(run_plan(REQUEST,None,False,self.settings,
                    capacity_hours=capacity,clarification_history=history))
            self.assertIsNone(gateway.failure)
        return result,gateway

    def cli(self, scenario, answers, extra=()):
        with local_gateway(scenario) as (gateway,client):
            output,error = io.StringIO(),io.StringIO()
            with patch("planforge.cli.load_settings",return_value=self.settings), \
                 patch("planforge.agents.create_client",return_value=client), \
                 patch("sys.stdin",io.StringIO(answers)), \
                 contextlib.redirect_stdout(output),contextlib.redirect_stderr(error):
                code = main(["--interactive","--request",REQUEST,"--capacity-hours","10",
                             "--format","json",*extra])
            self.assertIsNone(gateway.failure)
        return code,json.loads(output.getvalue()),error.getvalue(),gateway

    def test_native_question_turn_without_specialists(self):
        result,gateway = self.invoke("questions_always",[])
        self.assertEqual(result["status"],"incomplete",result)
        self.assertFalse(result["validation"]["valid"])
        self.assertEqual(result["clarification_questions"],[QUESTION])
        self.assertEqual(result["clarification_rounds"],0)
        self.assertEqual(gateway.requests,{"supervisor":1})
        self.assertIn("## Clarification questions",result["markdown"])
        self.assertTrue(all(e["agent"]=="RequirementsEngineer" for e in result["trace"]))

    def test_interactive_native_cli_resumes_with_answers(self):
        code,result,stderr,gateway = self.cli("clarification",ANSWER+"\n")
        self.assertEqual(code,0,result)
        self.assertEqual(result["status"],"complete",result)
        self.assertTrue(result["validation"]["valid"])
        self.assertEqual(result["clarification_rounds"],1)
        self.assertEqual(result["clarification_questions"],[])
        self.assertEqual(gateway.requests,{"supervisor":4,"architect":1,"planner":2})
        self.assertIn(QUESTION,stderr)
        self.assertIn(ANSWER,json.dumps(gateway.supervisor_messages[1]))
        self.assertIn(REQUEST,json.dumps(gateway.supervisor_messages[1]))
        self.assertNotIn(ANSWER,json.dumps(result["trace"]))
        self.assertIn("Execution trace covers this planning turn only",result["markdown"])
        self.assertEqual([e["tool_name"] for e in result["trace"] if e["event"]=="tool_start"],
                         [ARCHITECT_TOOL,PLANNER_TOOL,VALIDATION_TOOL])

    def test_already_clear_request_has_no_extra_model_turn(self):
        result,gateway = self.invoke("success",[])
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["clarification_rounds"],0)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})

    def test_normal_path_does_not_enable_interactive_prompt(self):
        result,gateway = self.invoke("success")
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        self.assertNotIn("Interactive clarification rounds remaining",json.dumps(gateway.supervisor_messages))
        self.assertNotIn("Interactive requirements clarification (opt-in)",json.dumps(gateway.supervisor_messages))

    def test_noninteractive_questions_do_not_trigger_followup(self):
        result,gateway = self.invoke("questions_always")
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(result["clarification_questions"],[])
        self.assertEqual(gateway.requests,{"supervisor":1})

    def test_malformed_and_late_question_not_accepted(self):
        for scenario in ("questions_invalid","questions_late"):
            with self.subTest(scenario=scenario):
                result,_ = self.invoke(scenario,[])
                self.assertEqual(result["status"],"incomplete")
                self.assertEqual(result["clarification_questions"],[])
                self.assertIn("Invalid or late clarification notice",result["reason"])

    def test_question_with_configured_key_rejected(self):
        result,_ = self.invoke("questions_sensitive",[])
        self.assertEqual(result["status"],"error")
        self.assertNotIn("synthetic-key",json.dumps(result))
        self.assertEqual(result["clarification_questions"],[])

    def test_cli_blank_eof_oversized_or_secret_answer_stops(self):
        for answer in ("", "\n", "x"*1001+"\n", "synthetic-key\n", "\x1b[31m\n"):
            with self.subTest(answer_type=len(answer)):
                code,result,stderr,gateway = self.cli("questions_always",answer)
                self.assertEqual(code,2)
                self.assertEqual(gateway.requests,{"supervisor":1})
                self.assertEqual(result["clarification_questions"],[QUESTION])
                self.assertNotIn("synthetic-key",stderr)
                self.assertNotIn("synthetic-key",json.dumps(result))

    def test_cli_round_cap(self):
        code,result,_,gateway = self.cli("questions_always",ANSWER+"\n"+ANSWER+"\n")
        self.assertEqual(code,2)
        self.assertEqual(gateway.requests,{"supervisor":MAX_ROUNDS+1})
        self.assertEqual(result["clarification_rounds"],MAX_ROUNDS)
        self.assertEqual(result["clarification_questions"],[])
        self.assertIn("Clarification round limit reached",result["reason"])

    def test_ordinary_failure_not_retried(self):
        code,result,stderr,gateway = self.cli("notice",ANSWER+"\n")
        self.assertEqual(code,2)
        self.assertEqual(result["clarification_questions"],[])
        self.assertEqual(gateway.requests,{"supervisor":1})
        self.assertNotIn("Your answer",stderr)

    def test_preflight_invalid_history_and_capacity_do_not_call_provider(self):
        histories = (
            [[{"question":QUESTION,"answer":"synthetic-key"}]],
            [[{"question":QUESTION,"answer":"x"*1001}]],
            [[{"question":QUESTION,"answer":"ok","extra":1}]],
            [[{"question":QUESTION,"answer":"ok"}]]*3,
        )
        with patch("planforge.orchestration.build_agents") as build:
            for history in histories:
                result = asyncio.run(run_plan(REQUEST,None,False,self.settings,
                    capacity_hours=10,clarification_history=history))
                self.assertEqual(result["status"],"incomplete")
                self.assertEqual(result["trace"],[])
                self.assertNotIn("synthetic-key",json.dumps(result))
            result = asyncio.run(run_plan(REQUEST,None,False,self.settings,
                clarification_history=[]))
            self.assertEqual(result["status"],"incomplete")
            build.assert_not_called()

    def test_combined_input_bound(self):
        settings = replace(self.settings,max_input_chars=256)
        with patch("planforge.orchestration.build_agents") as build:
            result = asyncio.run(run_plan(REQUEST,None,False,settings,capacity_hours=10,
                clarification_history=[[{"question":QUESTION,"answer":"x"*250}]]))
            self.assertEqual(result["status"],"incomplete")
            self.assertIn("input limit",result["reason"])
            build.assert_not_called()
