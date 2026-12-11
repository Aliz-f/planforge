"""CI-only whole-tree hygiene and packaging audit. Read tracked source only.

This is a deterministic repository consistency gate, not a secret scanner,
penetration test or exhaustive semantic review. No provider or Docker calls.
"""
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_SUFFIXES = (".sqlite", ".sqlite3", ".db", ".manager.lock", ".log",
                    ".zip", ".tar", ".tar.gz", ".jsonl", ".pem", ".key", ".p12", ".pfx")
BUNDLED_DEMO = {
    "data/planforge-demo-seed.tar.gz": "856566a852b988a8043caf9d1c102de91bd948338331fb81b960396c8abbb357",
    "data/planforge-demo-seed.tar.gz.sha256": "8700aece94f5cdf5820358296df60d9d4bc9513e0346cf70e0a388e26e9b43da",
}
PRIVATE_NAMES = {".npmrc", ".netrc", ".pypirc"}
IGNORE_PROBES = ("data/demo-copy/manifest.json", "data/demo-copy/project.sqlite3",
                 ".env", "frontend/.env.local", "local.sqlite", "local.sqlite-wal",
                 "execution.sqlite3.manager.lock", "review.zip", "private.jsonl",
                 "private.log", ".npmrc", "private.p12", "knowledge_base/imported/private.md",
                 "frontend/node_modules/example.js", "frontend/dist/index.html")


def tracked():
    raw = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
    entries = {}
    for entry in raw.decode("utf-8").split("\0"):
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        mode, _, stage = metadata.split()
        assert stage == "0" and name not in entries, "Unmerged tracked path"
        entries[name] = mode
    return entries


def private(path):
    name = path.name
    if path.as_posix() == ".env.example" or path.as_posix() in BUNDLED_DEMO:
        return False
    return (name == ".env" or name.startswith(".env.") or name in PRIVATE_NAMES
            or name.endswith(PRIVATE_SUFFIXES)
            or name == "planforge-demo-seed.tar.gz.sha256"
            or re.search(r"\.(?:sqlite3?|db)-(?:wal|shm|journal)$", name)
            or path.parts[0] in {"data", "logs", "outputs"} and path.as_posix() != "data/.gitkeep"
            or path.parts[:2] in {("knowledge_base", "imported"), ("frontend", "node_modules"),
                                  ("frontend", "dist")}
            or ".ssh" in path.parts)


def main():
    entries = tracked()
    assert entries, "No tracked repository files"
    for name, mode in entries.items():
        path = PurePosixPath(name)
        assert not private(path), "Private/generated path tracked: " + name
        assert mode in {"100644", "100755"}, "Unexpected tracked mode: " + name
    for name, expected in BUNDLED_DEMO.items():
        assert entries.get(name) == "100644", "Missing or unexpected bundled demo file: " + name
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, "Bundled demo checksum mismatch: " + name
        assert subprocess.run(["git", "check-ignore", "-q", "--no-index", name],
                              cwd=ROOT).returncode == 1, "Bundled demo file is ignored: " + name
    assert entries.get("start.sh") == "100755"
    for probe in IGNORE_PROBES:
        assert subprocess.run(["git", "check-ignore", "-q", "--no-index", probe],
                              cwd=ROOT).returncode == 0, "Private output not ignored: " + probe
    documentation = {"planforge/README.md", "planforge/api/README.md"}
    runtime = [name for name in entries if name.startswith("planforge/") and name not in documentation]
    for name in runtime:
        assert re.fullmatch(r"planforge/(?:api/)?[^/]+\.py", name), "Review runtime allowlist: " + name
    dockerfile = (ROOT / "Dockerfile").read_text()
    for line in ("COPY planforge/*.py ./planforge/", "COPY planforge/api/*.py ./planforge/api/",
                 "COPY prompts/*.md ./prompts/", "USER 10001:10001"):
        assert line in dockerfile, "Runtime allowlist drift"
    assert not re.search(r"(?m)^COPY\s+(?:\.|data|\.env|scripts)(?:\s|/)", dockerfile)
    docs = [name for name in entries if name.startswith("knowledge_base/") and name.endswith(".md")
            and name != "knowledge_base/README.md"]
    assert len(docs) == 15, "Review curated corpus inventory and image smoke test"
    for name in docs:
        folder = PurePosixPath(name).parent.as_posix()
        assert f"COPY {folder}/*.md ./{folder}/" in dockerfile, "Unpackaged curated document: " + name
    python = [name for name in entries if name.endswith(".py")]
    for name in python:
        compile((ROOT / name).read_bytes(), name, "exec")
    subprocess.run(["bash", "-n", str(ROOT / "start.sh")], check=True)
    print(f"Tracked inventory: {len(entries)} files; {len(python)} Python sources compile; "
          f"{len(runtime)} packaged runtime modules; {len(docs)} reviewed knowledge documents; "
          "bundled demo digests, private-path, Git-ignore and startup syntax checks passed.")


if __name__ == "__main__":
    main()
