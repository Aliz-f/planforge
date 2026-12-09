"""CLI and renderer tests; real native SDK uses synthetic loopback gateway only."""
import asyncio
import contextlib
import io
import json
import os
import stat
from pathlib import Path
from dataclasses import replace
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import ANY, AsyncMock, patch

from planforge.cli import main, SAMPLE_REQUEST
from planforge.config import Settings
from planforge.orchestration import _result, run_plan
from planforge.journal_store import JournalStore
from planforge.rendering import render_markdown
from test_schemas import sample
from test_orchestration import local_gateway


class CliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                                journal_db_path=Path(folder.name)/"execution.db")
        self.result = _result("complete", 10, "Passed", "Review estimates",
                              candidate=sample(), validation={
                                  "valid":True,"total_hours":8,"capacity_hours":10,"errors":[]})

    def call(self, args, result=None):
        output, error = io.StringIO(), io.StringIO()
        with patch("planforge.cli.load_settings",return_value=self.settings), \
             patch("planforge.cli.run_plan",new=AsyncMock(return_value=result or self.result)) as run, \
             contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            code = main(args)
        return code, output.getvalue(), error.getvalue(), run

    def test_sample_invokes_shared_run(self):
        code, output, error, run = self.call(["--sample"])
        run.assert_awaited_once_with(SAMPLE_REQUEST,None,False,self.settings,capacity_hours=30,run_context=ANY)
        self.assertEqual(code,0)
        self.assertEqual(output,self.result["markdown"])
        self.assertIn("Journal run:",error)

    def test_custom_capacity_and_json(self):
        code, output, _, run = self.call(["--request","plan app","--capacity-hours","12.5","--format","json"])
        run.assert_awaited_once_with("plan app",None,False,self.settings,capacity_hours=12.5,run_context=ANY)
        self.assertEqual(code,0)
        self.assertEqual(json.loads(output),self.result)

    def test_sample_capacity_override(self):
        _,_,_,run = self.call(["--sample","--capacity-hours","5"])
        run.assert_awaited_once_with(SAMPLE_REQUEST,None,False,self.settings,capacity_hours=5,run_context=ANY)

    def test_status_exit_codes(self):
        for status, expected in (("incomplete",2),("infeasible",2),("error",1)):
            with self.subTest(status=status):
                result = _result(status,None,"No plan","Clarify")
                code,output,_,run = self.call(["--request","plan app"],result)
                run.assert_awaited_once_with("plan app",None,False,self.settings,capacity_hours=None,run_context=ANY)
                self.assertEqual(code,expected)
                self.assertIn(status.upper(),output)
                self.assertNotIn("## Development tasks",output)

    def test_exports_exact_stdout_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            for fmt,ext in (("markdown","md"),("json","json")):
                path = Path(folder)/("result."+ext)
                args = ["--sample","--format",fmt,"--output",str(path)]
                code,output,_,_ = self.call(args)
                self.assertEqual(code,0)
                self.assertEqual(path.read_text(encoding="utf-8"),output)
                code,_,_,run = self.call(args)
                self.assertEqual(code,2)
                run.assert_not_called()
                self.assertEqual(path.read_text(encoding="utf-8"),output)

    def test_exports_are_owner_only_under_permissive_umask(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_umask = os.umask(0)
            try:
                code,_,_,_ = self.call(["--sample","--output",str(root/"plan.md")])
                self.assertEqual(code,0)
                run_id = JournalStore.from_settings(self.settings).list_runs()[0]["run_id"]
                code,_,_,run = self.call(["--journal-show",run_id,"--output",str(root/"journal.json")])
                self.assertEqual(code,0)
                run.assert_not_called()
                for path in (root/"plan.md",root/"journal.json"):
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode),0o600)
            finally:
                os.umask(old_umask)

    def test_invalid_export_preflight(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dangling = root/"link.md"
            dangling.symlink_to(root/"absent.md")
            for path in (root/".env",root/"missing"/"result.md",dangling):
                code,_,error,run = self.call(["--sample","--output",str(path)])
                self.assertEqual(code,2)
                self.assertIn("new output file",error)
                run.assert_not_called()
            self.assertFalse((root/"absent.md").exists())

    def test_configuration_error_sanitized(self):
        output,error = io.StringIO(),io.StringIO()
        with patch("planforge.cli.load_settings",side_effect=ValueError("private synthetic-key")), \
             contextlib.redirect_stdout(output),contextlib.redirect_stderr(error):
            code = main(["--sample"])
        self.assertEqual(code,1)
        self.assertEqual(output.getvalue(),"")
        self.assertNotIn("synthetic-key",error.getvalue())

    def test_keyboard_interrupt(self):
        with patch("planforge.cli.load_settings",side_effect=KeyboardInterrupt), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--sample"]),130)

    def test_parser_help_and_invalid_arguments(self):
        for argv,expected in ((["--help"],0),([],2),(["--sample","--request","x"],2),
                              (["--sample","--capacity-hours","not-number"],2)):
            with self.subTest(argv=argv), contextlib.redirect_stdout(io.StringIO()), \
                 contextlib.redirect_stderr(io.StringIO()), \
                 patch("planforge.cli.load_settings") as settings:
                with self.assertRaises(SystemExit) as exc:
                    main(argv)
                self.assertEqual(exc.exception.code,expected)
                settings.assert_not_called()

    def test_real_preflight_no_provider(self):
        output = io.StringIO()
        with patch("planforge.cli.load_settings",return_value=self.settings), \
             patch("planforge.orchestration.build_agents") as build, \
             contextlib.redirect_stdout(output):
            code = main(["--request","Build a task manager","--format","json"])
        build.assert_not_called()
        result = json.loads(output.getvalue())
        self.assertEqual(code,2)
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(result["trace"],[])

    def test_cli_native_synthetic_end_to_end(self):
        output = io.StringIO()
        with local_gateway("success") as (gateway,client), \
             patch("planforge.cli.load_settings",return_value=self.settings), \
             patch("planforge.agents.create_client",return_value=client), \
             contextlib.redirect_stdout(output):
            code = main(["--sample","--format","json"])
        result = json.loads(output.getvalue())
        self.assertEqual(code,0,result)
        self.assertEqual(result["status"],"complete")
        self.assertEqual(gateway.requests,{"supervisor":3,"architect":1,"planner":2})
        self.assertIn("consult\\_architect",result["markdown"])
        self.assertIn("check\\_candidate",result["markdown"])
        self.assertIn("## Development tasks",result["markdown"])
        self.assertIn("## Risk register and mitigation",result["markdown"])
        self.assertTrue(result["risk_register"])

    def test_renderer_deterministic_and_complete(self):
        self.assertEqual(render_markdown(self.result),self.result["markdown"])
        for section in ("Requirements","Assumptions","Architecture","Development tasks",
                        "Deferred requirements","Decisions","Validation","Observed execution trace"):
            self.assertIn("## "+section,self.result["markdown"])
        self.assertIn("8 h",self.result["markdown"])
        self.assertIn("No retrieved knowledge sources",self.result["markdown"])
        self.assertIn("No agent or tool events observed",self.result["markdown"])

    def test_renderer_treats_model_text_as_plain(self):
        candidate = sample()
        candidate["requirements"][0]["description"] = "Unsafe <script> **bold**\n# Heading \x1b[31m | pipe"
        result = _result("complete",10,"Passed","Review",candidate=candidate,
                         validation={"valid":True,"total_hours":8,"capacity_hours":10,"errors":[]})
        text = result["markdown"]
        self.assertNotIn("<script>",text)
        self.assertNotIn("**bold**",text)
        self.assertNotIn("\n# Heading",text)
        self.assertNotIn("\x1b",text)
        self.assertIn("\\| pipe",text)

    def test_renderer_never_labels_failure_valid(self):
        result = _result("incomplete",10,"Missing evidence","Retry",
                         validation={"valid":True,"total_hours":8,"capacity_hours":10,"errors":[]})
        self.assertIn("NOT PASSED",result["markdown"])
        self.assertNotIn("## Development tasks",result["markdown"])

    def test_decoded_credential_is_never_exposed(self):
        # The raw response contains an escaped character in the configured key.
        response = SimpleNamespace(text='{"reason":"synthetic\\u002dkey","next_action":"Retry"}')
        bundle = SimpleNamespace(supervisor=SimpleNamespace(run=AsyncMock(return_value=response)))
        with patch("planforge.orchestration.build_agents",return_value=bundle):
            result = asyncio.run(run_plan("Plan app",None,False,self.settings,capacity_hours=10))
        self.assertEqual(result["status"],"error")
        self.assertNotIn("synthetic-key",json.dumps(result))
        self.assertNotIn("synthetic\\-key",result["markdown"])

    def test_credential_with_json_punctuation_cannot_escape_final_notice(self):
        secret = 'fixture"secret'
        settings = replace(self.settings,api_key=secret)
        response = SimpleNamespace(text=json.dumps({"reason":secret,"next_action":"Retry"}))
        bundle = SimpleNamespace(supervisor=SimpleNamespace(run=AsyncMock(return_value=response)))
        with patch("planforge.orchestration.build_agents",return_value=bundle):
            result = asyncio.run(run_plan("Plan app",None,False,settings,capacity_hours=10))
        self.assertEqual(result["status"],"error")
        self.assertNotIn(secret,result["reason"])
        self.assertNotIn(secret,result["markdown"])
        self.assertNotIn(json.dumps(secret)[1:-1],json.dumps(result))

    def test_hours_display_preserves_precision(self):
        result = _result("incomplete",1.000001,"No plan","Retry",
                         validation={"valid":False,"total_hours":1.000002,
                                     "capacity_hours":1.000001,"errors":["Too much effort"]})
        self.assertIn("1.000001 h",result["markdown"])
        self.assertIn("1.000002 h",result["markdown"])

    def test_critic_option_invokes_shared_run(self):
        _,_,_,run = self.call(["--sample","--critic"])
        run.assert_awaited_once_with(SAMPLE_REQUEST,None,False,self.settings,capacity_hours=30,critic_enabled=True,run_context=ANY)

    def test_critic_native_cli(self):
        output = io.StringIO()
        with local_gateway("critic_approve") as (gateway,client), \
             patch("planforge.cli.load_settings",return_value=self.settings), \
             patch("planforge.agents.create_client",return_value=client), \
             contextlib.redirect_stdout(output):
            code = main(["--sample","--critic","--format","json","--capacity-hours","10"])
        result = json.loads(output.getvalue())
        self.assertEqual(code,0,result)
        self.assertEqual(result["critic_review"]["verdict"],"approve")
        self.assertEqual(gateway.requests["critic"],1)

    def test_explicit_cli_retry_requires_new_input_and_links_session(self):
        code,_,_,_ = self.call(["--sample"],result=_result("incomplete",30,"Not finished","Retry"))
        self.assertEqual(code,2)
        store = JournalStore.from_settings(self.settings)
        old = store.list_runs()[0]
        code,_,_,run = self.call(["--sample","--retry-run",old["run_id"]])
        self.assertEqual(code,0)
        run.assert_awaited_once()
        new = next(row for row in store.list_runs() if row["run_id"]!=old["run_id"])
        self.assertEqual(new["parent_run_id"],old["run_id"])
        self.assertNotEqual(new["session_id"],old["session_id"])
        self.assertEqual(new["attempt"],1)
        code,_,_,run = self.call(["--journal-list","--retry-run",old["run_id"]])
        self.assertEqual(code,2)
        run.assert_not_called()


    def test_native_cli_automatic_recovery_reports_both_ids(self):
        output,error = io.StringIO(),io.StringIO()
        with local_gateway("critic_fixed") as (gateway,_):
            gateway.faults = {1:(503,{},{}),2:(503,{},{})}
            settings = replace(self.settings,base_url=gateway.base_url,auto_retry_run=True)
            with patch("planforge.cli.load_settings",return_value=settings), \
                 contextlib.redirect_stdout(output),contextlib.redirect_stderr(error):
                code = main(["--sample","--critic","--format","json","--capacity-hours","10"])
            self.assertEqual(gateway.wire_requests,10)
            self.assertIsNone(gateway.failure)
        self.assertEqual(code,0)
        self.assertEqual(json.loads(output.getvalue())["critic_review"]["verdict"],"approve")
        rows = JournalStore.from_settings(settings).list_runs()
        self.assertEqual(len(rows),2)
        for row in rows:
            self.assertIn(row["run_id"],error.getvalue())
        self.assertIn("Automatic recovery completed in linked run",error.getvalue())
