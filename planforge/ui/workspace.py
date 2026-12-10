"""Compatibility import for the temporary Streamlit frontend (ADR-061)."""
from planforge.workspace import Workspace, WorkspaceError, validate_submission, get_process_workspace

__all__ = ["Workspace", "WorkspaceError", "validate_submission", "get_process_workspace"]
