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

    def test_roadmap_groups_use_real_schedule_and_keep_missing_tasks(self):
        from planforge.planning_analysis import analyze_schedule
        from planforge.ui.roadmap import roadmap_groups
        tasks=sample()["tasks"]
        tasks.append({**tasks[0],"id":"T2","title":"Verify tasks","estimated_hours":2,"depends_on":["T1"]})
        analysis=analyze_schedule(tasks,10)
        groups=roadmap_groups(tasks,analysis)
        self.assertEqual({t["id"] for _,group in groups for t,_ in group},{t["id"] for t in tasks})
        self.assertEqual([start for start,_ in groups],sorted({s["earliest_start_hours"] for s in analysis["task_schedule"]}))
        self.assertEqual(roadmap_groups(tasks,None)[0][0],None)
        self.assertEqual(len(roadmap_groups(tasks,None)[0][1]),len(tasks))
        partial={**analysis,"task_schedule":analysis["task_schedule"][:1]}
        self.assertEqual(roadmap_groups(tasks,partial)[-1][0],None)

    def test_agent_role_status_never_invents_execution_or_review(self):
        from planforge.ui.journey import role_states
        def event(kind,actor,span,seq,status):
            return {"kind":kind,"actor":actor,"span_id":span,"seq":seq,"status":status,"payload":{}}
        events=[event("agent_start","RequirementsEngineer","a",1,"started"),
                event("agent_start","SoftwareArchitect","b",2,"started"),
                event("agent_end","SoftwareArchitect","b",3,"ok")]
        rows=role_states(events,critic=False)
        self.assertEqual([r["status"] for r in rows],["In progress","Returned","Not observed","Not requested"])
        self.assertEqual(role_states(events,terminal=True,critic=True)[0]["status"],"End not retained")
        self.assertEqual(role_states(events,terminal=True,critic=True)[3]["status"],"Not observed")
