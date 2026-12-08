import contextlib
import io
import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from planforge.config import Settings
from scripts.provider_diagnostics import error_summary, raw_probe

class ProviderDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings.from_env({"LEHMUS_API_KEY":"synthetic-secret"})

    def test_error_summary_never_prints_payload(self):
        class FakeError(Exception):
            status_code = 400
            body = {"error":{"param":"tools","message":"Unsupported tool schema synthetic-secret"}}
        try:
            try:
                raise FakeError("Bearer synthetic-secret")
            except FakeError as exc:
                raise RuntimeError("request failed") from exc
        except RuntimeError as exc:
            result = error_summary(exc,"synthetic-secret")
        self.assertIn("HTTP=400",result)
        self.assertIn("parameters=tools",result)
        self.assertIn("unsupported parameter or operation",result)
        self.assertNotIn("synthetic-secret",result)
        self.assertNotIn("Bearer",result)

    def test_raw_responses_round_trip(self):
        requests = []
        def post(settings,path,payload,timeout):
            self.assertEqual(path,"/responses")
            requests.append(payload)
            if len(requests)==1:
                return {"output":[{"type":"function_call","name":"get_test_token","arguments":json.dumps({"label":"probe"}),"call_id":"c1"}]}
            result = payload["input"][-1]
            self.assertEqual(result["type"],"function_call_output")
            self.assertEqual(result["call_id"],"c1")
            return {"output":[{"type":"message","content":[{"type":"output_text","text":result["output"]}]}]}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertTrue(raw_probe(self.settings,post=post))
        self.assertIn("PASS: raw tool result round-trip",output.getvalue())
        self.assertNotIn("VERIFY-",output.getvalue())
        self.assertEqual(len(requests),2)

    def test_raw_chat_round_trip(self):
        requests = []
        def post(settings,path,payload,timeout):
            self.assertEqual(path,"/chat/completions")
            requests.append(payload)
            if len(requests)==1:
                return {"choices":[{"message":{"content":None,"tool_calls":[{"id":"c1","type":"function","function":{"name":"get_test_token","arguments":json.dumps({"label":"probe"})}}]}}]}
            result = payload["messages"][-1]
            self.assertEqual(result["role"],"tool")
            self.assertEqual(result["tool_call_id"],"c1")
            return {"choices":[{"message":{"content":result["content"]}}]}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(raw_probe(replace(self.settings,api_mode="chat_completions"),post=post))
        self.assertEqual(len(requests),2)

    def test_raw_rejects_missing_call(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertFalse(raw_probe(self.settings,post=lambda *args: {"output":[]}))
        self.assertIn("FAIL: raw tool selection",out.getvalue())

    def test_raw_rejects_missing_token(self):
        replies = iter([{"output":[{"type":"function_call","name":"get_test_token","arguments":"{\"label\":\"probe\"}","call_id":"c1"}]}, {"output":[{"type":"message","content":[{"type":"output_text","text":"I succeeded"}]}]}])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertFalse(raw_probe(self.settings,post=lambda *args: next(replies)))
        self.assertIn("FAIL: raw tool result round-trip",out.getvalue())
