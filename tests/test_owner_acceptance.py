"""Negative regression checks for the owner acceptance verifier, never live evidence."""
import unittest
from copy import deepcopy

from scripts.web5_owner_acceptance import AcceptanceError, check_journal, verify_additive


class OwnerAcceptanceTests(unittest.TestCase):
    def test_journal_rejects_missing_or_mixed_terminal_evidence(self):
        journal = {"run": {"run_id": "r", "project_id": "p", "state": "completed",
                           "outcome": "complete", "capture_mode": "detailed", "journal_status": "complete"},
                   "events": [{"seq": 1, "run_id": "r", "kind": "run_end"}]}
        check_journal(journal, "r", "p")
        for changed in ({"seq": 2}, {"run_id": "other"}, {"kind": "feedback"}):
            bad = deepcopy(journal)
            bad["events"][0].update(changed)
            with self.assertRaises(AcceptanceError):
                check_journal(bad, "r", "p")

    def test_additive_snapshot_requires_exact_old_revision_and_new_coverage(self):
        first = {"id": "p", "revision": 1, "requirements": [{"id": "R1", "description": "First"}],
                 "architecture": {"pattern": "monolith", "stack": ["Python"]},
                 "decisions": ["Local only"], "tasks": [{"requirement_ids": ["R1"]}]}
        second = deepcopy(first)
        second["revision"] = 2
        second["requirements"].append({"id": "R2", "description": "Search"})
        second["tasks"].append({"requirement_ids": ["R2"]})
        verify_additive(first, deepcopy(first), second)
        bad = deepcopy(second)
        bad["tasks"].pop()
        with self.assertRaises(AcceptanceError):
            verify_additive(first, first, bad)
        historical = deepcopy(first)
        historical["decisions"].append("Changed")
        with self.assertRaises(AcceptanceError):
            verify_additive(first, historical, second)
