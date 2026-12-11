"""Test-only bootstrap mechanics; real provider evidence is never fabricated."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from planforge.demo_bootstrap import initialize, DESTINATION, STAGING, MARKER, LEASE
from planforge.demo_evidence import AcceptanceError
from planforge.demo_samples import SEED_FILES, sha256_file
from planforge.demo_seed import EXPECTED
from planforge.run_manager import WorkspaceLease, ManagerError


class DemoBootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.data, self.source = root / "volume", root / "seed"
        self.data.mkdir(mode=0o700)
        self.source.mkdir(mode=0o700)
        for name in SEED_FILES:
            (self.source / name).write_bytes(b"test-only placeholder")
        self.manifest = {"version": 1, "status": "complete",
                         "report": {"status": "complete", "restart_read_verified": True,
                                    "target_revisions": EXPECTED,
                                    "batch_approval": "explicit --approve-demo-saves"},
                         "sha256": {name: sha256_file(self.source / name) for name in SEED_FILES}}
        (self.source / "manifest.json").write_text(json.dumps(self.manifest))
        self.pin = sha256_file(self.source / "manifest.json")
        self.old_umask = os.umask(0o077)
        self.addCleanup(os.umask, self.old_umask)

    def verify_copy(self, folder, *, secret):
        self.assertEqual(folder, self.data / STAGING)
        return {"manifest_sha256": sha256_file(folder / "manifest.json"),
                "database_sha256": {n: sha256_file(folder / n) for n in SEED_FILES},
                "source_unchanged": True}

    def start(self):
        return initialize(self.data, self.source, expected_pin=self.pin)

    def test_publish_once_and_preserve_changes(self):
        with patch("planforge.demo_bootstrap.verify_seed", side_effect=self.verify_copy) as verify:
            self.assertEqual(self.start(), "initialized")
            dest = self.data / DESTINATION
            lease = (dest / LEASE).stat().st_ino
            (dest / SEED_FILES[0]).write_bytes(b"legitimate post-init change")
            self.assertEqual(self.start(), "existing")
            verify.assert_called_once()
            self.assertEqual((dest / SEED_FILES[0]).read_bytes(), b"legitimate post-init change")
            self.assertEqual((dest / LEASE).stat().st_ino, lease)
            self.assertFalse((self.data / STAGING).exists())
            self.assertEqual(sha256_file(self.source / SEED_FILES[0]), self.manifest["sha256"][SEED_FILES[0]])

    def test_wrong_pin_rejected_before_copy(self):
        with self.assertRaises(AcceptanceError):
            initialize(self.data, self.source, expected_pin="0" * 64)
        self.assertFalse((self.data / STAGING).exists())
        self.assertFalse((self.data / DESTINATION).exists())

    def test_normal_volume_and_stale_stage_rejected(self):
        for name in ("planforge.sqlite3", STAGING):
            path = self.data / name
            path.touch()
            with self.assertRaises(AcceptanceError):
                self.start()
            self.assertTrue(path.exists())
            path.unlink()

    def test_failed_verification_never_publishes_or_auto_retries(self):
        with patch("planforge.demo_bootstrap.verify_seed", side_effect=AcceptanceError("invalid test seed")):
            with self.assertRaises(AcceptanceError):
                self.start()
        self.assertTrue((self.data / STAGING).is_dir())
        self.assertFalse((self.data / DESTINATION).exists())
        with self.assertRaises(AcceptanceError):
            self.start()

    def test_missing_pair_or_marker_never_reseeded(self):
        with patch("planforge.demo_bootstrap.verify_seed", side_effect=self.verify_copy) as verify:
            self.start()
            dest = self.data / DESTINATION
            (dest / MARKER).unlink()
            with self.assertRaises(OSError):
                self.start()
            verify.assert_called_once()
            self.assertTrue((dest / SEED_FILES[0]).is_file())

    def test_competing_initializer_denied(self):
        lock = WorkspaceLease(self.data / ".demo-init")
        lock.acquire()
        try:
            with self.assertRaises(ManagerError):
                self.start()
        finally:
            lock.release()
        self.assertFalse((self.data / DESTINATION).exists())

    def test_redirected_destination_rejected(self):
        (self.data / DESTINATION).symlink_to(self.source, target_is_directory=True)
        with self.assertRaises(AcceptanceError):
            self.start()


if __name__ == "__main__":
    unittest.main()
