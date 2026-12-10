"""Deterministic UI projections, no provider or browser dependencies."""
import csv
import io
import unittest

from planforge.ui.presentation import plan_stats, recent_stats, task_csv, span_timing, number
from test_schemas import sample


class PresentationTests(unittest.TestCase):
    def test_effort_coverage_and_missing_capacity(self):
        plan=sample()
        stats=plan_stats(plan)
        self.assertEqual(stats["effort"],sum(t["estimated_hours"] for t in plan["tasks"]))
        self.assertEqual(stats["must_mapped"],stats["must"])
        self.assertIsNone(stats["remaining"])
        plan["capacity_hours"]=10
        self.assertEqual(plan_stats(plan)["remaining"],10-stats["effort"])
        self.assertEqual(plan_stats({"tasks":[],"requirements":[]})["mapped"],0)

    def test_spreadsheet_formula_neutralization(self):
        task=sample()["tasks"][0]
        task["title"]="=SUM(1,2)"
        task["acceptance_criteria"]=["  @unsafe"]
        rows=list(csv.DictReader(io.StringIO(task_csv([task]))))
        self.assertEqual(rows[0]["title"],"'=SUM(1,2)")
        self.assertEqual(rows[0]["acceptance_criteria"],"'  @unsafe")
        self.assertEqual(rows[0]["estimated_hours"],str(task["estimated_hours"]))

    def test_observed_timing_only_matches_real_intervals(self):
        def event(seq,kind,span,time,status="ok"):
            return {"seq":seq,"kind":kind,"span_id":span,"elapsed_ms":time,"actor":"agent","status":status}
        rows=span_timing([event(1,"agent_start","a",10),
                          event(2,"tool_requested","b",20),
                          event(3,"tool_blocked","b",30,"blocked"),
                          event(4,"agent_end","a",100),
                          event(5,"tool_requested","c",120),
                          event(6,"tool_end","orphan",130)])
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["Status"],"blocked")
        self.assertEqual(rows[1]["End"],.1)
        self.assertEqual(rows[1]["Start"],.01)

    def test_counts_and_format(self):
        self.assertEqual(recent_stats([{"state":"completed"},{"state":"incomplete"},{"state":"completed"}]),
                         [{"State":"completed","Runs":2},{"State":"incomplete","Runs":1}])
        self.assertEqual(number(None),"Unavailable")
        self.assertEqual(number(float("nan")),"Unavailable")
        self.assertEqual(number(12," h"),"12 h")
