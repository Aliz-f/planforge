"""Offline checks for demo generation and shareable export boundaries."""
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from zipfile import ZipFile
from unittest.mock import Mock

from scripts.generate_demo_samples import (
    SAMPLES, request_for, verify_extension, private_json, make_review,
    sqlite_backup, sha256_file, install_seed, check_context, DEMO_CONTEXT_CHARS, local_settings,
    provider_timeout_attempt, resumable_attempt, verify_attempt,
)
from scripts.web5_owner_acceptance import AcceptanceError


class DemoSamplesTests(unittest.TestCase):
    def test_fixed_five_project_revision_counts(self):
        self.assertEqual([s.revisions for s in SAMPLES], [0, 2, 3, 4, 5])
        self.assertEqual(len({s.id for s in SAMPLES}), 5)
        for sample in SAMPLES[1:]:
            self.assertIn("SQLite", request_for(sample, 1))
            for revision in range(2, sample.revisions + 1):
                self.assertIn(sample.additions[revision - 2], request_for(sample, revision))
                self.assertIn("Preserve every existing", request_for(sample, revision))

    def test_demo_context_matches_existing_projection_and_does_not_change_defaults(self):
        record = {"architecture": None, "requirements": ["x" * 8981],
                  "knowledge_sources": ["y" * 40000], "run_id": "r"}
        with self.assertRaises(AcceptanceError):
            check_context(record, "Continue", 8000)
        check_context(record, "Continue", DEMO_CONTEXT_CHARS)
        with self.assertRaises(AcceptanceError):
            check_context(record, "x" * 32000, DEMO_CONTEXT_CHARS)
        settings = local_settings(Path("/tmp/demo"), live=False)
        self.assertEqual(settings.max_input_chars, 32000)

    def test_demo_timeouts_are_bounded_and_scoped(self):
        settings = local_settings(Path("/tmp/demo"), live=False)
        self.assertEqual(settings.provider_attempt_timeout_seconds, 120)
        self.assertEqual(settings.run_timeout_seconds, 420)
        self.assertFalse(settings.auto_retry_run)

    def test_explicit_resume_accepts_only_observed_settled_provider_timeout(self):
        summary = {"status": "error", "validation_valid": False,
                   "metrics": {"provider_failure_code": "provider_attempt_timeout",
                               "transport_observed": True, "transport_errors": 1}}
        attempt = {"state": "failed", "run_id": "r", "summary": summary}
        self.assertTrue(provider_timeout_attempt(attempt))
        self.assertTrue(resumable_attempt(attempt))
        self.assertTrue(resumable_attempt({"state": "incomplete"}))
        for code in ("authentication_failed", "quota_exhausted", "provider_policy_violation"):
            bad = {**attempt, "summary": {**summary, "metrics": {**summary["metrics"],
                                                              "provider_failure_code": code}}}
            self.assertFalse(resumable_attempt(bad))
        self.assertFalse(resumable_attempt({**attempt, "state": "running"}))
        self.assertFalse(resumable_attempt({**attempt, "state": "completed"}))
        row = {**attempt, "project_id": "p", "ended_at": "2026-01-01",
               "journal_status": "complete", "settings_snapshot": {}, "outcome": "error"}
        store = Mock()
        store.get_run.return_value = row
        events = [{"kind": "provider_attempt_end", "status": "error",
                   "payload": {"error_code": "provider_attempt_timeout"}},
                  {"kind": "run_end"}]
        store.export_run.return_value = {"events": events}
        verify_attempt(store, attempt, "p")
        for changed in ({"ended_at": None}, {"journal_status": "failed"},
                        {"settings_snapshot": {"operation": "save_project_plan"}},
                        {"project_id": "other"}):
            store.get_run.return_value = {**row, **changed}
            with self.assertRaises(AcceptanceError):
                verify_attempt(store, attempt, "p")
        store.get_run.return_value = row
        store.export_run.return_value = {"events": [{"kind": "run_end"}]}
        with self.assertRaises(AcceptanceError):
            verify_attempt(store, attempt, "p")

    def test_additive_history_validation(self):
        old = {"id": "p", "revision": 2, "requirements": [{"id": "R1", "description": "Original"}],
               "decisions": ["Local"], "architecture": {"pattern": "mono", "stack": ["Python"]}}
        new = {**old, "revision": 3,
               "requirements": old["requirements"] + [{"id": "R2", "description": "Search"}],
               "tasks": [{"requirement_ids": ["R1", "R2"]}]}
        verify_extension(old, new)
        for changed in ({"revision": 4}, {"requirements": new["requirements"][1:]},
                        {"tasks": [{"requirement_ids": ["R1"]}]}, {"decisions": []}):
            with self.assertRaises(AcceptanceError):
                verify_extension(old, {**new, **changed})

    def test_review_excludes_databases_and_journals_and_blocks_configured_secret(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "review").mkdir()
            (root / "private-journals").mkdir()
            (root / "private-journals" / "raw.json").write_text("{}")
            (root / "project.sqlite3").write_bytes(b"database")
            private_json(root / "review" / "revision.json", {"revision": 1}, "secret-key")
            with self.assertRaises(AcceptanceError):
                private_json(root / "review" / "bad.json", {"value": "secret-key"}, "secret-key")
            make_review(root, {"status": "partial"}, "secret-key")
            with ZipFile(root / "review.zip") as archive:
                self.assertEqual(set(archive.namelist()), {"revision.json", "summary.json"})
                self.assertEqual(json.loads(archive.read("summary.json"))["status"], "partial")

    def test_backup_copies_committed_sqlite_data(self):
        with tempfile.TemporaryDirectory() as temp:
            source, dest = Path(temp) / "source.db", Path(temp) / "dest.db"
            with sqlite3.connect(source) as db:
                db.execute("CREATE TABLE sample (value TEXT)")
                db.execute("INSERT INTO sample VALUES ('demo')")
            sqlite_backup(source, dest)
            with sqlite3.connect(dest) as db:
                self.assertEqual(db.execute("SELECT value FROM sample").fetchall(), [("demo",)])
            self.assertEqual(len(sha256_file(dest)), 64)
            with self.assertRaises(AcceptanceError):
                sqlite_backup(source, dest)

    def test_incomplete_or_tampered_seed_cannot_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seed, target = root / "seed", root / "target"
            seed.mkdir()
            target.mkdir()
            manifest = {"version": 1, "status": "partial", "report": {}, "sha256": {}}
            private_json(seed / "manifest.json", manifest)
            with self.assertRaises(AcceptanceError):
                install_seed(seed, target)
            self.assertEqual(list(target.iterdir()), [])
            (seed / "manifest.json").unlink()
            manifest = {"version": 1, "status": "complete",
                        "report": {"status": "complete", "restart_read_verified": True},
                        "sha256": {"project.sqlite3": "0"*64, "execution.sqlite3": "0"*64}}
            private_json(seed / "manifest.json", manifest)
            (seed / "project.sqlite3").write_bytes(b"tampered")
            (seed / "execution.sqlite3").write_bytes(b"tampered")
            with self.assertRaises(AcceptanceError):
                install_seed(seed, target)
            self.assertEqual(list(target.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
