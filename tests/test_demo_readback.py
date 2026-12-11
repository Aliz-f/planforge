"""Test-only readback checks, not a fabricated real demo seed."""
import unittest
from unittest.mock import Mock

from planforge.demo_seed import EXPECTED
from planforge.demo_evidence import AcceptanceError
from scripts.verify_demo_readback import check_readback


class DemoReadbackTests(unittest.TestCase):
    def fixture(self):
        projects = [{"id": pid, "revision": latest} for pid, latest in EXPECTED.items()]
        rows = [{"run_id": f"test-{n}"} for n in range(35)]
        repo, store = Mock(), Mock()
        repo.list.return_value = projects
        repo.get.side_effect = lambda pid: {"id": pid, "revision": EXPECTED[pid]}
        repo.get_revision.side_effect = lambda pid, rev: {"id": pid, "revision": rev}
        store.list_runs.return_value = rows
        store.export_run.side_effect = lambda rid: {"run": {"run_id": rid}, "events": []}
        answers = {"/projects": projects, "/runs": rows}
        for pid, latest in EXPECTED.items():
            answers["/projects/" + pid] = repo.get(pid)
            for rev in range(latest + 1):
                answers[f"/projects/{pid}/revisions/{rev}"] = repo.get_revision(pid, rev)
        for row in rows:
            rid = row["run_id"]
            answers["/runs/" + rid] = {"result": None, "live_pending": False, "save_available": False,
                                      "operation_settlement_unknown": False}
            answers["/runs/" + rid + "/export"] = store.export_run(rid)
        return repo, store, answers

    def test_all_original_records(self):
        repo, store, answers = self.fixture()
        self.assertEqual(check_readback(repo, store, answers.__getitem__),
                         {"projects": 5, "immutable_snapshots": 19, "journal_records": 35,
                          "historical_save_authority": False})

    def test_rejects_changed_snapshot_missing_journal_and_live_authority(self):
        for path, replacement in (
            ("/projects/demo-01-empty/revisions/0", {}),
            ("/runs/test-0/export", {}),
            ("/runs/test-0", {"result": None, "live_pending": False, "save_available": True,
                              "operation_settlement_unknown": False}),
        ):
            with self.subTest(path=path):
                repo, store, answers = self.fixture()
                answers[path] = replacement
                with self.assertRaises(AcceptanceError):
                    check_readback(repo, store, answers.__getitem__)
