"""Risk register rules, scope grounding and trust boundary tests."""
import copy
import json
import unittest

from planforge.orchestration import _result
from planforge.risks import analyze_risks
from planforge.schemas import validate_candidate
from test_schemas import sample


def ids(risks):
    return {r["id"]:r for r in risks}


def app_candidate():
    candidate = sample()
    candidate["requirements"][0]["description"] = "User authentication and task CRUD"
    candidate["tasks"][0]["title"] = "Implement user login and CRUD"
    candidate["tasks"][0]["acceptance_criteria"] = ["Login works", "Create and retrieve task"]
    candidate["architecture"]["components"][0]["name"] = "SQLite database and API"
    return candidate


class RiskTests(unittest.TestCase):
    def test_baseline_deterministic_and_nonmutating(self):
        c = sample()
        before = copy.deepcopy(c)
        risks = analyze_risks(c,10)
        self.assertEqual(risks,analyze_risks(c,10))
        self.assertEqual(c,before)
        self.assertEqual(set(ids(risks)),{"RISK-ESTIMATE","RISK-QUALITY","RISK-SCOPE"})
        for risk in risks:
            self.assertEqual(risk["task_ids"],["T1"])
            self.assertEqual(risk["requirement_ids"],["R1"])
            self.assertIn(risk["likelihood"],("low","medium","high"))
            self.assertIn(risk["impact"],("low","medium","high"))
            self.assertTrue(risk["assumption"])
            self.assertTrue(risk["evidence"])
            self.assertTrue(risk["mitigation"])

    def test_capacity_tight_and_headroom(self):
        c = sample()
        for capacity,expected in [(8,"high"),(8.5,"high"),(10,"medium")]:
            with self.subTest(capacity=capacity):
                risk = ids(analyze_risks(c,capacity))["RISK-ESTIMATE"]
                self.assertEqual(risk["likelihood"],expected)
                self.assertEqual(risk["impact"],expected)

    def test_critical_dependencies_grounded(self):
        c = sample()
        second = copy.deepcopy(c["tasks"][0])
        second.update({"id":"T2","estimated_hours":1,"depends_on":["T1"]})
        c["tasks"].append(second)
        risk = ids(analyze_risks(c,10))["RISK-DEPENDENCY"]
        self.assertEqual(risk["task_ids"],["T1","T2"])
        self.assertIn("2 zero-slack tasks",risk["evidence"])
        self.assertIn("9 h",risk["evidence"])

    def test_auth_and_data_risks(self):
        risks = ids(analyze_risks(app_candidate(),10))
        for rid in ("RISK-ACCESS","RISK-OWNERSHIP","RISK-DATA"):
            self.assertIn(rid,risks)
            self.assertEqual(risks[rid]["task_ids"],["T1"])
            self.assertEqual(risks[rid]["requirement_ids"],["R1"])
            self.assertEqual(risks[rid]["impact"],"high")

    def test_explicit_ownership_criteria_suppress_missing_marker(self):
        c = app_candidate()
        c["tasks"][0]["acceptance_criteria"].append("Test cross-user isolation and object-level authorization.")
        risks = ids(analyze_risks(c,10))
        self.assertNotIn("RISK-OWNERSHIP",risks)
        self.assertIn("RISK-ACCESS",risks)

    def test_rejected_alternatives_and_deferred_requirements_not_scanned(self):
        c = sample()
        c["requirements"][1]["description"] = "Integrate Stripe payments and email notifications"
        c["architecture"]["alternatives"][0]["advantages"] = "Authentication via external API"
        c["architecture"]["components"].append({"id":"C2","name":"Database",
            "responsibility":"Persistence for deferred payment feature","requirement_ids":["R2"]})
        c["architecture"]["stack"].append("Stripe")
        risks = ids(analyze_risks(c,10))
        self.assertNotIn("RISK-INTEGRATION",risks)
        self.assertNotIn("RISK-ACCESS",risks)
        self.assertNotIn("RISK-DATA",risks)
        self.assertIn("RISK-SCOPE",risks)
        self.assertTrue(all("R2" not in r["requirement_ids"] for r in risks.values()))

    def test_scheduled_external_integration_has_actual_references(self):
        c = app_candidate()
        c["requirements"][1]["description"] = "Send email notifications"
        c["architecture"]["components"][0]["requirement_ids"].append("R2")
        c["tasks"].append({"id":"T2","title":"Configure SMTP email","estimated_hours":1,
                           "priority":"should","depends_on":["T1"],"requirement_ids":["R2"],
                           "acceptance_criteria":["Sandbox email is sent"]})
        c["deferred_requirements"] = []
        risk = ids(analyze_risks(c,10))["RISK-INTEGRATION"]
        self.assertEqual(risk["task_ids"],["T2"])
        self.assertEqual(risk["requirement_ids"],["R2"])
        self.assertNotIn("RISK-SCOPE",ids(analyze_risks(c,10)))

    def test_testing_evidence_is_proposal_not_results(self):
        c = sample()
        c["tasks"][0]["title"] = "Implement and test tasks"
        risk = ids(analyze_risks(c,10))["RISK-QUALITY"]
        self.assertIn("no execution results exist",risk["evidence"])
        self.assertIn("not measured test results",risk["assumption"])

    def test_invalid_candidate_rejected(self):
        c = sample()
        c["tasks"][0]["depends_on"] = ["unknown"]
        with self.assertRaises(ValueError):
            analyze_risks(c,10)
        with self.assertRaises(ValueError):
            analyze_risks(sample(),7)

    def test_rule_output_does_not_copy_raw_descriptions(self):
        c = sample()
        c["tasks"][0]["title"] = "external API <script> private-marker"
        risks = analyze_risks(c,10)
        self.assertIn("RISK-INTEGRATION",ids(risks))
        self.assertNotIn("private-marker",json.dumps(risks))
        self.assertNotIn("<script>",json.dumps(risks))

    def test_result_rendering_and_scope_unchanged(self):
        c = app_candidate()
        result = _result("complete",10,"Passed","Review",candidate=c,
                         validation=validate_candidate(c,10))
        self.assertEqual(result["risk_register"],analyze_risks(c,10))
        self.assertEqual(result["tasks"],c["tasks"])
        self.assertIn("## Risk register and mitigation",result["markdown"])
        self.assertIn("Related scheduled requirements: R1",result["markdown"])
        self.assertIn("not measured probabilities",result["markdown"])
        self.assertIn("not new scheduled work",result["markdown"])
        self.assertEqual(result["trace"],[])

    def test_incomplete_plan_has_no_risk_claim(self):
        result = _result("incomplete",10,"Missing evidence","Retry")
        self.assertEqual(result["risk_register"],[])
        self.assertNotIn("## Risk register and mitigation",result["markdown"])

    def test_model_cannot_supply_trusted_risk_register(self):
        c = sample()
        c["risk_register"] = []
        self.assertFalse(validate_candidate(c,10)["valid"])
