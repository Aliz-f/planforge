import copy
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
from planforge.config import Settings
from planforge.journal_store import JournalStore
from planforge.observed import run_observed_plan
from test_orchestration import local_gateway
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


    def test_native_revision_rejects_undocumented_and_accepts_documented_decrease(self):
        for mode in ("undocumented","documented"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder, local_gateway("critic_revise") as (gateway,_):
                gateway.estimate_revision = mode
                settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                    base_url=gateway.base_url,journal_db_path=Path(folder)/"execution.db")
                store = JournalStore.from_settings(settings)
                observed = asyncio.run(run_observed_plan("Plan tasks",None,False,settings,
                    capacity_hours=10,critic_enabled=True,store=store))
                data = store.export_run(observed.run["run_id"])
                self.assertIsNone(gateway.failure)
                validations = [e["payload"]["validation"] for e in data["events"]
                               if e["kind"]=="validation" and e["payload"].get("stage")=="planner_validation"]
                self.assertEqual(len(validations),2)
                self.assertTrue(validations[0]["valid"])
                if mode=="undocumented":
                    self.assertFalse(validations[1]["valid"])
                    self.assertIn("decreased estimate",str(validations[1]["errors"]))
                    self.assertNotEqual(observed.result["status"],"complete")
                    self.assertEqual(observed.result["tasks"],[])
                    self.assertEqual(data["run"]["summary"]["metrics"]["planner_publications"],1)
                else:
                    self.assertTrue(validations[1]["valid"])
                    self.assertEqual(observed.result["status"],"complete",observed.result)
                    self.assertEqual(observed.result["critic_review"]["verdict"],"approve")
                    self.assertEqual(observed.result["tasks"][0]["estimated_hours"],7)
                    self.assertEqual(data["run"]["summary"]["metrics"]["planner_publications"],2)
