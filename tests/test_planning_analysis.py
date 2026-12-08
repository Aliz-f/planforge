"""Deterministic critical-path and capacity selection regressions."""
import copy
import unittest

from planforge.planning_analysis import analyze_schedule, fit_scope
from planforge.schemas import validate_candidate
from test_schemas import sample


def task(tid, hours, deps, reqs, priority="must"):
    return {"id":tid,"title":tid,"estimated_hours":hours,"depends_on":deps,
            "requirement_ids":reqs,"priority":priority,"acceptance_criteria":["Works"]}


def optional_candidate():
    candidate = sample()
    candidate["architecture"]["components"][0]["requirement_ids"].append("R2")
    candidate["tasks"].append(task("T2",4,["T1"],["R2"],"should"))
    candidate["deferred_requirements"] = []
    return candidate


class PlanningAnalysisTests(unittest.TestCase):
    def test_actual_live_dependency_example(self):
        # Durations/dependencies from corrected user-run 01.6.2 sample.
        tasks = [task("T1",3,[],["R1"]),task("T2",5,["T1"],["R1"]),
                 task("T3",3,["T1"],["R1"]),task("T4",7,["T1","T3"],["R1"]),
                 task("T5",4,["T2","T4"],["R1"]),task("T6",4,["T4"],["R2"],"could"),
                 task("T7",2,["T5","T6"],["R1"],"should")]
        analysis = analyze_schedule(tasks,30)
        self.assertEqual(analysis["total_effort_hours"],28)
        self.assertEqual(analysis["remaining_capacity_hours"],2)
        self.assertEqual(analysis["ideal_parallel_hours"],19)
        self.assertEqual(analysis["critical_path"],["T1","T3","T4","T5","T7"])
        self.assertEqual(analysis["critical_path_count"],2)
        self.assertEqual(set(analysis["critical_task_ids"]),{"T1","T3","T4","T5","T6","T7"})
        rows = {r["task_id"]:r for r in analysis["task_schedule"]}
        self.assertEqual(rows["T2"]["slack_hours"],5)
        self.assertFalse(rows["T2"]["critical"])
        self.assertEqual(rows["T7"]["earliest_start_hours"],17)
        self.assertEqual(analysis["parallel_start_groups"],[
            {"start_hours":3,"task_ids":["T2","T3"]},
            {"start_hours":13,"task_ids":["T5","T6"]},
        ])
        self.assertEqual(analysis,analyze_schedule(list(reversed(tasks)),30))

    def test_decimal_ties_and_disconnected_tasks(self):
        tasks = [task("A",0.1,[],["R1"]),task("B",0.2,["A"],["R1"]),
                 task("C",0.3,[],["R1"]),task("D",0.05,[],["R1"])]
        analysis = analyze_schedule(tasks,0.65)
        self.assertEqual(analysis["remaining_capacity_hours"],0)
        self.assertEqual(analysis["ideal_parallel_hours"],0.3)
        self.assertEqual(analysis["critical_path_count"],2)
        self.assertEqual(analysis["critical_path"],["A","B"])
        self.assertEqual(set(analysis["critical_task_ids"]),{"A","B","C"})

    def test_invalid_graph_and_capacity_rejected(self):
        for tasks,capacity in (([],10),([task("T1",1,["T1"],["R1"])],10),
            ([task("T1",1,["X"],["R1"])],10),
            ([task("T1",1,[],["R1"]),task("T1",1,[],["R1"])],10),
            ([task("T1",11,[],["R1"])],10),([task("T1",float("nan"),[],["R1"])],10)):
            with self.subTest(tasks=tasks,capacity=capacity), self.assertRaises(ValueError):
                analyze_schedule(tasks,capacity)

    def test_many_tied_paths_counted_without_enumeration(self):
        tasks = []
        deps = []
        for i in range(30):
            ids = [f"A{i:02}",f"B{i:02}"]
            tasks.extend(task(tid,1,list(deps),["R1"]) for tid in ids)
            deps = ids
        analysis = analyze_schedule(tasks,60)
        self.assertEqual(analysis["ideal_parallel_hours"],30)
        self.assertEqual(analysis["critical_path_count"],2**30)
        self.assertEqual(len(analysis["critical_task_ids"]),60)

    def test_feasible_candidate_not_changed(self):
        c = optional_candidate()
        before = copy.deepcopy(c)
        fitted,meta = fit_scope(c,12)
        self.assertEqual(fitted,before)
        self.assertIsNone(meta)
        self.assertEqual(c,before)

    def test_over_capacity_optional_removed_only(self):
        c = optional_candidate()
        before = copy.deepcopy(c)
        fitted,meta = fit_scope(c,10)
        self.assertEqual(c,before)
        self.assertEqual(fitted["tasks"],[c["tasks"][0]])
        self.assertEqual(fitted["architecture"],c["architecture"])
        self.assertEqual(fitted["requirements"],c["requirements"])
        self.assertEqual(meta,{"status":"reduced","original_effort_hours":12,
                              "protected_effort_hours":8,"final_effort_hours":8,
                              "removed_task_ids":["T2"],"newly_deferred_requirement_ids":["R2"]})
        self.assertTrue(validate_candidate(fitted,10)["valid"])

    def test_dependency_closure_protected(self):
        c = optional_candidate()
        c["tasks"][0]["depends_on"] = ["T2"]
        c["tasks"][1]["depends_on"] = []
        fitted,meta = fit_scope(c,10)
        self.assertEqual(fitted,c)
        self.assertEqual(meta["status"],"blocked")
        self.assertEqual(meta["protected_effort_hours"],12)
        self.assertFalse(validate_candidate(fitted,10)["valid"])

    def test_optional_task_with_mandatory_mapping_protected(self):
        c = optional_candidate()
        c["tasks"][1]["requirement_ids"].append("R1")
        fitted,meta = fit_scope(c,10)
        self.assertEqual(fitted,c)
        self.assertEqual(meta["status"],"blocked")

    def test_must_task_with_optional_mapping_protected(self):
        c = optional_candidate()
        c["tasks"][1]["priority"] = "must"
        fitted,meta = fit_scope(c,10)
        self.assertEqual(fitted,c)
        self.assertEqual(meta["status"],"blocked")

    def test_feature_bundle_not_partially_kept(self):
        c = optional_candidate()
        c["tasks"][1]["estimated_hours"] = 1
        c["tasks"].append(task("T3",3,["T2"],["R2"],"should"))
        fitted,meta = fit_scope(c,10)
        self.assertEqual(meta["removed_task_ids"],["T2","T3"])
        self.assertEqual([t["id"] for t in fitted["tasks"]],["T1"])

    def test_should_prioritized_over_could(self):
        c = optional_candidate()
        c["requirements"].append({"id":"R3","description":"Optional theme","priority":"could"})
        c["architecture"]["components"][0]["requirement_ids"].append("R3")
        c["tasks"][1]["estimated_hours"] = 2
        c["tasks"].insert(0,task("A",2,["T1"],["R3"],"could"))
        fitted,meta = fit_scope(c,10)
        self.assertEqual([t["id"] for t in fitted["tasks"]],["T1","T2"])
        self.assertEqual(meta["newly_deferred_requirement_ids"],["R3"])

    def test_noncapacity_errors_not_hidden(self):
        c = optional_candidate()
        c["tasks"][1]["depends_on"] = ["missing"]
        fitted,meta = fit_scope(c,10)
        self.assertEqual(fitted,c)
        self.assertIsNone(meta)

    def test_no_empty_accepted_plan(self):
        c = optional_candidate()
        c["requirements"][0]["priority"] = "could"
        c["tasks"][0]["priority"] = "could"
        fitted,meta = fit_scope(c,1)
        self.assertEqual(fitted,c)
        self.assertIsNone(meta)

    def test_existing_deferral_preserved(self):
        c = optional_candidate()
        c["requirements"].append({"id":"R3","description":"Extra","priority":"could"})
        c["deferred_requirements"] = [{"requirement_id":"R3","reason":"Already deferred"}]
        fitted,meta = fit_scope(c,10)
        self.assertEqual(fitted["deferred_requirements"][-1],c["deferred_requirements"][0])
        self.assertEqual(meta["newly_deferred_requirement_ids"],["R2"])
