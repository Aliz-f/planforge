"""Verify the frontend transport through actual Vite and Uvicorn, with temporary stores.

No provider connection, user databases or real credentials. Only the runner is synthetic.
"""
import argparse
import asyncio
import os
from dataclasses import replace
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import sys
from types import SimpleNamespace

import uvicorn

from planforge.api.app import create_app
from planforge.api.frontend import BUILD_ROOT
from planforge.config import Settings
from planforge.memory import ProjectRepository
from planforge.orchestration import _result
from planforge.run_manager import RunManager
from planforge.workspace import Workspace
from scripts.web5_owner_acceptance import api as acceptance_read, saved_evidence, verify_additive


def main(compiled=False):
    env = {**os.environ, "PLANFORGE_TEST_COMPILED": "1" if compiled else "0"}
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
            if request == "Synthetic browser standalone":
                # Explicit test-only observable fixture; this is not a native LLM invocation.
                capture = kwargs["run_context"]
                agent = capture.begin_agent("RequirementsEngineer", [{"role": "user", "contents": [{"type": "text", "text": "Test input"}]}])
                model = capture.begin_model([{"role": "system", "contents": [{"type": "text", "text": "LONG_SYSTEM_FIXTURE " * 300}]}, {"role": "user", "contents": [{"type": "text", "text": "Test input"}]}], stream=False)
                capture.end_model(model, SimpleNamespace(messages=[{"role": "assistant", "contents": [{"type": "text", "text": "Test output"}]}],
                    model="offline-test", finish_reason="stop", usage_details={"input_token_count": 10, "output_token_count": 5, "total_token_count": 15}))
                tool = capture.begin_tool("search_knowledge", "RequirementsEngineer", {"query": "test"})
                token = capture.current_tool.set(tool)
                try:
                    capture.admit_tool(True, {"charged_tool_calls": 1})
                    capture.mark_dispatched(tool)
                    capture.raw_tool_result({"ok": True, "chunks": [{"id": "test-chunk", "score": .75, "source": "test-source", "text": "Test excerpt <img data-planforge-probe src=x onerror='window.__planforgeProbe=1'>"}], "error_code": None})
                    capture.mark_tool(True)
                    capture.end_tool(tool, {"ok": True})
                finally:
                    capture.current_tool.reset(token)
                model2 = capture.begin_model([{"role": "system", "contents": [{"type": "text", "text": "LONG_SYSTEM_FIXTURE " * 300}]}, {"role": "user", "contents": [{"type": "text", "text": "Test input"}]}, {"role": "tool", "contents": [{"type": "function_result", "call_id": "fixture-call", "result": {"ok": True}}]}], stream=False)
                capture.end_model(model2, SimpleNamespace(messages=[{"role": "assistant", "contents": [{"type": "function_call", "name": "check_candidate", "call_id": "fixture-call-2", "arguments": {"candidate": "fixture"}}]}],
                    model="offline-test", finish_reason="stop", usage_details={"input_token_count": 0, "output_token_count": 0, "total_token_count": 0}))
                capture.end_agent(agent)
                first = capture.artifact("candidate", "draft", {"stage": "test", "candidate": {"tasks": ["A"]}})
                capture.artifact("candidate", "rejected", {"stage": "test", "candidate": {"tasks": ["B"]}})
                capture.artifact("review", "draft", {"reviewed_candidate_ref": first["artifact_id"], "response": {"verdict": "revise"}})
            if request == "Synthetic browser cancellation":
                await asyncio.sleep(20)
            await asyncio.sleep(.05)
            if request == "Synthetic browser clarification" and not kwargs.get("clarification_history"):
                return _result("incomplete", 10, "Clarification needed", "Answer question", clarification_questions=["Which database?"])
            return _result("incomplete", 10, "Cannot finish", "Review scope")

        app = create_app(settings, workspace_factory=lambda s: Workspace(
            s, manager_factory=lambda actual: RunManager(actual, runner=runner)),
            frontend_root=BUILD_ROOT if compiled else None)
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
                           cwd=frontend, check=True, timeout=100, env=env)
            if calls != ["Synthetic transport run"]:
                raise AssertionError("Native managed command was not dispatched exactly once")
            print("Real FastAPI transport (" + ("compiled UI" if compiled else "Vite") + "): exactly one managed runner dispatch; temporary stores only.")
            # Seed additional exact project records for actual browser keyset pagination.
            repo = ProjectRepository.from_settings(settings)
            for i in range(12):
                repo.create(f"seed-{i:02d}", f"Seed project {i:02d}" + (
                    " <img data-planforge-probe src=x onerror='window.__planforgeProbe=1'>" if i == 0 else ""))
            subprocess.run(["node", "--experimental-strip-types", "tests/browser-workspace.mjs", str(port)],
                           cwd=frontend, check=True, timeout=240, env=env)
            expected = ["Synthetic transport run", "Synthetic browser continuation", "Synthetic browser standalone",
                        "Synthetic browser linked retry", "Synthetic browser clarification",
                        "Synthetic browser clarification", "Synthetic browser cancellation"]
            if calls != expected:
                raise AssertionError(f"Expected exactly seven managed runner dispatches, observed {len(calls)}")
            if repo.get("browser-project")["revision"] != 0:
                raise AssertionError("Planning or navigation unexpectedly modified saved revision")
            print("Browser acceptance: one actual create, explicit planning/control lifecycle, exact dispatch count, no implicit reruns or saves.")
        finally:
            server.should_exit = True
            thread.join(20)
            if thread.is_alive():
                raise RuntimeError("Offline API did not shut down")


def native_roadmap(compiled=False):
    """Actual native agents + MCP against the existing offline loopback gateway."""
    env = {**os.environ, "PLANFORGE_TEST_COMPILED": "1" if compiled else "0"}
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "tests"))
    from test_orchestration import local_gateway
    with tempfile.TemporaryDirectory() as folder:
        previous = None
        for mode, scenario in (("first", "critic_fixed"), ("continuation", "fixed_selection")):
            with local_gateway(scenario) as (gateway, _), socket.socket() as sock:
                gateway.memory_calls = [("get_project", {})]
                # Test-only real native local retrieval with an exact returned chunk citation.
                gateway.rag_queries = [{"query": "SQLite concurrent writes", "top_k": 1}]
                gateway.rag_cite = True
                gateway.rag_inline_citation = True
                if mode == "continuation":
                    # Preserve every existing candidate field; add one requirement/task.
                    candidate = gateway.candidate
                    candidate["requirements"].append({"id": "R3", "description": "Search tasks", "priority": "must"})
                    candidate["architecture"]["components"][0]["requirement_ids"].append("R3")
                    candidate["tasks"].append({"id": "T2", "title": "Add search", "estimated_hours": 1,
                        "priority": "must", "depends_on": ["T1"], "requirement_ids": ["R3"], "acceptance_criteria": ["Find a task"]})
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
                settings = replace(Settings.from_env({"LEHMUS_API_KEY": "synthetic-web4-private"}),
                    ui_port=port, db_path=Path(folder) / "projects.db",
                    journal_db_path=Path(folder) / "journal.db", base_url=gateway.base_url)
                server = uvicorn.Server(uvicorn.Config(create_app(settings, frontend_root=BUILD_ROOT if compiled else None), host="127.0.0.1", port=port,
                    workers=1, access_log=False, proxy_headers=False, log_level="warning"))
                thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
                thread.start()
                try:
                    deadline = time.monotonic() + 15
                    while not server.started and thread.is_alive() and time.monotonic() < deadline:
                        time.sleep(.05)
                    if not server.started:
                        raise RuntimeError("Native offline API did not start")
                    subprocess.run(["node", "--experimental-strip-types", "tests/browser-roadmap.mjs", str(port), mode],
                        cwd=root / "frontend", check=True, timeout=180, env=env)
                    if gateway.failure is not None:
                        raise AssertionError("Native loopback gateway failure")
                    repo = ProjectRepository.from_settings(settings)
                    record = repo.get("native-browser")
                    # Exercise the owner helper against real retained evidence, not a mock.
                    # The gateway here remains synthetic; never count this as live Lehmus.
                    detail = acceptance_read(port, "/runs/" + record["run_id"])
                    verified = saved_evidence(port, record, detail["result"],
                                              critic=mode == "first", rag=True)
                    assert verified["revision"] == record["revision"]
                    if mode == "first":
                        assert record["revision"] == 1
                        previous = record
                    else:
                        assert record["revision"] == 2 and repo.get_revision("native-browser", 1) == previous
                        verify_additive(previous, repo.get_revision("native-browser", 1), record)
                        assert any(t["id"] == "T2" for t in record["tasks"])
                finally:
                    server.should_exit = True
                    thread.join(20)
                    if thread.is_alive():
                        raise RuntimeError("Native API did not shut down")
    print("Native loopback Roadmap acceptance: actual native agents, exact MCP saves, restart, additive revision 2, immutable revision 1.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compiled", action="store_true")
    args = parser.parse_args()
    main(args.compiled)
    native_roadmap(args.compiled)
