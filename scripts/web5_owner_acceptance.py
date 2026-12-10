"""Guided owner-only WEB.5 acceptance; the helper never submits a write or model call.

The owner generates and explicitly saves each plan in the compiled browser UI.
Local GETs and CLI read-only commands verify the exact native evidence. The
isolated stores and private service log are retained for diagnosis on failure.
"""
import argparse
from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time

from planforge.config import ROOT, load_settings
from planforge.journal import JournalError
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository, ProjectError
from planforge.run_manager import WorkspaceLease

PROJECT = "web5-acceptance"
FIELDS = ("requirements", "assumptions", "architecture", "tasks",
          "deferred_requirements", "decisions", "knowledge_sources")
MAX_RESPONSE = 128 * 1024 * 1024


class AcceptanceError(RuntimeError):
    """Fixed diagnostic only; no model text, credentials or raw response."""


def require(condition, message):
    if not condition:
        raise AcceptanceError(message)


def payload(event):
    value = event.get("payload")
    return value if isinstance(value, dict) else {}


def successful_tool(journal, name):
    return any(e["kind"] == "tool_end" and e["status"] == "ok"
               and payload(e).get("tool_name") == name
               and payload(e).get("dispatched") is True
               for e in journal["events"])


def check_journal(journal, run_id, project):
    row, events = journal["run"], journal["events"]
    require(row["run_id"] == run_id and row["project_id"] == project
            and row["state"] == "completed" and row["outcome"] == "complete"
            and row["capture_mode"] == "detailed" and row["journal_status"] != "failed",
            "Exact completed detailed journal unavailable")
    require(bool(events) and [e["seq"] for e in events] == list(range(1, len(events) + 1))
            and all(e["run_id"] == run_id for e in events)
            and events[-1]["kind"] == "run_end", "Journal sequence or terminal evidence is incomplete")


def verify_saved(record, live, planning, saving, *, critic, rag):
    """Verify exact live plan -> saved snapshot and linked native write evidence."""
    rid, project, revision = record["run_id"], record["id"], record["revision"]
    check_journal(planning, rid, project)
    require(live["status"] == "complete" and live["validation"]["valid"] is True
            and live["project_id"] == project and live["base_revision"] == revision - 1
            and all(record[k] == live.get(k, []) for k in FIELDS)
            and record["capacity_hours"] == live["validation"]["capacity_hours"],
            "Saved snapshot does not match exact accepted plan")
    require(all(successful_tool(planning, n) for n in
                ("get_project", "consult_architect", "consult_planner", "check_candidate")),
            "Native selected-project read, delegation or validation evidence missing")
    if critic:
        require(live["critic_requested"] is True
                and (live.get("critic_review") or {}).get("verdict") == "approve"
                and successful_tool(planning, "consult_critic"),
                "Native approving Critic evidence missing")
    if rag:
        require(bool(live.get("knowledge_sources")) and successful_tool(planning, "search_knowledge"),
                "Actual local knowledge retrieval and accepted source evidence missing")
    require(any(e["kind"] == "provider_attempt_end" and e["status"] == "ok"
                and payload(e).get("http_status") == 200 for e in planning["events"]),
            "Successful provider transport evidence missing")
    row = saving["run"]
    check_journal(saving, row["run_id"], project)
    snapshot = row["settings_snapshot"]
    require(row["parent_run_id"] == rid and snapshot.get("accepted_run_id") == rid
            and snapshot.get("operation") == "save_project_plan"
            and snapshot.get("expected_revision") == revision - 1,
            "Save operation is not linked to the exact accepted run")
    require(any(e["kind"] == "feedback" and e["actor"] == "user" and e["status"] == "accepted"
                and payload(e).get("stage") == "project_consent"
                and payload(e).get("approved") is True for e in saving["events"])
            and successful_tool(saving, "save_project_plan")
            and any(e["kind"] == "tool_result" and payload(e).get("protocol") == "mcp_stdio"
                    and payload(e).get("tool_name") == "save_project_plan" for e in saving["events"]),
            "Explicit consent or native MCP write evidence missing")
    require(any(e["kind"] == "feedback" and e["status"] == "ok"
                and payload(e).get("stage") == "project_operation_outcome"
                and payload(e).get("status") == "committed"
                and payload(e).get("revision") == revision for e in saving["events"]),
            "Exact committed operation outcome missing")
    return {"planning_run_id": rid, "save_run_id": row["run_id"], "revision": revision,
            "planning_events": len(planning["events"]), "save_events": len(saving["events"]),
            "knowledge_source_count": len(live.get("knowledge_sources", [])),
            "critic_approved": bool(critic)}


def verify_additive(first, historical, second):
    require(first == historical and first["id"] == second["id"]
            and first["revision"] == 1 and second["revision"] == 2,
            "Revision 1 changed or revision sequence is incorrect")
    old = {r["id"]: r for r in first["requirements"]}
    new = {r["id"]: r for r in second["requirements"]}
    added = set(new) - set(old)
    require(all(new.get(k) == v for k, v in old.items())
            and set(first["decisions"]).issubset(second["decisions"])
            and first["architecture"]["pattern"] == second["architecture"]["pattern"]
            and set(first["architecture"]["stack"]).issubset(second["architecture"]["stack"])
            and bool(added)
            and added.issubset({r for t in second["tasks"] for r in t["requirement_ids"]}),
            "Continuation is not an additive covered extension of the saved baseline")


def read(port, path):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        conn.request("GET", path, headers={"Accept": "application/json"})
        response = conn.getresponse()
        require(response.status == 200, "Local read did not return success; inspect the browser")
        raw = response.read(MAX_RESPONSE + 1)
        require(len(raw) <= MAX_RESPONSE, "Local evidence exceeded the read limit")
        return json.loads(raw)
    finally:
        conn.close()


def api(port, path):
    return read(port, "/api/v1" + path)


def live_plan(port, project, base):
    require(api(port, "/projects/" + project)["revision"] == base,
            "Unexpected revision; verify before saving")
    eligible = []
    for row in api(port, "/runs?project_id=" + project):
        if row["operation"] is None and row["state"] == "completed":
            detail = api(port, "/runs/" + row["run_id"])
            if detail["save_available"] and detail["result"] is not None:
                eligible.append(detail)
    require(len(eligible) == 1, "Exactly one unused live accepted plan is required")
    detail = eligible[0]
    require(detail["result"]["base_revision"] == base and detail["result"]["project_id"] == project,
            "Wrong live project or base revision")
    return detail["run"]["run_id"], detail["result"]


def saved_evidence(port, record, live, *, critic, rag):
    rid, project = record["run_id"], record["id"]
    require(isinstance(rid, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", rid),
            "Saved run identity unavailable")
    rows = api(port, "/runs?project_id=" + project)
    saves = [r for r in rows if r["operation"] == "save_project_plan"
             and r["parent_run_id"] == rid and r["state"] == "completed"]
    require(len(saves) == 1, "Expected exactly one completed linked save operation")
    return verify_saved(record, live, api(port, "/runs/" + rid + "/export"),
                        api(port, "/runs/" + saves[0]["run_id"] + "/export"),
                        critic=critic, rag=rag)


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def probe_port(port):
    # Uvicorn uses SO_REUSEADDR. Match it so closed HTTP connections in
    # TIME_WAIT cannot prevent a deliberate restart. An active listener
    # still prevents binding; never use SO_REUSEPORT.
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            raise AcceptanceError(f"Local port probe failed (errno {exc.errno}); close any active listener") from None


@contextmanager
def service(settings, folder):
    port = settings.ui_port
    probe_port(port)
    with (folder / "service.log").open("ab") as log:
        proc = subprocess.Popen([sys.executable, "-m", "planforge.api", "--serve-ui"],
                                cwd=ROOT, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                require(proc.poll() is None, "Local compiled service failed to start; inspect private log")
                try:
                    if read(port, "/health") == {"ready": True} and settings.journal_db_path.exists():
                        break
                except (OSError, http.client.HTTPException, AcceptanceError, ValueError):
                    pass
                time.sleep(.25)
            else:
                raise AcceptanceError("Local compiled service readiness not verified")
            require(proc.poll() is None, "Local compiled service stopped")
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise AcceptanceError("Service did not stop gracefully; inspect isolated stores")


def cli_record(revision):
    completed = subprocess.run([sys.executable, "-m", "planforge.cli", "--project-show",
                                PROJECT, "--revision", str(revision)], cwd=ROOT,
                               capture_output=True, timeout=30, check=False)
    require(completed.returncode == 0, "CLI read-only project verification failed")
    return json.loads(completed.stdout)


def pause(message):
    input("\n" + message + "\nPress Enter when complete (Ctrl-C aborts): ")


def resume_first(settings):
    """Verify the exact retained revision-1 state, never replay a write."""
    for path in (settings.db_path, settings.journal_db_path):
        require(path.is_file() and not path.is_symlink() and path.resolve() == path,
                "Resume requires the original two isolated databases")
    lease = WorkspaceLease(settings.journal_db_path)
    lease.acquire()
    try:
        repo = ProjectRepository.from_settings(settings, read_only=True)
        require(len(repo.list()) == 1, "Resume requires exactly the acceptance project")
        first = repo.get(PROJECT)
        require(first["revision"] == 1 and repo.get_revision(PROJECT, 1) == first
                and repo.get_revision(PROJECT, 0)["run_id"] is None,
                "Resume requires a committed revision 1 and no later save")
        store = JournalStore.from_settings(settings)
        rows = store.list_runs(limit=100)
        require(len(rows) == 3 and all(r["project_id"] == PROJECT for r in rows),
                "Resume requires exactly creation, first plan and first save")
        rid = first["run_id"]
        planning = store.export_run(rid)
        creates = [r for r in rows if r["settings_snapshot"].get("operation") == "create_project"]
        saves = [r for r in rows if r["settings_snapshot"].get("operation") == "save_project_plan"
                 and r["parent_run_id"] == rid]
        require(len(creates) == len(saves) == 1, "Missing exact creation or save operation")
        creation = store.export_run(creates[0]["run_id"])
        check_journal(creation, creates[0]["run_id"], PROJECT)
        require(successful_tool(creation, "create_project"), "Native create evidence missing")
        ref = planning["run"]["summary"]["result_artifact_id"]
        artifacts = [a for a in planning["artifacts"] if a["artifact_id"] == ref
                     and a["kind"] == "plan_result" and a["redactions"] == 0 and a["omissions"] == 0]
        require(len(artifacts) == 1, "Exact unmodified recorded plan unavailable")
        require(planning["run"]["settings_snapshot"].get("provider") == "lehmus"
                and first["capacity_hours"] == 30, "Unexpected first acceptance run settings")
        evidence = verify_saved(first, artifacts[0]["payload"], planning,
                                store.export_run(saves[0]["run_id"]), critic=True, rag=True)
        evidence["plan_provenance"] = "recorded_after_restart"
        return first, rid, evidence
    finally:
        lease.release()


def verify_recorded_pair(settings):
    """Verify both committed revisions and every operation in the isolated store.

    The retained result substitutes only for a missed pre-save observation,
    never for consent, native write evidence, or a new live save receipt.
    """
    for path in (settings.db_path, settings.journal_db_path):
        require(path.is_file() and not path.is_symlink() and path.resolve() == path,
                "Verification requires the original two isolated databases")
    lease = WorkspaceLease(settings.journal_db_path)
    lease.acquire()
    try:
        repo = ProjectRepository.from_settings(settings, read_only=True)
        require(len(repo.list()) == 1, "Expected exactly the acceptance project")
        first, second = repo.get_revision(PROJECT, 1), repo.get_revision(PROJECT, 2)
        require(repo.get(PROJECT) == second and repo.get_revision(PROJECT, 0)["run_id"] is None,
                "Expected exactly two committed acceptance revisions")
        verify_additive(first, first, second)
        store = JournalStore.from_settings(settings)
        rows = store.list_runs(limit=100)
        require(store.health()["runs"] == len(rows) and all(r["project_id"] == PROJECT for r in rows),
                "Unexpected or omitted journal records")
        creates = [r for r in rows if r["settings_snapshot"].get("operation") == "create_project"]
        require(len(creates) == 1, "Expected exactly one native creation")
        creation = store.export_run(creates[0]["run_id"])
        check_journal(creation, creates[0]["run_id"], PROJECT)
        require(successful_tool(creation, "create_project"), "Native create evidence missing")
        used = {creates[0]["run_id"]}
        evidence = []
        for record, capacity in ((first, 30), (second, 45)):
            rid = record["run_id"]
            planning = store.export_run(rid)
            ref = planning["run"]["summary"]["result_artifact_id"]
            artifacts = [a for a in planning["artifacts"] if a["artifact_id"] == ref
                         and a["kind"] == "plan_result" and a["redactions"] == 0 and a["omissions"] == 0]
            require(len(artifacts) == 1 and record["capacity_hours"] == capacity
                    and planning["run"]["settings_snapshot"].get("provider") == "lehmus"
                    and planning["run"]["settings_snapshot"].get("operation") is None,
                    "Exact recorded Lehmus acceptance plan unavailable")
            saves = [r for r in rows if r["settings_snapshot"].get("operation") == "save_project_plan"
                     and r["parent_run_id"] == rid]
            require(len(saves) == 1 and rid not in used and saves[0]["run_id"] not in used,
                    "Expected exactly one linked native save per plan")
            used.update((rid, saves[0]["run_id"]))
            item = verify_saved(record, artifacts[0]["payload"], planning,
                                store.export_run(saves[0]["run_id"]),
                                critic=True, rag=record["revision"] == 1)
            item["plan_provenance"] = "recorded_after_restart"
            evidence.append(item)
        rejected = []
        for row in rows:
            if row["run_id"] in used:
                continue
            require(row["settings_snapshot"].get("operation") is None
                    and row["state"] == "incomplete" and row["outcome"] == "incomplete"
                    and row["ended_at"] is not None and row["journal_status"] != "failed",
                    "Unexpected additional operation or unsettled planning run")
            journal = store.export_run(row["run_id"])
            events = journal["events"]
            require(bool(events) and events[-1]["kind"] == "run_end"
                    and [e["seq"] for e in events] == list(range(1, len(events) + 1))
                    and all(e["run_id"] == row["run_id"] for e in events)
                    and not successful_tool(journal, "save_project_plan"),
                    "Unexpected incomplete-run evidence")
            rejected.append(row["run_id"])
        return first, second, evidence, rejected
    finally:
        lease.release()


def check_recorded_http(port, record):
    require(api(port, "/projects/" + PROJECT + "/revisions/" + str(record["revision"])) == record,
            "Saved snapshot changed after restart")
    rid = record["run_id"]
    detail = api(port, "/runs/" + rid)
    require(detail["result"] is None and not detail["save_available"],
            "Historical execution unexpectedly retains live save authority")
    recorded = api(port, "/runs/" + rid + "/recorded-result")
    require(recorded["run"]["run_id"] == rid and recorded["provenance"] == "recorded",
            "Historical exact recorded result unavailable")


def finish_recorded_pair(settings, folder, head):
    first, second, evidence, rejected = verify_recorded_pair(settings)
    print("Verified both existing revisions and linked native saves; no generation or save required.")
    with service(settings, folder):
        require(api(settings.ui_port, "/projects/" + PROJECT) == second,
                "Current snapshot changed after restart")
        for record in (first, second):
            check_recorded_http(settings.ui_port, record)
        print("Open http://127.0.0.1:" + str(settings.ui_port), flush=True)
        pause("READ ONLY: compare revisions 1 and 2, compare their retained runs, inspect roadmap "
              "and execution views, and download plan JSON/Markdown and journal JSON. "
              "Do not generate or save any plan. Press Enter only after checking usability.")
        require(api(settings.ui_port, "/projects/" + PROJECT) == second,
                "Project changed during read-only inspection")
        for record in (first, second):
            check_recorded_http(settings.ui_port, record)
    require(cli_record(1) == first and cli_record(2) == second,
            "CLI snapshots differ from browser API snapshots")
    after = verify_recorded_pair(settings)
    require(after == (first, second, evidence, rejected),
            "Acceptance evidence changed during verification")
    print(json.dumps({"checkout": head, "verification_mode": "recorded_pair",
                      "provider": "official Lehmus endpoint configured",
                      "evidence": evidence, "incomplete_planning_runs": rejected,
                      "restart_verified": True, "revision_1_sha256": digest(first),
                      "revision_1_unchanged_during_verification": True,
                      "revision_2_sha256": digest(second), "cli_parity": True,
                      "historical_save_authority_absent": True,
                      "owner_browser_inspection_reported": True,
                      "live_pre_save_observation": False}, indent=2))
    print("Owner acceptance recorded-pair checks passed. Share only the summary, not private stores or logs.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--resume", type=Path,
                      help="Continue an original isolated WEB.5 workspace with exactly revision 1 committed")
    mode.add_argument("--verify-existing", type=Path,
                      help="Read-only final verification of an original workspace with both revisions committed")
    args = parser.parse_args(argv)
    folder = None
    try:
        require(sys.stdin.isatty(), "Run this owner-only guide in an interactive terminal")
        require(not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"],
                                            cwd=ROOT).strip(), "Use a clean tracked checkout")
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        require(bool(re.fullmatch(r"[a-f0-9]{40}", head)), "Cannot identify checkout")
        data = ROOT / "data"
        require(not data.is_symlink() and data.resolve() == data, "Data root must not be redirected")
        data.mkdir(exist_ok=True, mode=0o700)
        if args.resume or args.verify_existing:
            folder = (args.resume or args.verify_existing).absolute()
            require(folder.parent == data and folder.name.startswith("web5-owner.")
                    and folder.is_dir() and folder.resolve() == folder,
                    "Resume requires an original isolated data/web5-owner.* directory")
        else:
            folder = ROOT / tempfile.mkdtemp(prefix="web5-owner.", dir=data)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        os.environ.update(PLANFORGE_DB_PATH=str(folder / "project.sqlite3"),
                          PLANFORGE_JOURNAL_DB_PATH=str(folder / "execution.sqlite3"),
                          PLANFORGE_JOURNAL_MODE="detailed", PLANFORGE_AUTO_RETRY_RUN="false",
                          PLANFORGE_UI_PORT=str(port))
        settings = load_settings()
        require(bool(settings.api_key) and settings.base_url == "https://api.lehmus-ai.oulu.fi/v1"
                and settings.api_mode == "chat_completions",
                "Configure the official Lehmus Chat Completions provider locally first")
        print("Isolated stores:", folder)
        print("Checkout:", head)
        if args.verify_existing:
            return finish_recorded_pair(settings, folder, head)
        if args.resume:
            first, rid1, evidence1 = resume_first(settings)
            print("Verified existing revision 1 from recorded native evidence; no save replay.")
            print("Open http://127.0.0.1:" + str(port))
        else:
            with service(settings, folder):
                require(api(port, "/projects") == [], "Fresh project store was not empty")
                require(api(port, "/workspace")["provider_ready"], "Local provider configuration unavailable")
                print("Open http://127.0.0.1:" + str(port))
                pause("Create project ID web5-acceptance, name WEB5 Acceptance, detailed capture. "
                      "Continue revision 0. Request: Design a small Python Flask task manager using SQLite, "
                      "with task creation and listing. Retrieve local guidance on safe SQLite concurrent writes. "
                      "Use 30 hours, enable Independent review, generate and inspect the completed roadmap, "
                      "RAG and Critic evidence. Do not save yet. The success notice may remain visible.")
                rid1, live1 = live_plan(port, PROJECT, 0)
                pause("Save & export: explicitly approve and save the exact live plan as revision 1. Wait for committed outcome.")
                first = api(port, "/projects/" + PROJECT)
                require(first["revision"] == 1 and first["run_id"] == rid1, "First saved revision mismatch")
                evidence1 = saved_evidence(port, first, live1, critic=True, rag=True)
            evidence1["plan_provenance"] = "live_before_restart"
        with service(settings, folder):
            check_recorded_http(port, first)
            pause("Open or reload http://127.0.0.1:" + str(port) +
                  ". Inspect saved revision 1 and its retained execution. Continue "
                  "the saved project additively: preserve all existing requirements, decisions, stack "
                  "and architecture pattern; add a mandatory task-search feature and its implementation/testing. "
                  "Use 45 hours and enable Independent review. Generate and inspect, but do not save yet.")
            rid2, live2 = live_plan(port, PROJECT, 1)
            pause("Explicitly approve and save the second plan as revision 2. Wait for committed outcome.")
            second = api(port, "/projects/" + PROJECT)
            require(second["run_id"] == rid2, "Second saved revision identity mismatch")
            historical = api(port, "/projects/" + PROJECT + "/revisions/1")
            verify_additive(first, historical, second)
            evidence2 = saved_evidence(port, second, live2, critic=True, rag=False)
            pause("In the browser compare saved revisions 1 and 2, compare the two retained runs, "
                  "inspect execution and roadmap views, and download plan JSON/Markdown and journal JSON. "
                  "Check that the content and layout are usable. Type Enter after actually inspecting.")
        require(cli_record(1) == first and cli_record(2) == second,
                "CLI snapshots differ from the actual browser API snapshots")
        print(json.dumps({"checkout": head, "provider": "official Lehmus endpoint configured",
                          "evidence": [evidence1, evidence2], "restart_verified": True,
                          "resumed_revision_1": bool(args.resume),
                          "revision_1_sha256": digest(first),
                          "revision_1_unchanged": True, "revision_2_sha256": digest(second),
                          "cli_parity": True, "owner_browser_inspection_reported": True}, indent=2))
        print("Owner acceptance checks passed. Share only the summary, not private stores or logs.")
        return 0
    except (AcceptanceError, JournalError, ProjectError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError,
            http.client.HTTPException, KeyboardInterrupt, EOFError) as exc:
        # Never echo unexpected exception contents or response payloads.
        print("Acceptance incomplete:", str(exc) if isinstance(exc, AcceptanceError)
              else type(exc).__name__, file=sys.stderr)
        if folder is not None:
            print("Isolated files retained:", folder, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
