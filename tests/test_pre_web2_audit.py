"""Cross-layer regressions for the pre-React consistency audit."""
import unittest

from planforge.schemas import CandidateError, decode_candidate, validate_candidate
from planforge.mcp_contract import parse_json
from planforge.inspection import JournalView
from test_schemas import sample


class PreWeb2AuditTests(unittest.TestCase):
    def test_model_and_mcp_json_reject_nonfinite_and_nonunicode(self):
        for text in ('{"x":1e999}', '{"x":"\\ud800"}', '{"x":1,"x":2}'):
            with self.subTest(text=text):
                with self.assertRaises(CandidateError):
                    decode_candidate(text)
                with self.assertRaises(ValueError):
                    parse_json(text)
        self.assertEqual(decode_candidate('{"x":"valid Unicode: ä"}'), {"x":"valid Unicode: ä"})
        candidate = sample()
        candidate["requirements"][0]["description"] = chr(0xd800)
        self.assertFalse(validate_candidate(candidate,10)["valid"])

    def test_journal_view_rejects_missing_sequence(self):
        view = JournalView("exact")
        page = {"run":{"run_id":"exact"}, "control":None,
                "events":[{"run_id":"exact","seq":2}], "artifacts":[],
                "cursor":2,"more":False}
        with self.assertRaises(ValueError):
            view.append(page)
        self.assertEqual(view.cursor,0)
        self.assertEqual(view.events,[])
