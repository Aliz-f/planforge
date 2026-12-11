"""Owner-local, pinned demo initialization. Never regenerate or restore authority.

Only the original reviewed seed identity is accepted. A cooperating local
filesystem lease protects atomic directory publication. Existing data are
never overwritten, and ambiguous state requires manual operator review.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import stat
import sys

from planforge.config import ROOT, load_settings
from planforge.demo_evidence import AcceptanceError, require
from planforge.demo_samples import SEED_FILES, sha256_file
from planforge.demo_seed import checked_sources, read_manifest, verify_seed, unique, regular, MAX_DATABASE
from planforge.run_manager import WorkspaceLease

# Identity supplied by the owner after both offline verification runs passed.
# This is a local-use pin, not permission to redistribute the actual data.
MANIFEST_SHA256 = "c22f9e40e109eca6fb83dc51dab262dbba9062df839b13cdb937b82106161b61"
DESTINATION = "demo"
STAGING = ".demo-staging"
INIT_LOCK = ".demo-init.manager.lock"
MARKER = ".initialized.json"
LEASE = "execution.sqlite3.manager.lock"


def private_dir(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and path.resolve() == path
            and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700,
            "Demo volume or directory has unsafe ownership or mode")


def private_file(path, limit, *, empty=False):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and path.resolve() == path and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) == 0o600
            and (0 if empty else 1) <= info.st_size <= limit,
            "Demo workspace file missing or unsafe")


def sync_path(path, *, directory=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | (os.O_DIRECTORY if directory else 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def existing(destination, pin):
    private_dir(destination)
    marker_path = destination / MARKER
    private_file(marker_path, 4096)
    marker = json.loads(marker_path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(set(marker) == {"version", "manifest_sha256", "database_sha256"}
            and type(marker["version"]) is int and marker["version"] == 1
            and marker["manifest_sha256"] == pin
            and set(marker["database_sha256"]) == set(SEED_FILES)
            and all(isinstance(v, str) and len(v) == 64 and
                    all(c in "0123456789abcdef" for c in v) for v in marker["database_sha256"].values()),
            "Demo initialization marker differs from reviewed seed")
    # Original checksums are provenance only: live revisions and journal
    # entries legitimately mutate these DBs after the first launch.
    for name in SEED_FILES:
        private_file(destination / name, MAX_DATABASE)
    private_file(destination / LEASE, 4096, empty=True)
    allowed = {MARKER, LEASE, *SEED_FILES}
    for name in SEED_FILES:
        for suffix in ("-wal", "-shm", "-journal"):
            path = destination / (name + suffix)
            if path.exists() or path.is_symlink():
                private_file(path, MAX_DATABASE, empty=True)
                allowed.add(path.name)
    require({p.name for p in destination.iterdir()} == allowed,
            "Unexpected files in initialized demo workspace")
    return "existing"


def initialize(data, source, *, expected_pin=MANIFEST_SHA256, secret=""):
    data = data.absolute()
    source = source.absolute()
    private_dir(data)
    # Separate stable bootstrap lock: never unlink it. Runtime uses the
    # existing journal sibling lease inside the published directory.
    lock = WorkspaceLease(data / ".demo-init")
    lock.acquire()
    try:
        destination = data / DESTINATION
        staging = data / STAGING
        entries = {p.name for p in data.iterdir()}
        require(entries in ({INIT_LOCK}, {INIT_LOCK, DESTINATION}),
                "Unknown or partial demo volume; retain it and review manually")
        if DESTINATION in entries:
            return existing(destination, expected_pin)
        # Only a genuinely fresh volume can reach this branch.
        manifest = read_manifest(source)
        require(sha256_file(source / "manifest.json") == expected_pin,
                "Seed manifest is not the independently reviewed identity")
        checked_sources(source, manifest)
        staging.mkdir(mode=0o700)
        for name in (*SEED_FILES, "manifest.json"):
            target = staging / name
            with (source / name).open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
            target.chmod(0o600)
        # Verify the exact staged pair, using the same offline verifier as
        # the owner's CLI. It reads disposable copies, not staged originals.
        require(sha256_file(staging / "manifest.json") == expected_pin,
                "Staged manifest does not match reviewed identity")
        result = verify_seed(staging, secret=secret)
        require(result["manifest_sha256"] == expected_pin
                and result["database_sha256"] == manifest["sha256"]
                and result["source_unchanged"] is True,
                "Staged verification identity differs")
        checked_sources(source, manifest)
        require(sha256_file(source / "manifest.json") == expected_pin,
                "Source manifest changed")
        (staging / "manifest.json").unlink()
        # Precreate the exact stable runtime lock (no startup unlink).
        lease = WorkspaceLease(staging / SEED_FILES[1])
        lease.acquire()
        lease.release()
        marker = {"version": 1, "manifest_sha256": expected_pin,
                  "database_sha256": manifest["sha256"]}
        with (staging / MARKER).open("x", encoding="utf-8") as handle:
            json.dump(marker, handle, sort_keys=True, allow_nan=False)
            handle.write("\n")
        (staging / MARKER).chmod(0o600)
        existing(staging, expected_pin)
        for name in (*SEED_FILES, LEASE, MARKER):
            sync_path(staging / name)
        sync_path(staging, directory=True)
        require(not destination.exists() and not destination.is_symlink(),
                "Demo destination appeared during initialization")
        # Same-volume atomic publication under the cooperating bootstrap lock.
        # Do not use replace, delete or retry an uncertain publication.
        os.rename(staging, destination)
        sync_path(data, directory=True)
        return "initialized"
    finally:
        lock.release()


def main():
    os.umask(0o077)
    try:
        settings = load_settings()
        data = ROOT / "data"
        require(settings.db_path == data / DESTINATION / SEED_FILES[0]
                and settings.journal_db_path == data / DESTINATION / SEED_FILES[1],
                "Demo database paths do not match the initialized workspace")
        state = initialize(data, Path("/seed"), secret=settings.api_key)
        print("Owner-local demo workspace:", state, flush=True)
    except (Exception, KeyboardInterrupt) as exc:
        print("Demo initialization blocked:", str(exc) if isinstance(exc, AcceptanceError)
              else type(exc).__name__, file=sys.stderr, flush=True)
        return 1
    # No separate process owner and no provider calls during bootstrap.
    os.execv(sys.executable, [sys.executable, "-m", "planforge.api", "--serve-ui", "--container"])


if __name__ == "__main__":
    raise SystemExit(main())
