"""Disposable Compose acceptance; never run against an existing user volume."""
import http.client
import json
import os
import subprocess
import uuid

PROJECT = "planforge-ci-" + uuid.uuid4().hex[:12]
PORT = 18501
ENV = {key: value for key, value in os.environ.items()
       if not key.startswith(("LEHMUS_", "PLANFORGE_", "COMPOSE_"))}
ENV.update(PLANFORGE_UI_PORT=str(PORT), LEHMUS_API_KEY="")
COMPOSE = ["docker", "compose", "--env-file", "/dev/null", "-p", PROJECT]


def command(args, *, check=True, timeout=120):
    return subprocess.run(args, env=ENV, check=check, timeout=timeout,
                          text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def compose(*args):
    return command([*COMPOSE, *args]).stdout.strip()


def inspect(container):
    return json.loads(command(["docker", "inspect", container]).stdout)[0]


def request(path, *, method="GET", body=None, headers=None, status=200):
    connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=35)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        data = response.read()
        assert response.status == status, (path, response.status, status)
        return json.loads(data)
    finally:
        connection.close()


def identity(container):
    return command(["docker", "exec", container, "/opt/venv/bin/python", "-c",
        "from pathlib import Path; import os,stat; "
        "p=Path('/app/data'); assert os.getuid()==10001; "
        "assert all(stat.S_IMODE((p/n).stat().st_mode)==0o600 for n in "
        "('planforge.sqlite3','execution.sqlite3','execution.sqlite3.manager.lock')); "
        "print((p/'execution.sqlite3.manager.lock').stat().st_ino)"]).stdout.strip()


def main():
    server = command(["docker", "version", "--format", "{{.Server.Version}}"]).stdout.strip()
    assert int(server.split(".")[0]) >= 28, "Docker Engine 28+ required for localhost publishing"
    competitor = PROJECT + "-competitor"
    try:
        compose("up", "-d", "--no-build", "--wait", "--wait-timeout", "90")
        first = compose("ps", "-q", "planforge")
        state = inspect(first)
        host = state["HostConfig"]
        assert host["ReadonlyRootfs"] and host["Init"]
        assert host["CapDrop"] == ["ALL"]
        assert any("no-new-privileges" in item for item in host["SecurityOpt"])
        assert host["PortBindings"] == {f"{PORT}/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(PORT)}]}
        assert state["Config"]["User"] == "10001:10001"
        assert state["State"]["Health"]["Status"] == "healthy"
        assert f"PlanForge UI: Open http://127.0.0.1:{PORT} in your browser." in command(
            ["docker", "logs", first]).stdout
        volume = next(m for m in state["Mounts"] if m["Destination"] == "/app/data")
        assert volume["Type"] == "volume" and volume["Driver"] == "local" and volume["RW"]
        assert volume["Name"] == PROJECT + "_data"
        assert request("/health") == {"ready": True}
        request("/health", headers={"Host": f"evil.invalid:{PORT}"}, status=403)
        request("/health", headers={"Origin": "https://evil.invalid"}, status=403)
        workspace = request("/api/v1/workspace")
        assert workspace["credential_configured"] is False
        assert request("/api/v1/projects") == []
        body = json.dumps({"project_id": "compose-check", "name": "Disposable CI project",
                           "capture_mode": "detailed"})
        request("/api/v1/projects", method="POST", body=body,
                headers={"Content-Type": "application/json"}, status=403)
        created = request("/api/v1/projects", method="POST", body=body, headers={
            "Content-Type": "application/json", "Origin": f"http://127.0.0.1:{PORT}",
            "X-PlanForge-CSRF": workspace["csrf_token"]})
        assert created["status"] == "committed" and created["revision"] == 0
        snapshot = request("/api/v1/projects/compose-check/revisions/0")
        journal_path = "/api/v1/runs/" + created["journal_run_id"] + "/export"
        journal = request(journal_path)
        lock = identity(first)
        # Another owner on the same local volume must fail startup, not unlink
        # the lock or modify the first application's records.
        denied = command(["docker", "run", "--rm", "--name", competitor, "--network", "none",
                          "-v", volume["Name"] + ":/app/data", "planforge:local"],
                         check=False, timeout=35)
        assert denied.returncode != 0
        assert "Cannot open local execution workspace" in denied.stderr
        assert identity(first) == lock
        assert request(journal_path) == journal
        compose("stop")
        stopped = inspect(first)["State"]
        assert not stopped["Running"] and not stopped["OOMKilled"]
        assert stopped["ExitCode"] in (0, 143)
        logs = command(["docker", "logs", first]).stderr
        assert "Application shutdown complete" in logs
        compose("up", "-d", "--no-build", "--force-recreate", "--wait", "--wait-timeout", "90")
        second = compose("ps", "-q", "planforge")
        assert second != first
        assert identity(second) == lock
        assert request("/api/v1/projects/compose-check/revisions/0") == snapshot
        assert request(journal_path) == journal
        assert request("/api/v1/workspace")["csrf_token"] != workspace["csrf_token"]
        print("Compose local publication, health, nonroot hardening, native MCP creation, "
              "exclusive lease, graceful idle shutdown and both stores after recreation passed.")
    finally:
        command(["docker", "rm", "-f", competitor], check=False)
        # Only the randomly named disposable test project is removed.
        command([*COMPOSE, "down", "--volumes", "--remove-orphans"], check=False)


if __name__ == "__main__":
    main()
