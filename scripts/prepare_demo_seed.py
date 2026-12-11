"""Prepare the pinned optional demo release on the host; no model calls.

The exact sample archive is bundled in data/; it is not an image layer.
Release retrieval remains a fallback for older checkouts.
The container independently verifies the original manifest and DB evidence.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REPO = "Aliz-f/planforge"
TAG = "demo-samples-v1"
ARCHIVE = "planforge-demo-seed.tar.gz"
ARCHIVE_SHA256 = "856566a852b988a8043caf9d1c102de91bd948338331fb81b960396c8abbb357"
MANIFEST_SHA256 = "c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{ARCHIVE}"
NAMES = ("manifest.json", "project.sqlite3", "execution.sqlite3")
MAX_ARCHIVE = 8 * 1024 * 1024
MAX_MEMBER = 32 * 1024 * 1024


class DemoError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise DemoError(message)


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def regular(path, limit):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and 0 < info.st_size <= limit, "Unsafe or oversized demo file")


def verify_directory(path, manifest_pin):
    require(path.is_dir() and path.resolve() == path, "Unsafe demo seed directory")
    require({p.name for p in path.iterdir()} == set(NAMES), "Unexpected demo seed contents")
    for name in NAMES:
        regular(path / name, MAX_MEMBER)
    require(digest(path / NAMES[0]) == manifest_pin, "Demo manifest checksum mismatch")
    manifest = json.loads((path / NAMES[0]).read_text(encoding="utf-8"))
    require(manifest.get("version") == 1 and manifest.get("status") == "complete"
            and set(manifest["sha256"]) == set(NAMES[1:]), "Unexpected demo manifest")
    for name in NAMES[1:]:
        require(digest(path / name) == manifest["sha256"][name], "Demo database checksum mismatch")


def extract_archive(archive, target, archive_pin, manifest_pin):
    regular(archive, MAX_ARCHIVE)
    require(digest(archive) == archive_pin, "Demo archive checksum mismatch")
    seen = set()
    with tarfile.open(archive, "r:gz") as source:
        for member in source:
            require(member.name in NAMES and member.name not in seen
                    and member.isfile() and 0 < member.size <= MAX_MEMBER,
                    "Unexpected, duplicate or unsafe demo archive member")
            seen.add(member.name)
            with source.extractfile(member) as inp, (target / member.name).open("xb") as out:
                shutil.copyfileobj(inp, out, length=1024 * 1024)
            (target / member.name).chmod(0o600)
    require(seen == set(NAMES), "Missing demo archive members")
    verify_directory(target, manifest_pin)


def download_with_gh(target):
    """Stream exactly one asset to a private file, with byte and time limits."""
    executable = shutil.which("gh")
    require(executable is not None,
            "Demo release unavailable. Publish the reviewed release or place its archive in data/")
    environment = {**os.environ, "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1"}
    # The GitHub CLI does not need the planning provider credential.
    environment.pop("LEHMUS_API_KEY", None)
    deadline = time.monotonic() + 120
    with target.open("xb") as out, subprocess.Popen(
            [executable, "release", "download", TAG, "--repo", REPO,
             "--pattern", ARCHIVE, "--output", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, env=environment) as process:
        try:
            count = 0
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                while True:
                    left = deadline - time.monotonic()
                    require(left > 0 and bool(selector.select(left)),
                            "Demo download exceeded time limit")
                    chunk = os.read(process.stdout.fileno(), 64 * 1024)
                    if not chunk:
                        break
                    count += len(chunk)
                    require(count <= MAX_ARCHIVE, "Demo download exceeds size limit")
                    out.write(chunk)
            left = deadline - time.monotonic()
            require(left > 0, "Demo download exceeded time limit")
            require(process.wait(timeout=left) == 0 and count > 0,
                    "Demo release unavailable. Authenticate gh or place the archive in data/")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def download(target):
    # Public release works without authentication. A private repository can
    # use the operator's already-authenticated gh CLI; never print its output.
    try:
        deadline = time.monotonic() + 120
        with urllib.request.urlopen(URL, timeout=30) as response, target.open("xb") as out:
            count = 0
            while chunk := response.read1(64 * 1024):
                require(time.monotonic() < deadline, "Demo download exceeded time limit")
                count += len(chunk)
                require(count <= MAX_ARCHIVE, "Demo download exceeds size limit")
                out.write(chunk)
        return
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError):
        if target.exists():
            target.unlink()
    download_with_gh(target)


def grant_read_access(path):
    require(shutil.which("setfacl") is not None,
            "Demo preparation requires setfacl (Linux acl package); use an explicit prepared seed otherwise")
    # Only the actual mounted seed directory/files need container access.
    # No world-readable files, chown, sudo or changes to the original archive.
    subprocess.run(["setfacl", "-m", "u:10001:rx", str(path)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["setfacl", "-m", "u:10001:r", *(str(path / n) for n in NAMES)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def configured_seed(root):
    value = os.environ.get("PLANFORGE_DEMO_SEED")
    if value is not None:
        return value or None
    # Support the old literal .env path without sourcing shell code or
    # exposing other settings. Complex dotenv expressions must be exported.
    dotenv = root / ".env"
    if not dotenv.is_file():
        return None
    values = []
    with dotenv.open(encoding="utf-8") as handle:
        for line in handle:
            match = re.match(r"^\s*(?:export\s+)?PLANFORGE_DEMO_SEED\s*=\s*(.*?)\s*$", line)
            if match:
                value = match[1]
                if value.startswith(("'", '"')):
                    require(len(value) >= 2 and value[-1] == value[0],
                            "Export PLANFORGE_DEMO_SEED explicitly for complex dotenv values")
                    value = value[1:-1]
                require(not any(c in value for c in "$\x60\\#\n\r"),
                        "Export PLANFORGE_DEMO_SEED explicitly for complex dotenv values")
                values.append(value)
    require(len(values) <= 1, "Duplicate PLANFORGE_DEMO_SEED in .env")
    return values[0] if values and values[0] else None


def prepare(root=ROOT, *, archive_pin=ARCHIVE_SHA256, manifest_pin=MANIFEST_SHA256,
            fetch=download, grant=grant_read_access):
    explicit = configured_seed(root)
    if explicit:
        path = (root / explicit).absolute()
        require(path.is_dir() and path.resolve() == path, "Configured demo seed directory unavailable")
        # Existing explicitly prepared seeds retain their old container gate.
        return path
    data = root / "data"
    data.mkdir(mode=0o700, exist_ok=True)
    require(data.is_dir() and data.resolve() == data, "Unsafe demo data directory")
    # Stable host-side lock. Never unlink it or overwrite an unknown cache.
    fd = os.open(data / ".demo-auto.manager.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "rb") as lock:
        info = os.fstat(lock.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and info.st_uid == os.getuid(), "Unsafe demo preparation lock")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise DemoError("Another demo preparation is active; retry when it has finished") from None
        cache = data / "demo-auto-seed"
        if cache.exists() or cache.is_symlink():
            verify_directory(cache, manifest_pin)
            return cache
        local = data / ARCHIVE
        with tempfile.TemporaryDirectory(prefix=".demo-download-", dir=data) as tmp:
            stage = Path(tmp)
            archive = local
            if not (local.exists() or local.is_symlink()):
                archive = stage / ARCHIVE
                fetch(archive)
            extracted = stage / "seed"
            extracted.mkdir(mode=0o700)
            extract_archive(archive, extracted, archive_pin, manifest_pin)
            grant(extracted)
            require(not cache.exists() and not cache.is_symlink(),
                    "Demo cache appeared during preparation; inspect it without deleting data")
            extracted.rename(cache)
            return cache


def main():
    os.umask(0o077)
    if sys.version_info < (3, 11):
        print("Demo preparation requires Python 3.11 or newer.", file=sys.stderr)
        return 1
    try:
        print(prepare())
        return 0
    except (DemoError, OSError, ValueError, KeyError, TypeError, tarfile.TarError,
            subprocess.SubprocessError) as exc:
        # Fixed messages only; do not dump dotenv, paths, response bodies or tokens.
        print("Demo preparation failed:", str(exc) if isinstance(exc, DemoError)
              else type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
