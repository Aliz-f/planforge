import copy
import unittest
from planforge.revision_quality import estimate_revision_errors
from test_schemas import sample


class RevisionQualityTests(unittest.TestCase):
    def test_unchanged_or_increased_estimate_allowed(self):
        old = sample()
        new = copy.deepcopy(old)
        self.assertEqual(estimate_revision_errors(old, new), [])
        new["tasks"][0]["estimated_hours"] += 1
        self.assertEqual(estimate_revision_errors(old, new), [])

    def test_decrease_requires_fresh_task_specific_justification(self):
        old = sample()
        new = copy.deepcopy(old)
        new["tasks"][0]["estimated_hours"] -= 1
        self.assertEqual(len(estimate_revision_errors(old, new)), 1)
        new["decisions"].append("Estimate revision T99: simpler approach")
        self.assertEqual(len(estimate_revision_errors(old, new)), 1)
        new["decisions"].append("Estimate revision T1: reusable local fixture replaces manual setup")
        self.assertEqual(estimate_revision_errors(old, new), [])
        old["decisions"] = new["decisions"][:]
        self.assertEqual(len(estimate_revision_errors(old, new)), 1)
        self.assertEqual(estimate_revision_errors(None, new), [])
