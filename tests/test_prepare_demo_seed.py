"""Offline host demo preparation tests; no real release data or network."""
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.prepare_demo_seed import ARCHIVE, DemoError, NAMES, download_with_gh, prepare


def sha(data):
    return hashlib.sha256(data).hexdigest()


class DemoPreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.env = patch.dict(os.environ, {"PLANFORGE_DEMO_SEED": ""})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.payload = {NAMES[1]: b"project fixture", NAMES[2]: b"execution fixture"}
        self.payload[NAMES[0]] = json.dumps({"version": 1, "status": "complete",
            "sha256": {k: sha(v) for k, v in self.payload.items()}}).encode()
        self.manifest_pin = sha(self.payload[NAMES[0]])
        self.archive = self.data / ARCHIVE
        self.write_archive()
        self.calls = []

    def write_archive(self, extra=None):
        with tarfile.open(self.archive, "w:gz") as out:
            for name, value in self.payload.items():
                member = tarfile.TarInfo(name)
                member.size = len(value)
                out.addfile(member, io.BytesIO(value))
            if extra:
                member = tarfile.TarInfo(extra)
                member.size = 1
                out.addfile(member, io.BytesIO(b"x"))
        self.archive_pin = sha(self.archive.read_bytes())

    def run_prepare(self, fetch=None):
        return prepare(self.root, archive_pin=self.archive_pin, manifest_pin=self.manifest_pin,
                       fetch=fetch or (lambda path: self.fail("unexpected download")),
                       grant=lambda path: self.calls.append(path))

    def test_local_archive_and_cache_reuse(self):
        result = self.run_prepare()
        self.assertEqual(result, self.data / "demo-auto-seed")
        self.assertEqual({p.name for p in result.iterdir()}, set(NAMES))
        self.assertEqual(len(self.calls), 1)
        self.archive.unlink()
        self.assertEqual(self.run_prepare(), result)
        self.assertEqual(len(self.calls), 1)

    def test_download_only_when_no_local_archive(self):
        content = self.archive.read_bytes()
        self.archive.unlink()
        result = self.run_prepare(lambda path: path.write_bytes(content))
        self.assertTrue(result.is_dir())

    def test_wrong_archive_hash_fails_without_cache(self):
        self.archive.write_bytes(b"wrong archive")
        with self.assertRaisesRegex(DemoError, "archive checksum"):
            self.run_prepare()
        self.assertFalse((self.data / "demo-auto-seed").exists())

    def test_unexpected_member_rejected(self):
        self.write_archive("../escape")
        with self.assertRaisesRegex(DemoError, "unsafe demo archive member"):
            self.run_prepare()
        self.assertFalse((self.data / "demo-auto-seed").exists())
        self.assertFalse((self.data / "escape").exists())

    def test_corrupted_cache_is_not_replaced(self):
        result = self.run_prepare()
        (result / NAMES[1]).write_bytes(b"changed")
        with self.assertRaisesRegex(DemoError, "database checksum"):
            self.run_prepare()
        self.assertEqual((result / NAMES[1]).read_bytes(), b"changed")

    def test_explicit_seed_and_literal_dotenv_do_not_download(self):
        selected = self.root / "existing seed"
        selected.mkdir()
        with patch.dict(os.environ, {"PLANFORGE_DEMO_SEED": str(selected)}):
            self.assertEqual(self.run_prepare(), selected)
        (self.root / ".env").write_text('PLANFORGE_DEMO_SEED="existing seed"\n')
        with patch.dict(os.environ):
            os.environ.pop("PLANFORGE_DEMO_SEED", None)
            self.assertEqual(self.run_prepare(), selected)
        self.assertFalse(self.calls)

    def fake_gh(self, code):
        executable = self.root / "gh"
        executable.write_text("#!" + sys.executable + "\n" + code, encoding="utf-8")
        executable.chmod(0o700)
        return executable

    def test_authenticated_download_streams_without_provider_secret(self):
        target = self.root / "download"
        program = self.fake_gh(
            "import os, sys\n"
            "assert os.environ['GH_PROMPT_DISABLED'] == '1'\n"
            "assert 'LEHMUS_API_KEY' not in os.environ\n"
            "assert sys.argv[-2:] == ['--output', '-']\n"
            "sys.stdout.buffer.write(b'archive bytes')\n")
        with patch("scripts.prepare_demo_seed.shutil.which", return_value=str(program)), \
                patch.dict(os.environ, {"LEHMUS_API_KEY": "test-not-a-real-key"}):
            download_with_gh(target)
        self.assertEqual(target.read_bytes(), b"archive bytes")

    def test_authenticated_download_rejects_oversized_stream(self):
        target = self.root / "download"
        program = self.fake_gh("import sys\nsys.stdout.buffer.write(b'x' * 256)\n")
        with patch("scripts.prepare_demo_seed.shutil.which", return_value=str(program)), \
                patch("scripts.prepare_demo_seed.MAX_ARCHIVE", 32):
            with self.assertRaisesRegex(DemoError, "exceeds size limit"):
                download_with_gh(target)
        self.assertLessEqual(target.stat().st_size, 32)

    def test_authenticated_download_rejects_nonzero_exit(self):
        target = self.root / "download"
        program = self.fake_gh("import sys\nsys.exit(1)\n")
        with patch("scripts.prepare_demo_seed.shutil.which", return_value=str(program)):
            with self.assertRaisesRegex(DemoError, "release unavailable"):
                download_with_gh(target)
