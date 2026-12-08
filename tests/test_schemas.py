import copy
import json
import unittest

from planforge.schemas import CandidateError, decode_candidate, validate_candidate, MAX_CANDIDATE_CHARS

def sample():
    return {
        "requirements":[{"id":"R1","description":"Manage tasks","priority":"must"},
                        {"id":"R2","description":"Send reminders","priority":"should"}],
        "assumptions":["One local user"],
        "architecture":{"pattern":"modular monolith",
                        "components":[{"id":"C1","name":"Task service","responsibility":"Manage tasks",
                                       "requirement_ids":["R1"]}],
                        "stack":["Python","SQLite"],"rationale":"Small local application",
                        "tradeoffs":["Single process"],"source_ids":[],
                        "alternatives":[
                            {"pattern":"microservices","advantages":"Independent deployment",
                             "disadvantages":"Network and operational overhead",
                             "reason_not_selected":"Unnecessary for one local user"},
                            {"pattern":"serverless","advantages":"Managed scaling",
                             "disadvantages":"Cloud dependency and integration overhead",
                             "reason_not_selected":"Local deployment is preferred"}]},
        "tasks":[{"id":"T1","title":"Implement tasks","estimated_hours":8,
                  "priority":"must","depends_on":[],"requirement_ids":["R1"],
                  "acceptance_criteria":["Create and retrieve task"]}],
        "deferred_requirements":[{"requirement_id":"R2","reason":"Outside initial capacity"}],
        "decisions":["Keep deployment local"]
    }

class SchemaTests(unittest.TestCase):
    def test_complete_candidate(self):
        candidate = sample()
        before = copy.deepcopy(candidate)
        self.assertEqual(validate_candidate(candidate,10),
                         {"valid":True,"total_hours":8.0,"capacity_hours":10,"errors":[]})
        self.assertEqual(candidate,before)
        self.assertEqual(decode_candidate(json.dumps(candidate)),candidate)

    def test_missing_or_untrusted_capacity(self):
        for capacity in (None,True,0,-1,"10",float("inf"),10**1000):
            with self.subTest(capacity=type(capacity).__name__):
                self.assertFalse(validate_candidate(sample(),capacity)["valid"])

    def test_no_model_trusted_fields(self):
        for field in ("status","validation","trace","markdown","project_id"):
            candidate = sample()
            candidate[field] = "forged"
            self.assertFalse(validate_candidate(candidate,10)["valid"])

    def test_required_fields_and_wrong_types(self):
        candidate = sample()
        del candidate["tasks"][0]["acceptance_criteria"]
        self.assertFalse(validate_candidate(candidate,10)["valid"])
        candidate = sample()
        candidate["requirements"][0]["priority"] = []
        self.assertFalse(validate_candidate(candidate,10)["valid"])
        candidate = sample()
        candidate["architecture"] = None
        self.assertFalse(validate_candidate(candidate,10)["valid"])

    def test_missing_coverage(self):
        candidate = sample()
        candidate["deferred_requirements"] = []
        self.assertIn("Requirement missing from tasks or explicit deferrals",
                      validate_candidate(candidate,10)["errors"])

    def test_must_cannot_defer(self):
        candidate = sample()
        candidate["requirements"][1]["priority"] = "must"
        self.assertIn("Must requirement cannot be deferred in a complete plan",
                      validate_candidate(candidate,10)["errors"])

    def test_duplicate_ids(self):
        for field in ("requirements","tasks","deferred_requirements"):
            candidate = sample()
            candidate[field].append(copy.deepcopy(candidate[field][0]))
            self.assertFalse(validate_candidate(candidate,10)["valid"])
        candidate = sample()
        candidate["architecture"]["components"] *= 2
        self.assertIn("Duplicate component ID",validate_candidate(candidate,10)["errors"])

    def test_unknown_reference(self):
        candidate = sample()
        candidate["tasks"][0]["requirement_ids"] = ["R99"]
        self.assertIn("Unknown requirement reference",validate_candidate(candidate,10)["errors"])

    def test_scheduled_and_deferred(self):
        candidate = sample()
        candidate["tasks"][0]["requirement_ids"].append("R2")
        self.assertIn("Requirement is both scheduled and deferred",validate_candidate(candidate,10)["errors"])

    def test_architecture_mapping(self):
        candidate = sample()
        candidate["architecture"]["components"][0]["requirement_ids"] = ["R2"]
        self.assertIn("Scheduled requirement missing from architecture",validate_candidate(candidate,10)["errors"])

    def test_capacity_and_dependency_validation(self):
        self.assertIn("Estimated effort exceeds capacity",validate_candidate(sample(),7)["errors"])
        candidate = sample()
        candidate["tasks"][0]["depends_on"] = ["T1"]
        self.assertIn("Dependency cycle detected",validate_candidate(candidate,10)["errors"])
        candidate["tasks"][0]["depends_on"] = ["synthetic-secret"]
        result = validate_candidate(candidate,10)
        self.assertIn("Unknown dependency",result["errors"])
        self.assertNotIn("synthetic-secret",str(result))

    def test_source_provenance(self):
        candidate = sample()
        candidate["architecture"]["source_ids"] = ["doc:1"]
        self.assertIn("Unobserved knowledge source",validate_candidate(candidate,10)["errors"])
        self.assertTrue(validate_candidate(candidate,10,known_source_ids=frozenset({"doc:1"}))["valid"])

    def test_strict_json(self):
        for text in ('{"x":1,"x":2}', '{"x":NaN}', '[1]', 'not json',
                     '```json\n{}\n```', " "*MAX_CANDIDATE_CHARS+"{}"):
            with self.subTest(text=text[:30]), self.assertRaises(CandidateError):
                decode_candidate(text)

    def test_bounds(self):
        candidate = sample()
        candidate["requirements"][0]["id"] = "../unsafe"
        self.assertFalse(validate_candidate(candidate,10)["valid"])
        candidate = sample()
        candidate["assumptions"] = ["x"]*129
        self.assertFalse(validate_candidate(candidate,10)["valid"])
        candidate = sample()
        candidate["architecture"]["rationale"] = "x"*4001
        self.assertFalse(validate_candidate(candidate,10)["valid"])

    def test_mandatory_architecture_coverage_even_when_not_scheduled(self):
        candidate = sample()
        candidate["requirements"][1]["priority"] = "must"
        candidate["deferred_requirements"] = []
        errors = validate_candidate(candidate,10)["errors"]
        self.assertIn("Mandatory requirement missing from architecture",errors)
        self.assertIn("Requirement missing from tasks or explicit deferrals",errors)
