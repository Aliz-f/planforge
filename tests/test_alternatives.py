"""Architecture comparison contracts and output tests (no external provider)."""
import copy
import unittest

from planforge.schemas import validate_architecture, validate_candidate
from planforge.orchestration import _result
from test_schemas import sample


class AlternativeTests(unittest.TestCase):
    def test_valid_comparison_is_pure(self):
        candidate = sample()
        before = copy.deepcopy(candidate)
        self.assertEqual(validate_architecture(candidate["architecture"]),[])
        self.assertTrue(validate_candidate(candidate,10)["valid"])
        self.assertEqual(candidate,before)

    def test_missing_or_wrong_count(self):
        for alternatives in (None, {}, [], sample()["architecture"]["alternatives"][:1],
                             sample()["architecture"]["alternatives"]*2):
            with self.subTest(alternatives=alternatives):
                candidate = sample()
                candidate["architecture"]["alternatives"] = alternatives
                self.assertIn("architecture.alternatives: invalid value",
                              validate_candidate(candidate,10)["errors"])
        candidate = sample()
        del candidate["architecture"]["alternatives"]
        self.assertIn("architecture: missing or unexpected fields",
                      validate_candidate(candidate,10)["errors"])

    def test_third_alternative_allowed(self):
        candidate = sample()
        candidate["architecture"]["alternatives"].append({
            "pattern":"desktop application", "advantages":"No server required",
            "disadvantages":"Requires local installation",
            "reason_not_selected":"Web access preferred",
        })
        self.assertTrue(validate_candidate(candidate,10)["valid"])

    def test_fields_strict_and_bounded(self):
        for field in ("pattern","advantages","disadvantages","reason_not_selected"):
            for value in (None, "", " ", 12, [], "x"*4001):
                with self.subTest(field=field,value_type=type(value).__name__):
                    candidate = sample()
                    candidate["architecture"]["alternatives"][0][field] = value
                    self.assertIn(f"architecture.alternatives[0].{field}: invalid value",
                                  validate_candidate(candidate,10)["errors"])
        candidate = sample()
        candidate["architecture"]["alternatives"][0]["estimated_hours"] = 100
        self.assertIn("architecture.alternatives[0]: missing or unexpected fields",
                      validate_candidate(candidate,10)["errors"])

    def test_patterns_distinct_ignoring_case_and_space(self):
        for pattern in ("  MODULAR   MONOLITH ", " SERVERLESS "):
            candidate = sample()
            candidate["architecture"]["alternatives"][0]["pattern"] = pattern
            self.assertIn("Architecture comparison patterns must be distinct",
                          validate_candidate(candidate,10)["errors"])

    def test_invalid_component_still_rejected(self):
        candidate = sample()
        candidate["architecture"]["components"][0]["requirement_ids"] = []
        self.assertIn("architecture.components[0].requirement_ids: invalid value",
                      validate_candidate(candidate,10)["errors"])

    def test_markdown_identifies_selected_and_rejected_options(self):
        candidate = sample()
        result = _result("complete",10,"Passed","Review",candidate=candidate,
                         validation=validate_candidate(candidate,10))
        markdown = result["markdown"]
        self.assertIn("**Selected pattern:** modular monolith",markdown)
        self.assertIn("microservices — not selected",markdown)
        self.assertIn("serverless — not selected",markdown)
        self.assertIn("Advantages: Independent deployment",markdown)
        self.assertIn("Disadvantages: Network and operational overhead",markdown)
        self.assertIn("Reason not selected: Unnecessary for one local user",markdown)
        self.assertIn("not measured benchmarks",markdown)

    def test_untrusted_comparison_markdown_escaped(self):
        candidate = sample()
        candidate["architecture"]["alternatives"][0]["advantages"] = "<script> **x**\n# Heading \x1b[31m"
        result = _result("complete",10,"Passed","Review",candidate=candidate,
                         validation=validate_candidate(candidate,10))
        markdown = result["markdown"]
        self.assertNotIn("<script>",markdown)
        self.assertNotIn("**x**",markdown)
        self.assertNotIn("\n# Heading",markdown)
        self.assertNotIn("\x1b",markdown)

    def test_failure_does_not_render_comparison(self):
        result = _result("incomplete",10,"No accepted candidate","Retry")
        self.assertIsNone(result["architecture"])
        self.assertNotIn("### Architecture comparison",result["markdown"])
