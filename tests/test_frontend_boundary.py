"""Migration guard: new clients do not import the temporary Streamlit view layer."""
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

    def test_legacy_imports_share_identical_contracts(self):
        from planforge import workspace, inspection
        from planforge.ui import workspace as legacy_workspace, inspection as legacy_inspection
        for name in legacy_workspace.__all__:
            self.assertIs(getattr(legacy_workspace, name), getattr(workspace, name))
        for name in legacy_inspection.__all__:
            self.assertIs(getattr(legacy_inspection, name), getattr(inspection, name))
