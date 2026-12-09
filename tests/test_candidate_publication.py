"""Receipt invariants independent of network timing."""
import json
import unittest

from planforge.agents import evaluate_candidate_json
from planforge.runtime import RunState, PlannerInvocation, fingerprint
from test_schemas import sample


class CandidatePublicationTests(unittest.TestCase):
    def setUp(self):
        self.state = RunState(max_tool_calls=16,max_revisions=2,timeout=180,
                              review_context={"capacity_hours":10})
        self.candidate = sample()
        self.state.latest_architecture = self.candidate["architecture"]

    def receipt(self):
        invocation = PlannerInvocation(fingerprint(self.candidate["architecture"]),started=True)
        receipt = invocation.begin_check()
        self.state.active_planner.set(invocation)
        self.state.active_check.set(receipt)
        return invocation,receipt

    def record(self,candidate=None):
        value = json.dumps(self.candidate if candidate is None else candidate)
        return self.state.record_validation(value,evaluate_candidate_json(value,10))

    def test_unbound_callback_cannot_issue_reference(self):
        self.assertIsNone(self.record())
        self.assertEqual(self.state.candidates,{})
        self.assertEqual(self.state.validated,set())
        bad = sample()
        bad["tasks"][0]["requirement_ids"] = []
        self.assertIsNone(self.record(bad))
        self.assertIn("tasks[0].requirement_ids: invalid value",self.state.last_validation_errors)
        self.assertEqual(self.state.successful_checks,0)

    def test_native_return_and_completion_required(self):
        invocation,receipt = self.receipt()
        ref = self.record()
        self.assertIsNotNone(ref)
        # A callback alone is not successful native return.
        receipt.closed = invocation.closed = invocation.completed = True
        self.assertEqual(self.state.planner_selection(invocation,{"publish":True})[2],
                         "planner_latest_validation_failed")
        receipt.returned = True
        invocation.completed = False
        self.assertEqual(self.state.planner_selection(invocation,{"publish":True})[2],
                         "planner_execution_not_completed")
        invocation.completed = True
        self.assertEqual(self.state.planner_selection(invocation,{"publish":True}),
                         (ref,"application_managed",None))
        self.assertIsNone(self.state.resolve_candidate(ref)) # not published by middleware

    def test_closed_or_duplicate_callback_cannot_issue_another_reference(self):
        invocation,receipt = self.receipt()
        ref = self.record()
        self.assertIsNotNone(ref)
        self.assertIsNone(self.record())
        receipt.closed = True
        self.assertIsNone(self.record())
        invocation.closed = True
        self.assertIsNone(self.record())
        self.assertEqual(set(self.state.candidates),{ref})

    def test_overlap_or_changed_architecture_blocks_publication(self):
        invocation,receipt = self.receipt()
        ref = self.record()
        receipt.returned = True
        other = invocation.begin_check()
        self.assertTrue(invocation.overlapping)
        receipt.closed = other.closed = invocation.closed = invocation.completed = True
        self.assertEqual(self.state.planner_selection(invocation,{"candidate_ref":ref})[2],
                         "planner_validation_overlap")
        invocation.overlapping = False
        self.state.latest_architecture = {**self.candidate["architecture"],"rationale":"Changed"}
        self.assertEqual(self.state.planner_selection(invocation,{"candidate_ref":ref})[2],
                         "planner_architecture_changed")
