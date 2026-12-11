"""Actual container native planning/save and signal recovery on a disposable volume.

The only fake dependency is a clearly marked loopback model gateway. The image
is the actual built runtime; no real user data, network, or provider requests.
"""
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from planforge.demo_evidence import verify_saved

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "planforge:ci"
TAG = "planforge-lifecycle-" + uuid.uuid4().hex[:12]
VOLUME = TAG + "-data"
ENV = {k: v for k, v in os.environ.items()
       if not k.startswith(("LEHMUS_", "PLANFORGE_", "COMPOSE_"))}
CLIENT = """import http.client,json,sys
method,path,body,headers=json.loads(sys.argv[1])
c=http.client.HTTPConnection('127.0.0.1',8501,timeout=35)
try:
    c.request(method,path,body=json.dumps(body) if body is not None else None,headers=headers)
    r=c.getresponse()
    print(json.dumps([r.status,json.loads(r.read())]))
finally:
    c.close()
"""


def docker(*args, check=True, timeout=100):
    return subprocess.run(["docker", *args], env=ENV, check=check,
                          timeout=timeout, text=True, capture_output=True)


def inspect(name):
    return json.loads(docker("inspect", name).stdout)[0]["State"]


def request(name, path, *, body=None, token=None, status=200):
    headers = {} if body is None else {
        "Origin": "http://127.0.0.1:8501", "Content-Type": "application/json",
        "X-PlanForge-CSRF": token,
    }
    method = "GET" if body is None else "POST"
    result = docker("exec", name, "/opt/venv/bin/python", "-c", CLIENT,
                    json.dumps([method, path, body, headers]))
    actual, value = json.loads(result.stdout)
    assert actual == status, (path, actual, status)
    return value


def until(predicate, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(.2)
    raise AssertionError("Container lifecycle condition timed out")


def start(suffix, mode=None):
    name = TAG + "-" + suffix
    args = ["run", "-d", "--name", name, "--network", "none", "--init",
            "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--stop-timeout", "45", "-v", VOLUME + ":/app/data",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=64m,mode=0700,uid=10001,gid=10001",
            "--tmpfs", "/home/planforge:rw,noexec,nosuid,nodev,size=32m,mode=0700,uid=10001,gid=10001"]
    if mode is not None:
        for path in ("scripts/docker_native_fixture.py", "tests/test_orchestration.py",
                     "tests/test_schemas.py"):
            args.extend(["--mount", f"type=bind,src={ROOT / path},dst=/fixture/{Path(path).name},readonly"])
        args.extend(["-e", "PYTHONPATH=/app:/fixture", IMAGE, "/opt/venv/bin/python",
                     "/fixture/docker_native_fixture.py", mode])
    else:
        args.append(IMAGE)
    docker(*args)

    def ready():
        if not inspect(name)["Running"]:
            raise AssertionError("Container exited before ready: " + name)
        try:
            return request(name, "/health") == {"ready": True}
        except subprocess.CalledProcessError:
            return False
    until(ready, timeout=60)
    return name


def token(name):
    return request(name, "/api/v1/workspace")["csrf_token"]


def submit(name, csrf, body):
    return request(name, "/api/v1/runs", body=body, token=csrf, status=202)["run_id"]


def plan_body(project_id="lifecycle"):
    return {"request": "Test-only selected project planning", "capacity_hours": 10,
            "critic_enabled": True, "project_id": project_id,
            "submission_id": uuid.uuid4().hex}


def lock_inode(name):
    return docker("exec", name, "/opt/venv/bin/python", "-c",
                  "from pathlib import Path; print(Path('/app/data/execution.sqlite3.manager.lock').stat().st_ino)").stdout.strip()


def stop(name, *, force=False):
    if force:
        docker("kill", "--signal", "KILL", name)
    else:
        docker("stop", "--time", "45", name)
    state = inspect(name)
    assert not state["Running"] and not state["OOMKilled"]
    if force:
        assert state["ExitCode"] == 137, state["ExitCode"]
    else:
        assert state["ExitCode"] in (0, 143), state["ExitCode"]
        assert "Application shutdown complete" in docker("logs", name).stderr


def active(name, csrf):
    body = plan_body()
    rid = submit(name, csrf, body)
    until(lambda: docker("exec", name, "test", "-f", "/tmp/provider-entered", check=False).returncode == 0)
    detail = request(name, "/api/v1/runs/" + rid)
    assert detail["run"]["state"] == "running" and detail["live_pending"]
    page = request(name, "/api/v1/runs/" + rid + "/events")
    assert any(e["kind"] == "provider_attempt" for e in page["events"])
    return rid, body


def assert_recovered(name, rid, body, expected, snapshot, count, inode):
    path = "/api/v1/runs/" + rid
    detail = request(name, path)
    assert detail["run"]["state"] == expected, detail["run"]["state"]
    assert not detail["live_pending"] and not detail["save_available"]
    assert detail["successor_run_id"] is None and detail["result"] is None
    journal = request(name, path + "/export")
    assert journal["events"][-1]["kind"] == "run_end"
    if expected == "interrupted":
        assert journal["run"]["summary"]["reason_code"] == "workspace_restarted"
    csrf = token(name)
    request(name, "/api/v1/runs", body=body, token=csrf, status=409)
    request(name, path + "/save", body={"approved": True}, token=csrf, status=409)
    assert request(name, "/api/v1/projects/lifecycle/revisions/1") == snapshot
    assert request(name, "/api/v1/projects/lifecycle") == snapshot
    assert len(request(name, "/api/v1/runs")) == count
    assert lock_inode(name) == inode


def main():
    docker("volume", "create", VOLUME)
    names = [TAG + "-" + suffix for suffix in ("native", "term", "kill", "reopen", "save-crash", "save-reopen")]
    try:
        name = start("native", "complete")
        csrf = token(name)
        created = request(name, "/api/v1/projects", body={
            "project_id": "lifecycle", "name": "Disposable native lifecycle project",
            "capture_mode": "detailed"}, token=csrf)
        assert created["status"] == "committed"
        body = plan_body()
        rid = submit(name, csrf, body)
        assert submit(name, csrf, body) == rid
        path = "/api/v1/runs/" + rid
        def completed():
            value = request(name, path)
            return value if value["result"] is not None and not value["live_pending"] else None
        detail = until(completed, timeout=60)
        live = detail["result"]
        assert live["status"] == "complete" and detail["save_available"]
        assert request(name, "/api/v1/projects/lifecycle")["revision"] == 0
        request(name, path + "/save", body={"approved": 1}, token=csrf, status=422)
        saved = request(name, path + "/save", body={"approved": True}, token=csrf)
        assert saved["status"] == "committed" and saved["revision"] == 1
        snapshot = request(name, "/api/v1/projects/lifecycle/revisions/1")
        planning = request(name, path + "/export")
        saving = request(name, "/api/v1/runs/" + saved["journal_run_id"] + "/export")
        assert verify_saved(snapshot, live, planning, saving, critic=True, rag=True)["revision"] == 1
        recorded = request(name, path + "/recorded-result")
        assert recorded["provenance"] == "recorded"
        request(name, path + "/save", body={"approved": True}, token=csrf, status=409)
        assert len(request(name, "/api/v1/runs")) == 3
        inode = lock_inode(name)
        stop(name)
        print("Actual native SDK/RAG/Critic/MCP save and duplicate rejection passed (synthetic provider).", flush=True)

        term = start("term", "blocked")
        assert request(term, path)["save_available"] is False
        assert request(term, path + "/recorded-result") == recorded
        request(term, path + "/save", body={"approved": True}, token=token(term), status=409)
        term_rid, term_body = active(term, token(term))
        stop(term)
        kill = start("kill", "blocked")
        assert_recovered(kill, term_rid, term_body, "cancelled", snapshot, 4, inode)
        kill_rid, kill_body = active(kill, token(kill))
        stop(kill, force=True)
        reopened = start("reopen", "blocked")
        assert_recovered(reopened, kill_rid, kill_body, "interrupted", snapshot, 5, inode)
        assert not docker("exec", reopened, "test", "-f", "/tmp/provider-entered", check=False).returncode == 0
        assert request(reopened, path + "/recorded-result") == recorded
        stop(reopened)
        print("Active SIGTERM cancelled, SIGKILL reconciled as interrupted; no replay, no stale save authority, immutable revision and stable lease retained.", flush=True)

        # A separate project keeps the previous immutable revision unchanged.
        crash = start("save-crash", "save-crash")
        csrf = token(crash)
        created = request(crash, "/api/v1/projects", body={
            "project_id": "save-crash", "name": "Disposable write interruption",
            "capture_mode": "detailed"}, token=csrf)
        assert created["status"] == "committed"
        body = plan_body("save-crash")
        rid = submit(crash, csrf, body)
        crash_path = "/api/v1/runs/" + rid

        def ready_to_save():
            value = request(crash, crash_path)
            return value if value["save_available"] and not value["live_pending"] else None
        accepted = until(ready_to_save, timeout=60)["result"]
        headers = {"Origin": "http://127.0.0.1:8501", "Content-Type": "application/json",
                   "X-PlanForge-CSRF": csrf}
        # Run the actual HTTP consent command concurrently; no retry on lost reply.
        with subprocess.Popen(["docker", "exec", crash, "/opt/venv/bin/python", "-c", CLIENT,
                               json.dumps(["POST", crash_path + "/save", {"approved": True}, headers])],
                              env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as caller:
            try:
                until(lambda: docker("exec", crash, "test", "-f", "/tmp/save-committed",
                                     check=False).returncode == 0)
                # Independent read-only DB inspection while the native reply is held.
                committed = json.loads(docker("exec", crash, "/opt/venv/bin/python", "-c",
                    "import json; from planforge.config import Settings; "
                    "from planforge.memory import ProjectRepository; "
                    "print(json.dumps(ProjectRepository.from_settings(Settings.from_env({}),read_only=True).get('save-crash')))").stdout)
                assert committed["revision"] == 1 and committed["run_id"] == rid
                assert all(committed[field] == accepted[field] for field in
                           ("requirements", "assumptions", "architecture", "tasks",
                            "deferred_requirements", "decisions", "knowledge_sources"))
                stop(crash, force=True)
            finally:
                if caller.poll() is None:
                    caller.terminate()
                    caller.wait(timeout=10)
        after = start("save-reopen")
        assert lock_inode(after) == inode
        assert request(after, "/api/v1/projects/save-crash") == committed
        assert request(after, "/api/v1/projects/save-crash/revisions/0")["run_id"] is None
        assert request(after, "/api/v1/projects/lifecycle/revisions/1") == snapshot
        operations = request(after, "/api/v1/runs?project_id=save-crash")
        assert len(operations) == 3
        save_rows = [row for row in operations if row["operation"] == "save_project_plan"]
        assert len(save_rows) == 1 and save_rows[0]["state"] == "interrupted"
        assert save_rows[0]["parent_run_id"] == rid
        interrupted = request(after, "/api/v1/runs/" + save_rows[0]["run_id"] + "/export")
        assert interrupted["events"][-1]["kind"] == "run_end"
        assert interrupted["run"]["summary"]["reason_code"] == "workspace_restarted"
        # Journal must not invent a successful response or committed outcome.
        assert not any(e["kind"] == "tool_result" for e in interrupted["events"])
        assert not request(after, crash_path)["save_available"]
        request(after, crash_path + "/save", body={"approved": True}, token=token(after), status=409)
        assert request(after, "/api/v1/projects/save-crash") == committed
        assert len(request(after, "/api/v1/runs?project_id=save-crash")) == 3
        stop(after)
        print("Real MCP commit before SIGKILL retained exactly once; unsettled journal interrupted, no replay or invented outcome.", flush=True)
    finally:
        for name in names:
            docker("rm", "-f", name, check=False)
        docker("volume", "rm", VOLUME, check=False)


if __name__ == "__main__":
    main()
