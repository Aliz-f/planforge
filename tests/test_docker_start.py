"""Host launcher behavior with a test-only Docker command; no real user data."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MOCK_DOCKER = """#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys
args = sys.argv[1:]
with Path(os.environ["DOCKER_TEST_TRACE"]).open("a") as out:
    out.write(json.dumps(args) + "\\n")
if args[0] == "compose" and "up" in args:
    sys.exit(int(os.environ.get("DOCKER_TEST_EXIT", "0")))
if args[0] == "compose" and args[-3:] == ["ps", "-q", "planforge"]:
    print("a" * 64)
elif args[0] == "inspect":
    print(os.environ.get("DOCKER_TEST_BINDING", "8501/tcp 127.0.0.1 8501"))
else:
    sys.exit(99)
"""


class DockerStartTests(unittest.TestCase):
    def launch(self, *args, **overrides):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            executable = root / "docker"
            executable.write_text(MOCK_DOCKER)
            executable.chmod(0o700)
            trace = root / "trace.jsonl"
            env = {**os.environ, "PATH": str(root) + os.pathsep + os.environ["PATH"],
                   "DOCKER_TEST_TRACE": str(trace), "PLANFORGE_DEMO_SEED": str(root), **overrides}
            result = subprocess.run(["bash", str(ROOT / "start.sh"), *args],
                                    cwd=root, env=env, capture_output=True, text=True, timeout=10)
            commands = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
            return result, commands

    def test_normal_healthy_start_prints_url(self):
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Open in your browser: http://127.0.0.1:8501", result.stdout)
        self.assertEqual(calls[0], ["compose", "-p", "planforge", "-f", "compose.yml",
                                   "up", "--build", "-d", "--wait", "--wait-timeout", "90"])
        self.assertEqual(calls[1][-3:], ["ps", "-q", "planforge"])
        self.assertEqual(calls[2][0], "inspect")
        self.assertIn(".NetworkSettings.Ports", calls[2][2])

    def test_demo_uses_separate_project_and_actual_custom_port(self):
        result, calls = self.launch("--demo", "--no-build",
                                    DOCKER_TEST_BINDING="18501/tcp 127.0.0.1 18501")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("http://127.0.0.1:18501", result.stdout)
        self.assertEqual(calls[0][:7], ["compose", "-p", "planforge-demo", "-f",
                                       "compose.yml", "-f", "compose.demo.yml"])
        self.assertIn("--no-build", calls[0])

    def test_start_failure_never_advertises_ready_or_removes_data(self):
        result, calls = self.launch(DOCKER_TEST_EXIT="17")
        self.assertEqual(result.returncode, 17)
        self.assertNotIn("http://", result.stdout)
        self.assertIn("did not become ready", result.stderr)
        self.assertEqual(len(calls), 1)

    def test_rejects_unexpected_or_ambiguous_publication(self):
        for binding in ("8501/tcp 0.0.0.0 8501", "8501/tcp 127.0.0.1 9000",
                        "8501/tcp 127.0.0.1 8501\n8501/tcp 0.0.0.0 8501", ""):
            with self.subTest(binding=binding):
                result, _ = self.launch(DOCKER_TEST_BINDING=binding)
                self.assertEqual(result.returncode, 1)
                self.assertNotIn("http://", result.stdout)

    def test_demo_preparation_failure_never_runs_docker(self):
        result, calls = self.launch("--demo", PLANFORGE_DEMO_SEED="/nonexistent-planforge-seed")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls, [])
        self.assertNotIn("PlanForge is ready", result.stdout)

    def test_normal_ignores_invalid_demo_override(self):
        result, calls = self.launch(PLANFORGE_DEMO_SEED="/nonexistent-planforge-seed")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(calls)

    def test_unknown_option_does_not_run_docker(self):
        result, calls = self.launch("--unexpected")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(calls, [])
