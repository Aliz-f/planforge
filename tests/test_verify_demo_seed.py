"""Offline seed verifier regressions; no fabricated production seed."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.verify_demo_seed import (
    EXPECTED, SEED_FILES, checked_sources, discover, read_manifest, raw_review,
    verify_seed, verify_recorded_plan,
)
from scripts.generate_demo_samples import sha256_file
from scripts.web5_owner_acceptance import AcceptanceError


class DemoSeedVerificationTests(unittest.TestCase):
    def make_seed(self, root, name="demo-samples-complete"):
        source = root / name / "seed"
        source.mkdir(parents=True)
        for file in SEED_FILES:
            (source / file).write_bytes(b"test-only database placeholder")
        manifest = {"version": 1, "status": "complete",
                    "report": {"status": "complete", "restart_read_verified": True,
                               "target_revisions": EXPECTED,
                               "batch_approval": "explicit --approve-demo-saves"},
                    "sha256": {file: sha256_file(source / file) for file in SEED_FILES}}
        (source / "manifest.json").write_text(json.dumps(manifest))
        return source, manifest

    def test_discovery_uses_completed_manifest_not_newest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, _ = self.make_seed(root)
            other, manifest = self.make_seed(root, "demo-samples-z-partial")
            manifest["status"] = "partial"
            (other / "manifest.json").write_text(json.dumps(manifest))
            self.assertEqual(discover(root), [source])
            second, _ = self.make_seed(root, "demo-samples-second")
            self.assertEqual(discover(root), [source, second])

    def test_checksum_sidecar_and_redirect_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source, manifest = self.make_seed(Path(temp))
            checked_sources(source, read_manifest(source))
            sidecar = source / (SEED_FILES[0] + "-wal")
            sidecar.touch()
            with self.assertRaises(AcceptanceError):
                checked_sources(source, manifest)
            sidecar.unlink()
            path = source / SEED_FILES[0]
            path.write_bytes(b"altered")
            with self.assertRaises(AcceptanceError):
                checked_sources(source, manifest)
            path.unlink()
            path.symlink_to(source / SEED_FILES[1])
            with self.assertRaises(AcceptanceError):
                checked_sources(source, manifest)

    def test_duplicate_manifest_key_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source, _ = self.make_seed(Path(temp))
            (source / "manifest.json").write_text('{"version":1,"version":1}')
            with self.assertRaises(AcceptanceError):
                read_manifest(source)

    def test_verifier_works_on_copy_and_does_not_change_source(self):
        with tempfile.TemporaryDirectory() as temp:
            source, manifest = self.make_seed(Path(temp))
            def check_copy(folder, supplied, *, secret):
                self.assertNotEqual(folder, source)
                self.assertEqual(supplied, manifest)
                (folder / SEED_FILES[0]).write_bytes(b"changed copy only")
                return {"projects": 5}
            with patch("scripts.verify_demo_seed.verify_staged", side_effect=check_copy):
                result = verify_seed(source)
            self.assertTrue(result["source_unchanged"])
            self.assertFalse(result["redistribution_approved"])
            self.assertEqual(result["database_sha256"], manifest["sha256"])
            checked_sources(source, manifest)
            with self.assertRaises(sqlite_error_types()):
                verify_seed(source)

    def test_raw_credential_scan_rejects_literal_and_pattern(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "probe"
            path.write_bytes(b"known-secret-test")
            with self.assertRaises(AcceptanceError):
                raw_review(path, "known-secret-test")
            path.write_bytes(b"sk-" + b"X" * 24)
            with self.assertRaises(AcceptanceError):
                raw_review(path, "")

    def test_recorded_plan_requires_exact_unmodified_artifact_and_manifest(self):
        row = {"settings_snapshot": {"provider": "lehmus", "model": "test",
                                    "critic_enabled": True},
               "summary": {"result_artifact_id": "a"}}
        artifact = {"artifact_id": "a", "kind": "plan_result", "redactions": 0,
                    "omissions": 0, "validation_status": "accepted",
                    "payload": {"knowledge_sources": []}}
        planning = {"run": row, "artifacts": [artifact], "events": []}
        evidence = {"critic_approved": True, "native_rag_observed": False}
        with patch("scripts.verify_demo_seed.verify_saved",
                   return_value={"critic_approved": True}) as checked:
            self.assertEqual(verify_recorded_plan({}, planning, {}, evidence, model="test"), evidence)
            checked.assert_called_once_with({}, artifact["payload"], planning, {}, critic=True, rag=False)
            with self.assertRaises(AcceptanceError):
                verify_recorded_plan({}, planning, {}, {**evidence, "critic_approved": False}, model="test")
            artifact["redactions"] = 1
            with self.assertRaises(AcceptanceError):
                verify_recorded_plan({}, planning, {}, evidence, model="test")


def sqlite_error_types():
    import sqlite3
    return (sqlite3.DatabaseError, AcceptanceError)
