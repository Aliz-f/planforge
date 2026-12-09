"""Operator cleanup selection is exact-tip only and never deletes main."""
import unittest

from scripts.prune_integrated_branches import (CleanupError, deletion_args,
                                              planned_deletions, read_manifest)


class BranchCleanupTests(unittest.TestCase):
    def test_manifest_has_unique_historical_refs(self):
        rows = read_manifest()
        self.assertEqual(len(rows),44)
        self.assertEqual(len({r["tip"] for r in rows}),44)
        self.assertEqual(len({r["pr"] for r in rows}),44)
        self.assertNotIn("main",{r["branch"] for r in rows})

    def test_only_exact_manifest_refs_are_selected(self):
        rows = read_manifest()[:2]
        refs = {"main":"a"*40,"feat/new-work":"b"*40,rows[0]["branch"]:rows[0]["tip"]}
        checked = []
        self.assertEqual(planned_deletions(rows,refs,checked.append),rows[:1])
        self.assertEqual(checked,rows[:1])
        self.assertEqual(planned_deletions(rows,{},checked.append),[])
        args = deletion_args(rows[:1])
        self.assertIn("--atomic",args)
        self.assertIn("--force-with-lease=refs/heads/"+rows[0]["branch"]+":"+rows[0]["tip"],args)
        self.assertEqual(args[-1],":refs/heads/"+rows[0]["branch"])
        self.assertNotIn(":refs/heads/main",args)

    def test_changed_ref_and_failed_ancestry_abort(self):
        rows = read_manifest()[:2]
        refs = {r["branch"]:r["tip"] for r in rows}
        refs[rows[1]["branch"]] = "0"*40
        with self.assertRaises(CleanupError):
            planned_deletions(rows,refs,lambda r:None)
        refs[rows[1]["branch"]] = rows[1]["tip"]
        def invalid(row):
            raise CleanupError("ancestry failed")
        with self.assertRaises(CleanupError):
            planned_deletions(rows,refs,invalid)
