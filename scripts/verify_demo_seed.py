"""Verify the existing owner-reviewed five-project seed on disposable copies.

No generation, live receipt, provider call, or write to the source seed. This
checks consistency and recorded evidence, not authenticity or release permission.
Run only on trusted, quiescent local seed files.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import tempfile

from planforge.config import ROOT, load_settings
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from planforge.safety import contains_configured_secret
from scripts.generate_demo_samples import (
    SAMPLES, SEED_FILES, local_settings, plan_artifact, provider_timeout_attempt,
    sha256_file, verify_attempt, verify_project_set,
)
from scripts.web5_owner_acceptance import (
    AcceptanceError, check_journal, digest, payload, require, successful_tool,
    verify_saved,
)

EXPECTED = {s.id: s.revisions for s in SAMPLES}
MAX_MANIFEST = 16 * 1024 * 1024
MAX_DATABASE = 2 * 1024**3
# High-confidence patterns only; a human still reviews all content/free pages.
LIKELY_KEY = re.compile(rb"(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [^-\r\n]{0,40}PRIVATE KEY-----)")


def regular(path, limit):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and path.resolve() == path and 0 < info.st_size <= limit,
            "Unsafe or oversized seed file")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate manifest key")
        result[key] = value
    return result


def read_manifest(source):
    source = source.absolute()
    require(source.is_dir() and source.resolve() == source, "Unsafe seed directory")
    path = source / "manifest.json"
    regular(path, MAX_MANIFEST)
    manifest = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    report = manifest["report"]
    require(type(manifest["version"]) is int and manifest["version"] == 1
            and manifest["status"] == report["status"] == "complete"
            and report["restart_read_verified"] is True
            and report["target_revisions"] == EXPECTED
            and report["batch_approval"] == "explicit --approve-demo-saves"
            and set(manifest["sha256"]) == set(SEED_FILES)
            and all(isinstance(v, str) and re.fullmatch(r"[a-f0-9]{64}", v)
                    for v in manifest["sha256"].values()),
            "Not the complete owner demo manifest")
    return manifest


def discover(data):
    require(data.is_dir() and data.resolve() == data, "Demo data root unavailable")
    candidates = []
    for folder in sorted(data.glob("demo-samples-*")):
        seed = folder / "seed"
        try:
            read_manifest(seed)
        except (AcceptanceError, OSError, ValueError, KeyError, TypeError):
            continue
        candidates.append(seed)
    return candidates


def checked_sources(source, manifest):
    for name in SEED_FILES:
        path = source / name
        regular(path, MAX_DATABASE)
        require(not any((source / (name + suffix)).exists()
                        or (source / (name + suffix)).is_symlink()
                        for suffix in ("-wal", "-shm", "-journal")),
                "Seed has SQLite sidecars; stop the app and use the original backup pair")
        require(sha256_file(path) == manifest["sha256"][name], "Seed checksum mismatch")


def inspect_sqlite(folder):
    expected_rows = {(pid, rev) for pid, latest in EXPECTED.items()
                     for rev in range(latest + 1)}
    for name, tables in (
        (SEED_FILES[0], {"projects", "project_revisions"}),
        (SEED_FILES[1], {"runs", "events", "artifacts", "managed_runs"}),
    ):
        path = folder / name
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                    and not db.execute("PRAGMA foreign_key_check").fetchall(),
                    "Seed SQLite integrity or foreign keys failed")
            require({r[0] for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )} == tables, "Unexpected or missing seed tables")
            require(not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')"
            ).fetchone(), "Unexpected seed trigger or view")
            if name == SEED_FILES[0]:
                require(set(db.execute("SELECT project_id,revision FROM project_revisions"))
                        == expected_rows, "Extra or missing immutable revisions")


def verify_creation(journal, pid, rid):
    check_journal(journal, rid, pid)
    row = journal["run"]
    require(row["parent_run_id"] is None
            and row["settings_snapshot"].get("operation") == "create_project"
            and row["settings_snapshot"].get("provider") == "none"
            and successful_tool(journal, "create_project"),
            "Native creation linkage missing")
    events = journal["events"]
    require(any(e["kind"] == "feedback" and e["actor"] == "user"
                and e["status"] == "accepted"
                and payload(e).get("stage") == "project_consent"
                and payload(e).get("approved") is True
                and payload(e).get("operation") == "create_project" for e in events)
            and any(e["kind"] == "tool_result"
                    and payload(e).get("protocol") == "mcp_stdio"
                    and payload(e).get("tool_name") == "create_project" for e in events)
            and any(e["kind"] == "feedback" and e["status"] == "ok"
                    and payload(e).get("stage") == "project_operation_outcome"
                    and payload(e).get("status") == "committed"
                    and payload(e).get("revision") == 0 for e in events),
            "Native creation consent or committed outcome missing")


def verify_recorded_plan(record, planning, saving, evidence, *, model):
    row = planning["run"]
    artifact = plan_artifact(planning)
    require(artifact["redactions"] == artifact["omissions"] == 0
            and artifact["validation_status"] == "accepted"
            and row["settings_snapshot"].get("provider") == "lehmus"
            and row["settings_snapshot"].get("model") == model
            and row["settings_snapshot"].get("operation") is None
            and row["settings_snapshot"].get("critic_enabled") is True,
            "Exact unmodified recorded Lehmus plan unavailable")
    live = artifact["payload"]
    observed = verify_saved(record, live, planning, saving, critic=True, rag=False)
    observed["native_rag_observed"] = bool(live.get("knowledge_sources")) and successful_tool(
        planning, "search_knowledge")
    require(all(evidence.get(k) == v for k, v in observed.items()),
            "Recorded acceptance differs from manifest")
    return observed


def verify_staged(folder, manifest, *, secret=""):
    """Read/verify a private disposable copy; JournalStore may touch the copy."""
    inspect_sqlite(folder)
    report = manifest["report"]
    settings = local_settings(folder, live=False)
    verify_project_set(settings, report)
    repo = ProjectRepository.from_settings(settings, read_only=True)
    store = JournalStore.from_settings(settings)
    known = set()
    states = Counter()
    accepted = rag = 0

    def remember(rid):
        require(rid not in known, "Duplicate journal identity")
        known.add(rid)

    def check_secret(value):
        require(not contains_configured_secret(value, secret),
                "Configured credential detected; do not distribute")

    check_secret(manifest)
    for project in report["projects"]:
        pid = project["id"]
        sample = next(s for s in SAMPLES if s.id == pid)
        require(project["name"] == sample.name
                and project["target_revision"] == EXPECTED[pid],
                "Unexpected demo project metadata")
        rid = project["creation_run_id"]
        remember(rid)
        creation = store.export_run(rid)
        verify_creation(creation, pid, rid)
        completed = {}
        for attempt in project["attempts"]:
            rid = attempt["run_id"]
            remember(rid)
            verify_attempt(store, attempt, pid)
            journal = store.export_run(rid)
            row, events = journal["run"], journal["events"]
            require(row["settings_snapshot"].get("provider") == "lehmus"
                    and row["settings_snapshot"].get("model") == report["model"]
                    and row["capture_mode"] == "detailed"
                    and bool(events) and events[-1]["kind"] == "run_end"
                    and [e["seq"] for e in events] == list(range(1, len(events) + 1))
                    and all(e["run_id"] == rid for e in events),
                    "Incomplete recorded planning evidence")
            states[attempt["state"]] += 1
            if attempt["state"] == "completed":
                require(attempt["revision"] not in completed, "Multiple accepted attempts for revision")
                completed[attempt["revision"]] = rid
            elif attempt["state"] == "failed":
                require(provider_timeout_attempt(attempt), "Unexpected failed attempt")
        require(set(completed) == set(range(1, EXPECTED[pid] + 1)),
                "Completed attempts do not match revision count")
        for item in project["snapshots"]:
            rev = item["revision"]
            record = repo.get_revision(pid, rev)
            require(record["name"] == sample.name and digest(record) == item["sha256"],
                    "Snapshot differs from manifest")
            check_secret(record)
            if not rev:
                continue
            evidence = project["accepted"][rev - 1]
            require(record["run_id"] == completed[rev] == evidence["planning_run_id"],
                    "Accepted revision is not its exact completed attempt")
            remember(evidence["save_run_id"])
            observed = verify_recorded_plan(record, store.export_run(completed[rev]),
                                            store.export_run(evidence["save_run_id"]),
                                            evidence, model=report["model"])
            accepted += 1
            rag += int(observed["native_rag_observed"])
    rows = store.list_runs(limit=100)
    health = store.health()
    require(states == Counter(completed=14, incomplete=1, failed=1)
            and accepted == 14 and rag > 0
            and len(known) == len(rows) == health["runs"] == 35
            and {r["run_id"] for r in rows} == known,
            "Seed does not match the reviewed 35-record demo batch")
    for row in rows:
        check_secret(store.export_run(row["run_id"]))
    now = datetime.now(timezone.utc)
    ends = [datetime.fromisoformat(r["ended_at"]) for r in rows]
    require(all(t.tzinfo is not None for t in ends), "Missing journal timestamps")
    return {"projects": 5, "accepted_plans": accepted, "immutable_snapshots": 19,
            "critic_approvals": accepted, "planning_attempts": sum(states.values()),
            "journal_records": len(rows), "rag_observed_plans": rag,
            "journal_used_bytes": health["used_bytes"],
            "journal_charged_bytes": health["charged_bytes"],
            "journal_physical_bytes": health["physical_db_bytes"],
            "oldest_ended_at": min(ends).isoformat(),
            "records_older_than_30_days": sum(t < now - timedelta(days=30) for t in ends),
            "records_older_than_365_days": sum(t < now - timedelta(days=365) for t in ends),
            "configured_key_check": bool(secret)}


def raw_review(path, secret):
    # Scan raw bytes as well as decoded records; this is deliberately not a
    # comprehensive DLP scan or proof that deleted/free pages are safe.
    variants = [v.encode("utf-8") for v in {
        secret, json.dumps(secret, ensure_ascii=True)[1:-1],
        json.dumps(secret, ensure_ascii=False)[1:-1]} if v]
    overlap = max([256, *(len(v) for v in variants)])
    tail = b""
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            window = tail + chunk
            require(not any(v in window for v in variants),
                    "Configured credential detected in seed bytes")
            require(not LIKELY_KEY.search(window), "Possible credential in seed bytes; review privately")
            tail = window[-overlap:]


def verify_seed(source, *, secret=""):
    source = source.absolute()
    manifest = read_manifest(source)
    manifest_hash = sha256_file(source / "manifest.json")
    checked_sources(source, manifest)
    raw_review(source / "manifest.json", secret)
    with tempfile.TemporaryDirectory(prefix="planforge-seed-check-") as temp:
        folder = Path(temp)
        for name in SEED_FILES:
            dest = folder / name
            shutil.copyfile(source / name, dest)
            dest.chmod(0o600)
            require(sha256_file(dest) == manifest["sha256"][name], "Copied seed checksum mismatch")
            raw_review(dest, secret)
        summary = verify_staged(folder, manifest, secret=secret)
    checked_sources(source, manifest)
    require(sha256_file(source / "manifest.json") == manifest_hash, "Manifest changed during verification")
    return {**summary, "manifest_sha256": manifest_hash,
            "database_sha256": manifest["sha256"], "source_unchanged": True,
            "redistribution_approved": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--seed", type=Path, help="Explicit trusted complete seed directory")
    parser.add_argument("--check-configured-key", action="store_true",
                        help="Also scan for the locally configured key; never prints it")
    args = parser.parse_args(argv)
    try:
        if args.seed is None:
            candidates = discover(ROOT / "data")
            if len(candidates) != 1:
                print("Expected exactly one completed manifest; select explicitly with --seed.")
                for path in candidates:
                    print(path)
                return 1
            source = candidates[0]
        else:
            source = args.seed.absolute()
        secret = load_settings().api_key if args.check_configured_key else ""
        if args.check_configured_key:
            require(bool(secret), "No configured key available for requested check")
        summary = verify_seed(source, secret=secret)
        print("Verified local seed:", source)
        print(json.dumps(summary, indent=2, sort_keys=True))
        print("Human privacy/licensing/redistribution review still required. Do not share raw databases.")
        return 0
    except (Exception, KeyboardInterrupt) as exc:
        # Fixed verifier errors only; never dump raw source, payloads or exceptions.
        print("Seed verification failed:", str(exc) if isinstance(exc, AcceptanceError) else type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
