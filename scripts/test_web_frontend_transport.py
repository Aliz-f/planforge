"""Verify the frontend transport through actual Vite and Uvicorn, with temporary stores.

No provider connection, user databases or real credentials. Only the runner is synthetic.
"""
import asyncio
from dataclasses import replace
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time

import uvicorn

from planforge.api.app import create_app
from planforge.config import Settings
from planforge.memory import ProjectRepository
from planforge.orchestration import _result
from planforge.run_manager import RunManager
from planforge.workspace import Workspace


def main():
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        settings = replace(Settings.from_env({"LEHMUS_API_KEY": "synthetic-web2d-private"}),
                           ui_port=port, db_path=Path(folder) / "projects.db",
                           journal_db_path=Path(folder) / "journal.db")
        ProjectRepository.from_settings(settings).create("sample", "Synthetic project")
        calls = []

        async def runner(request, *args, **kwargs):
            calls.append(request)
            await asyncio.sleep(.05)
            return _result("incomplete", 10, "Cannot finish", "Review scope")

        app = create_app(settings, workspace_factory=lambda s: Workspace(
            s, manager_factory=lambda actual: RunManager(actual, runner=runner)))
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port,
                                 workers=1, access_log=False, proxy_headers=False, log_level="warning"))
        thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(.05)
            if not server.started:
                raise RuntimeError("Offline API did not start")
            frontend = Path(__file__).resolve().parents[1] / "frontend"
            subprocess.run(["node", "--experimental-strip-types", "tests/real-http.mjs", str(port)],
                           cwd=frontend, check=True, timeout=100)
            if calls != ["Synthetic transport run"]:
                raise AssertionError("Native managed command was not dispatched exactly once")
            print("Real FastAPI + Vite transport: exactly one managed runner dispatch; temporary stores only.")
            # Seed additional exact project records for actual browser keyset pagination.
            repo = ProjectRepository.from_settings(settings)
            for i in range(12):
                repo.create(f"seed-{i:02d}", f"Seed project {i:02d}")
            subprocess.run(["node", "--experimental-strip-types", "tests/browser-workspace.mjs", str(port)],
                           cwd=frontend, check=True, timeout=180)
            expected = ["Synthetic transport run", "Synthetic browser continuation", "Synthetic browser standalone"]
            if calls != expected:
                raise AssertionError(f"Expected exactly three managed runner dispatches, observed {len(calls)}")
            if repo.get("browser-project")["revision"] != 0:
                raise AssertionError("Planning or navigation unexpectedly modified saved revision")
            print("Browser acceptance: one actual create, two explicit planning submissions, no implicit reruns or saves.")
        finally:
            server.should_exit = True
            thread.join(20)
            if thread.is_alive():
                raise RuntimeError("Offline API did not shut down")


if __name__ == "__main__":
    main()
