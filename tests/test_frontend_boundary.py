"""Cutover guard: shared clients remain independent of retired presentation code."""
import importlib.util
import subprocess
import sys
import unittest

from planforge.config import ROOT


class FrontendBoundaryTests(unittest.TestCase):
    def test_shared_imports_without_streamlit_or_legacy_views(self):
        code = """
import sys
from planforge.workspace import Workspace, WorkspaceError
from planforge.inspection import JournalView, observed_spans
assert Workspace and WorkspaceError and JournalView and observed_spans
assert not any(n == 'streamlit' or n.startswith('streamlit.') or n == 'planforge.ui' or n.startswith('planforge.ui.') for n in sys.modules)
"""
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_retired_frontend_and_dependency_absent(self):
        self.assertIsNone(importlib.util.find_spec("streamlit"))
        self.assertIsNone(importlib.util.find_spec("planforge.ui"))
        for path in ("app.py", ".streamlit", "planforge/ui"):
            self.assertFalse((ROOT / path).exists(), path)
