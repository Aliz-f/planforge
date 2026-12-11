"""Read-only owner-local verification of the original demo after Docker recreation.

Read the independently pinned original seed on private copies. Compare every
snapshot and exported journal through loopback HTTP. Never make a POST, print
payloads, inspect credentials, mutate the seed, or contact the provider.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import shutil
import tempfile

from planforge.config import Settings
from planforge.demo_bootstrap import MANIFEST_SHA256
from planforge.demo_evidence import AcceptanceError, require
from planforge.demo_samples import SEED_FILES, sha256_file
from planforge.demo_seed import EXPECTED, checked_sources, read_manifest
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from scripts.web5_owner_acceptance import api, read


def check_readback(repo, store, get):
    require(get("/projects") == repo.list(), "Project list differs from reviewed seed")
    expected = {p["id"]: p["revision"] for p in repo.list()}
    require(expected == EXPECTED, "Unexpected original project set")
    count = 0
    for pid, latest in expected.items():
        require(get("/projects/" + pid) == repo.get(pid), "Latest snapshot differs")
        for rev in range(latest + 1):
            require(get(f"/projects/{pid}/revisions/{rev}") == repo.get_revision(pid, rev),
                    "Immutable revision differs")
            count += 1
    rows = store.list_runs(limit=100)
    known = {row["run_id"] for row in rows}
    require(len(known) == 35 and {row["run_id"] for row in get("/runs")} == known,
            "Journal identity set differs")
    for row in rows:
        path = "/runs/" + row["run_id"]
        detail = get(path)
        require(detail["result"] is None and not detail["live_pending"]
                and not detail["save_available"] and not detail["operation_settlement_unknown"],
                "Historical run unexpectedly has live authority")
        require(get(path + "/export") == store.export_run(row["run_id"]),
                "Historical journal differs")
    require(count == 19, "Unexpected immutable revision count")
    return {"projects": len(expected), "immutable_snapshots": count, "journal_records": len(known),
            "historical_save_authority": False}


def verify(source, port):
    source = source.absolute()
    manifest = read_manifest(source)
    require(sha256_file(source / "manifest.json") == MANIFEST_SHA256,
            "Original manifest identity differs")
    checked_sources(source, manifest)
    require(read(port, "/health") == {"ready": True}, "Local workspace not ready")
    status = api(port, "/workspace")
    require(status["idle"] and not status["credential_configured"], "Use idle no-key demo for readback")
    with tempfile.TemporaryDirectory(prefix="planforge-readback-") as temp:
        folder = Path(temp)
        for name in SEED_FILES:
            dest = folder / name
            shutil.copyfile(source / name, dest)
            dest.chmod(0o600)
            require(sha256_file(dest) == manifest["sha256"][name], "Seed copy checksum differs")
        settings = replace(Settings.from_env({}), db_path=folder / SEED_FILES[0],
                           journal_db_path=folder / SEED_FILES[1])
        summary = check_readback(ProjectRepository.from_settings(settings, read_only=True),
                                 JournalStore.from_settings(settings), lambda path: api(port, path))
    checked_sources(source, manifest)
    require(sha256_file(source / "manifest.json") == MANIFEST_SHA256, "Original manifest changed")
    require(api(port, "/workspace")["idle"], "Workspace became active during readback")
    return {**summary, "manifest_sha256": MANIFEST_SHA256, "source_unchanged": True,
            "provider_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    try:
        require(1024 <= args.port <= 65535, "Invalid loopback port")
        print(json.dumps(verify(args.seed, args.port), indent=2, sort_keys=True))
    except (Exception, KeyboardInterrupt) as exc:
        print("Readback blocked:", str(exc) if isinstance(exc, AcceptanceError) else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
