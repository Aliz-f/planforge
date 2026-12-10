"""Owner-authorized, isolated real-provider demo generation and offline seed installation.

No production data, fake traces, direct project writes, or replay of a save.
Run from the repository root; the existing manager and native MCP own every write.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sqlite3
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from planforge.config import ROOT, Settings, load_settings
from planforge.journal import new_id
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from planforge.run_manager import RunManager, RunOptions, WorkspaceLease
from planforge.safety import contains_configured_secret
from scripts.web5_owner_acceptance import (
    AcceptanceError, check_journal, digest, require, successful_tool, verify_saved,
)


@dataclass(frozen=True)
class Sample:
    id: str
    name: str
    initial: str
    additions: tuple[str, ...]
    first_hours: int = 35

    @property
    def revisions(self):
        return 0 if not self.initial else 1 + len(self.additions)


SAMPLES = (
    Sample("demo-01-empty", "Demo 01 · Empty project", "", ()),
    Sample("demo-02-tasks", "Demo 02 · Task manager",
           "Plan a small Python Flask and SQLite task manager. Must create and list tasks.",
           ("Add mandatory keyword search of tasks with tests.",)),
    Sample("demo-03-library", "Demo 03 · Library catalog",
           "Plan a small Python Flask and SQLite library catalog. Must add and list books.",
           ("Add mandatory book search by title.", "Add mandatory book lending and return status.")),
    Sample("demo-04-inventory", "Demo 04 · Inventory tracker",
           "Plan a small Python Flask and SQLite inventory tracker. Must register and list items.",
           ("Add mandatory stock adjustment with validation.",
            "Add mandatory low-stock alerts displayed in the application.",
            "Add mandatory CSV inventory export.")),
    Sample("demo-05-support", "Demo 05 · Support desk",
           "Plan a small Python Flask and SQLite support desk. Must create and list support tickets.",
           ("Add mandatory ticket priority and status management.",
            "Add mandatory ticket assignment to a support worker.",
            "Add mandatory search and filtering of tickets.",
            "Add mandatory summary of open and resolved tickets.")),
)
SEED_FILES = ("project.sqlite3", "execution.sqlite3")
MAX_ATTEMPTS = 2
DEMO_CONTEXT_CHARS = 32000
DEMO_ATTEMPT_TIMEOUT = 120
DEMO_RUN_TIMEOUT = 420


def request_for(sample, revision):
    if revision == 1:
        return (sample.initial + " Prefer a small modular monolith. Planning instructions "
                "(not product requirements): use concise prose and stable IDs, group related "
                "work into a few tasks, include validation/tests, retrieve relevant SQLite "
                "guidance, and cite only observed sources. Do not design a retrieval feature.")
    return ("Continue the selected saved project additively. Preserve every existing "
            "requirement ID, description and priority, decisions, architecture pattern, "
            "existing stack and covered tasks. Do not remove or renumber records. "
            + sample.additions[revision - 2] +
            " Create a new stable mandatory requirement and mapped implementation and "
            "test tasks, keeping previous scope and estimates. Keep new prose concise; "
            "planning instructions are not additional product requirements.")


def check_context(record, request, limit):
    # Match the existing model-facing MCP projection and orchestration budget.
    data = {k: v for k, v in record.items() if k not in ("knowledge_sources", "run_id")}
    if data["architecture"] is not None:
        data["architecture"] = {**data["architecture"], "source_ids": []}
    projected = json.dumps({"ok": True, "data": data, "error_code": None},
                           ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    remaining = limit - len(json.dumps({"request": request}, ensure_ascii=True))
    require(len(projected) <= remaining,
            f"Selected project memory needs {len(projected)} characters; only {remaining} available")


def verify_extension(before, after):
    require(before["id"] == after["id"] and after["revision"] == before["revision"] + 1,
            "Revision sequence mismatch")
    old = {r["id"]: r for r in before["requirements"]}
    new = {r["id"]: r for r in after["requirements"]}
    added = set(new) - set(old)
    require(all(new.get(k) == v for k, v in old.items())
            and bool(added)
            and added.issubset({r for t in after["tasks"] for r in t["requirement_ids"]}),
            "Continuation lost requirements or new coverage")
    require(set(before["decisions"]).issubset(after["decisions"])
            and before["architecture"]["pattern"] == after["architecture"]["pattern"]
            and set(before["architecture"]["stack"]).issubset(after["architecture"]["stack"]),
            "Continuation changed existing architecture or decisions")


def fresh_directory():
    data = ROOT / "data"
    require(not data.is_symlink() and data.resolve() == data, "Unsafe data root")
    data.mkdir(mode=0o700, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="demo-samples-", dir=data))


def private_json(path, value, secret=""):
    require(not contains_configured_secret(value, secret), "Configured credential detected; export blocked")
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=True, indent=2, allow_nan=False)
        handle.write("\n")


def sha256_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def export_journal(manager, folder, run_id, secret):
    journal = manager.store.export_run(run_id)
    private_json(folder / (run_id + ".json"), journal, secret)
    return journal


def plan_artifact(journal):
    summary = journal["run"]["summary"]
    ref = summary.get("metadata", summary).get("result_artifact_id")
    matches = [a for a in journal["artifacts"] if a["artifact_id"] == ref
               and a["kind"] == "plan_result"]
    require(len(matches) == 1 and matches[0]["omissions"] == 0,
            "Exact historical plan unavailable or omitted")
    return matches[0]


def provider_timeout_attempt(attempt):
    """Recognize only the recorded settled provider timeout, not arbitrary errors."""
    summary = attempt.get("summary") or {}
    metrics = summary.get("metrics") or {}
    return (attempt.get("state") == "failed"
            and summary.get("status") == "error"
            and summary.get("validation_valid") is False
            and metrics.get("provider_failure_code") == "provider_attempt_timeout"
            and metrics.get("transport_observed") is True
            and type(metrics.get("transport_errors")) is int
            and metrics["transport_errors"] > 0)


def resumable_attempt(attempt):
    return attempt.get("state") == "incomplete" or provider_timeout_attempt(attempt)


def verify_attempt(store, attempt, pid):
    row = store.get_run(attempt["run_id"])
    require(row is not None and row["project_id"] == pid
            and row["state"] == attempt["state"]
            and row["summary"] == attempt["summary"]
            and row.get("ended_at") is not None
            and row["journal_status"] != "failed"
            and row["settings_snapshot"].get("operation") is None
            and (row["state"] == "completed" or resumable_attempt(attempt)),
            "Planning attempt differs or is unsettled")
    if provider_timeout_attempt(attempt):
        journal = store.export_run(row["run_id"])
        require(row["outcome"] == "error" and journal["events"]
                and journal["events"][-1]["kind"] == "run_end"
                and any(e["kind"] == "provider_attempt_end" and e["status"] == "error"
                        and (e.get("payload") or {}).get("error_code") == "provider_attempt_timeout"
                        for e in journal["events"]),
                "Provider timeout lacks actual terminal transport evidence")


def verify_project_set(settings, report, *, partial=False):
    repo = ProjectRepository.from_settings(settings, read_only=True)
    expected = {s.id: s.revisions for s in SAMPLES}
    actual = {row["id"]: row["revision"] for row in repo.list()}
    if partial:
        ordered = [s.id for s in SAMPLES]
        ids = [p["id"] for p in report["projects"]]
        require(bool(ids) and ids == ordered[:len(ids)], "Invalid partial demo sequence")
        require(set(actual) == set(ids)
                and all(0 <= actual[p] <= expected[p] for p in ids)
                and all(actual[p] == expected[p] for p in ids[:-1]),
                "Partial project revisions differ")
        expected = actual
    require(actual == expected, "Demo project/revision totals differ")
    require({p["id"] for p in report["projects"]} == set(expected)
            and len(report["projects"]) == len(expected), "Manifest project identities differ")
    store = JournalStore.from_settings(settings)
    known_runs = set()
    for project in report["projects"]:
        pid = project["id"]
        revisions = project["snapshots"]
        require([r["revision"] for r in revisions] == list(range(expected[pid] + 1)),
                "Missing or unexpected manifest revision")
        require(len(project["accepted"]) == expected[pid], "Missing accepted-run evidence")
        require(repo.get(pid) == repo.get_revision(pid, expected[pid]), "Current snapshot mismatch")
        known_runs.add(project["creation_run_id"])
        creation = store.export_run(project["creation_run_id"])
        check_journal(creation, project["creation_run_id"], pid)
        require(successful_tool(creation, "create_project"), "Missing native creation evidence")
        for attempt in project["attempts"]:
            run_id = attempt["run_id"]
            require(run_id not in known_runs, "Duplicate planning attempt")
            known_runs.add(run_id)
            verify_attempt(store, attempt, pid)
        previous = None
        for record in revisions:
            snap = repo.get_revision(pid, record["revision"])
            require(digest(snap) == record["sha256"], "Immutable snapshot digest mismatch")
            if record["revision"] == 0:
                require(snap["run_id"] is None and not snap["requirements"] and not snap["tasks"],
                        "Initial revision must be empty")
                continue
            evidence = project["accepted"][record["revision"] - 1]
            require(evidence["revision"] == record["revision"]
                    and evidence["planning_run_id"] == snap["run_id"], "Wrong revision linkage")
            require(snap["run_id"] in known_runs
                    and evidence["save_run_id"] not in known_runs, "Invalid native run linkage")
            known_runs.add(evidence["save_run_id"])
            plan = store.export_run(snap["run_id"])
            save = store.export_run(evidence["save_run_id"])
            check_journal(plan, snap["run_id"], pid)
            check_journal(save, evidence["save_run_id"], pid)
            artifact = plan_artifact(plan)
            require(save["run"]["parent_run_id"] == snap["run_id"]
                    and successful_tool(save, "save_project_plan"), "Missing linked native save")
            # Verify additive snapshots again, not just stored digest claims.
            if previous is not None:
                verify_extension(previous, snap)
            previous = snap
    require(store.health()["runs"] == len(known_runs), "Unexpected or missing journal records")
    require({row["run_id"] for row in store.list_runs(limit=100)} == known_runs,
            "Journal identities do not match manifest")
    if not partial:
        require(len(known_runs) >= 33, "Missing retained demo journal records")


def local_settings(folder, *, live):
    settings = load_settings() if live else Settings.from_env({})
    # Only the existing tracked database guidance is used; imported or private
    # documents must not enter a portable demo seed.
    knowledge = ROOT / "knowledge_base" / "databases"
    if live:
        require(settings.api_key and settings.base_url == "https://api.lehmus-ai.oulu.fi/v1"
                and settings.api_mode == "chat_completions", "Configure official Lehmus locally")
        require(settings.journal_mode == "detailed", "Detailed capture is required for demo evidence")
        require(not knowledge.is_symlink() and knowledge.resolve() == knowledge
                and {p.name for p in knowledge.iterdir()} == {"sqlite.md", "postgresql.md"}
                and all(p.is_file() and not p.is_symlink() for p in knowledge.iterdir()),
                "Bundled database guidance is not the expected isolated corpus")
    # Dedicated demo workspace only: reserve enough bounded journal capacity
    # for 5 creates, up to 28 planning attempts, and 14 native saves.
    return replace(settings, db_path=folder / SEED_FILES[0],
                   journal_db_path=folder / SEED_FILES[1],
                   knowledge_dir=knowledge, auto_retry_run=False,
                   max_input_chars=DEMO_CONTEXT_CHARS,
                   provider_attempt_timeout_seconds=max(DEMO_ATTEMPT_TIMEOUT, settings.provider_attempt_timeout_seconds),
                   run_timeout_seconds=max(DEMO_RUN_TIMEOUT, settings.run_timeout_seconds),
                   journal_max_runs=max(100, settings.journal_max_runs),
                   journal_max_mib=max(1024, settings.journal_max_mib))


async def generate(settings, folder, report):
    review, journals = folder / "review", folder / "private-journals"
    review.mkdir(mode=0o700, exist_ok=True)
    journals.mkdir(mode=0o700, exist_ok=True)
    secret = settings.api_key
    async with RunManager(settings) as manager:
        require(not manager.recovered
                and {p["id"]: p["revision"] for p in manager.list_projects()}
                    == {p["id"]: p["snapshots"][-1]["revision"] for p in report["projects"]},
                "Demo workspace does not match verified progress")
        for sample in SAMPLES:
            project = next((p for p in report["projects"] if p["id"] == sample.id), None)
            out = review / sample.id
            if project is None:
                report["stage"] = sample.id + ":create"
                print(f"{sample.name}: creating revision 0", flush=True)
                operation = await manager.create_project(sample.id, sample.name, capture_mode="detailed")
                require(operation["status"] == "committed" and operation["revision"] == 0,
                        "Project creation not verified; no retry")
                creation = export_journal(manager, journals, operation["journal_run_id"], secret)
                check_journal(creation, operation["journal_run_id"], sample.id)
                require(successful_tool(creation, "create_project"), "Native create evidence missing")
                project = {"id": sample.id, "name": sample.name, "target_revision": sample.revisions,
                           "creation_run_id": operation["journal_run_id"],
                           "snapshots": [], "accepted": [], "attempts": []}
                report["projects"].append(project)
                out = review / sample.id
                out.mkdir(mode=0o700)
                baseline = manager.get_project(sample.id, 0)
                private_json(out / "revision-0.json", baseline, secret)
                project["snapshots"].append({"revision": 0, "sha256": digest(baseline)})
            else:
                baseline = manager.get_project(sample.id)
                require(baseline["revision"] == project["snapshots"][-1]["revision"],
                        "Resume baseline differs from verified snapshot")
                print(f"{sample.id}: retained revision {baseline['revision']}", flush=True)
            for revision in range(baseline["revision"] + 1, sample.revisions + 1):
                report["stage"] = f"{sample.id}:revision-{revision}:planning"
                print(f"{sample.id}: generating revision {revision}/{sample.revisions}", flush=True)
                request = request_for(sample, revision)
                check_context(baseline, request, settings.max_input_chars)
                prior_attempts = sum(a["revision"] == revision for a in project["attempts"])
                for attempt in range(1, MAX_ATTEMPTS + 1):
                    rid = manager.start(request,
                                        RunOptions(sample.first_hours + (revision - 1) * 20,
                                                   critic_enabled=True, capture_mode="detailed",
                                                   project_id=sample.id), new_id())
                    observed = await manager.wait(rid)
                    require(observed.run["run_id"] == rid, "Unexpected recovery successor")
                    journal = export_journal(manager, journals, rid, secret)
                    project["attempts"].append({"revision": revision, "attempt": prior_attempts + attempt,
                                                "run_id": rid, "state": journal["run"]["state"],
                                                "summary": journal["run"]["summary"]})
                    live = observed.result
                    if live["status"] == "complete":
                        require(manager.save_available(rid), "Native live save receipt unavailable")
                        break
                    # Only a settled incomplete plan may be tried again; never
                    # repeat transport failures, saves, uncertain writes, or a stale baseline.
                    if provider_timeout_attempt(project["attempts"][-1]):
                        raise AcceptanceError("Provider attempt timed out; check VPN/provider and explicitly resume the verified batch")
                    require("memory_context_too_large" not in live.get("reason", ""),
                            "Selected project exceeds configured demo memory budget")
                    require(live["status"] == "incomplete"
                            and journal["run"]["state"] == "incomplete"
                            and not journal["run"]["summary"].get("metrics", {}).get("provider_failure_code")
                            and manager.workspace_idle()
                            and manager.get_project(sample.id) == baseline
                            and attempt < MAX_ATTEMPTS,
                            "Planning did not complete; partial evidence retained")
                    print("  Incomplete plan; one authorized fresh planning attempt.", flush=True)
                require(live["project_id"] == sample.id and live["base_revision"] == revision - 1
                        and manager.get_project(sample.id) == baseline
                        and live["validation"]["valid"] is True
                        and (live.get("critic_review") or {}).get("verdict") == "approve",
                        "Accepted candidate or base revision mismatch")
                artifact = plan_artifact(journal)
                private_json(out / f"revision-{revision}-recorded-plan.json", artifact, secret)
                if revision > 1:
                    verify_extension(baseline, {**live, "id": sample.id, "revision": revision})
                report["stage"] = f"{sample.id}:revision-{revision}:save"
                # Explicit invocation flag authorizes only this isolated, fixed
                # synthetic batch; manager still checks the exact native receipt.
                saved = await manager.save_project_plan(rid, approved=True)
                require(saved["status"] == "committed" and saved["revision"] == revision,
                        "Native save not verified; never replay")
                saving = export_journal(manager, journals, saved["journal_run_id"], secret)
                current = manager.get_project(sample.id)
                evidence = verify_saved(current, live, journal, saving, critic=True, rag=False)
                evidence["native_rag_observed"] = bool(live.get("knowledge_sources")) and successful_tool(journal, "search_knowledge")
                if revision > 1:
                    verify_extension(baseline, current)
                for previous in project["snapshots"]:
                    require(digest(manager.get_project(sample.id, previous["revision"])) == previous["sha256"],
                            "Prior immutable revision changed")
                private_json(out / f"revision-{revision}.json", current, secret)
                project["snapshots"].append({"revision": revision, "sha256": digest(current)})
                project["accepted"].append(evidence)
                baseline = current
                print(f"  Committed revision {revision} · run {rid}", flush=True)
    report["stage"] = "restart-verification"
    verify_project_set(settings, report)
    require(any(e["native_rag_observed"] for p in report["projects"] for e in p["accepted"]),
            "No accepted native RAG evidence in the demo batch")
    report["restart_read_verified"] = True


def sqlite_backup(source, target):
    require(source.is_file() and not source.is_symlink() and not target.exists(),
            "Invalid seed database source or destination")
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as src:
        with sqlite3.connect(target) as dst:
            src.backup(dst)
            require(dst.execute("PRAGMA quick_check").fetchall() == [("ok",)],
                    "Seed SQLite integrity check failed")


def resume_demo(source, folder, settings):
    """Fork a verified settled partial batch; never write into the original."""
    source = source.absolute()
    require(source.parent == ROOT / "data" and source.name.startswith("demo-samples-")
            and source.is_dir() and source.resolve() == source,
            "Resume requires an original isolated data/demo-samples-* directory")
    summary = source / "review" / "summary.json"
    require(summary.is_file() and not summary.is_symlink()
            and summary.resolve() == summary and summary.stat().st_size <= 16 * 1024 * 1024,
            "Partial summary unavailable")
    report = json.loads(summary.read_text(encoding="utf-8"))
    require(report["version"] == 1 and report["status"] == "partial"
            and report["stage"].endswith(":planning")
            and report["model"] == settings.model
            and report["target_revisions"] == {s.id: s.revisions for s in SAMPLES},
            "Resume requires the same model and a settled partial planning stage")
    last = report["projects"][-1]
    require(last["snapshots"] and last["attempts"]
            and resumable_attempt(last["attempts"][-1])
            and last["attempts"][-1]["revision"] == last["snapshots"][-1]["revision"] + 1
            and report["stage"] == f"{last['id']}:revision-{last['attempts'][-1]['revision']}:planning",
            "No verified incomplete or provider-timeout planning attempt to resume")
    lease = WorkspaceLease(source / SEED_FILES[1])
    lease.acquire()
    try:
        for name in SEED_FILES:
            sqlite_backup(source / name, folder / name)
    finally:
        lease.release()
    verify_project_set(settings, report, partial=True)
    # Rebuild review exports from the actual copied stores, not arbitrary
    # archived files. All original run IDs and historical snapshots survive.
    review = folder / "review"
    journals = folder / "private-journals"
    review.mkdir(mode=0o700)
    journals.mkdir(mode=0o700)
    repo = ProjectRepository.from_settings(settings, read_only=True)
    store = JournalStore.from_settings(settings)
    for p in report["projects"]:
        out = review / p["id"]
        out.mkdir(mode=0o700)
        for record in p["snapshots"]:
            n = record["revision"]
            snap = repo.get_revision(p["id"], n)
            private_json(out / f"revision-{n}.json", snap, settings.api_key)
            if n:
                private_json(out / f"revision-{n}-recorded-plan.json",
                             plan_artifact(store.export_run(snap["run_id"])), settings.api_key)
    for row in store.list_runs(limit=100):
        private_json(journals / (row["run_id"] + ".json"),
                     store.export_run(row["run_id"]), settings.api_key)
    report.pop("error", None)
    report["resumed_from_verified_partial"] = True
    report["stage"] = "resume-verified"
    return report


def make_seed(settings, folder, report):
    seed = folder / "seed"
    seed.mkdir(mode=0o700)
    for name in SEED_FILES:
        sqlite_backup(folder / name, seed / name)
    # Verify the actual backup copies, not just the original live workspace.
    copied = replace(settings, db_path=seed / SEED_FILES[0],
                     journal_db_path=seed / SEED_FILES[1])
    verify_project_set(copied, report)
    manifest = {"version": 1, "status": "complete", "report": report,
                "sha256": {name: sha256_file(seed / name) for name in SEED_FILES}}
    private_json(seed / "manifest.json", manifest, settings.api_key)


def install_seed(source, folder):
    # Trusted owner-reviewed local seed only. Never accept arbitrary uploads or
    # restore into a pre-existing store; the destination is a fresh directory.
    source = source.absolute()
    require(source.is_dir() and source.resolve() == source, "Unsafe seed path")
    manifest_path = source / "manifest.json"
    require(manifest_path.is_file() and not manifest_path.is_symlink()
            and manifest_path.stat().st_size <= 16 * 1024 * 1024, "Invalid seed manifest")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest["version"] == 1 and manifest["status"] == "complete"
            and manifest["report"]["status"] == "complete"
            and manifest["report"]["restart_read_verified"] is True
            and set(manifest["sha256"]) == set(SEED_FILES), "Incomplete seed manifest")
    for name in SEED_FILES:
        src = source / name
        require(src.is_file() and not src.is_symlink()
                and sha256_file(src) == manifest["sha256"][name], "Seed checksum mismatch")
    for name in SEED_FILES:
        dest = folder / name
        require(not dest.exists(), "Seed destination already exists")
        shutil.copyfile(source / name, dest)
        require(sha256_file(dest) == manifest["sha256"][name], "Copied seed checksum mismatch")
    verify_project_set(local_settings(folder, live=False), manifest["report"])
    private_json(folder / "installed-manifest.json", manifest)


def make_review(folder, report, secret):
    review = folder / "review"
    review.mkdir(mode=0o700, exist_ok=True)
    private_json(review / "summary.json", report, secret)
    # Exclude SQLite databases, private diagnostic journals and service logs.
    with ZipFile(folder / "review.zip", "x", compression=ZIP_DEFLATED) as archive:
        for path in sorted(review.rglob("*.json")):
            archive.write(path, path.relative_to(review).as_posix())


def print_launch(folder):
    print("Inspect these samples in the compiled application (build frontend first):")
    print("PLANFORGE_DB_PATH=" + shlex.quote(str(folder / SEED_FILES[0]))
          + " PLANFORGE_JOURNAL_DB_PATH=" + shlex.quote(str(folder / SEED_FILES[1]))
          + " PLANFORGE_MAX_INPUT_CHARS=" + str(DEMO_CONTEXT_CHARS)
          + " uv run --locked python -m planforge.api --serve-ui")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--approve-demo-saves", action="store_true",
                      help="Authorize real Lehmus inference and native saves only for the fixed demo batch")
    mode.add_argument("--install-seed", type=Path,
                      help="Install an owner-reviewed seed directory into a fresh isolated workspace, no model calls")
    parser.add_argument("--resume", type=Path,
                        help="Fork and continue a verified partial demo directory; requires --approve-demo-saves")
    args = parser.parse_args(argv)
    if args.resume and not args.approve_demo_saves:
        parser.error("--resume requires --approve-demo-saves")
    os.umask(0o077)
    folder = None
    report = {"version": 1, "status": "partial", "stage": "preflight",
              "provenance": "real Lehmus native planning on fixed synthetic demo inputs",
              "batch_approval": "explicit --approve-demo-saves", "projects": [],
              "target_revisions": {s.id: s.revisions for s in SAMPLES}}
    secret = ""
    try:
        folder = fresh_directory()
        print("Isolated workspace:", folder, flush=True)
        if args.install_seed:
            install_seed(args.install_seed, folder)
            print("Verified offline seed installation complete.")
            print_launch(folder)
            return 0
        settings = local_settings(folder, live=True)
        secret = settings.api_key
        report["model"] = settings.model
        if args.resume:
            report = resume_demo(args.resume, folder, settings)
        report["context_limit_chars"] = settings.max_input_chars
        report["provider_attempt_timeout_seconds"] = settings.provider_attempt_timeout_seconds
        report["run_timeout_seconds"] = settings.run_timeout_seconds
        asyncio.run(generate(settings, folder, report))
        report["stage"] = "complete"
        report["status"] = "complete"
        make_seed(settings, folder, report)
    except (Exception, KeyboardInterrupt) as exc:
        # Never echo provider error strings, model text or credentials.
        report["status"] = "partial"
        report["error"] = str(exc) if isinstance(exc, AcceptanceError) else type(exc).__name__
        print("Incomplete:", report["stage"], report["error"])
        if args.install_seed:
            return 1
    if folder is None:
        return 1
    try:
        make_review(folder, report, secret)
    except (Exception, KeyboardInterrupt):
        print("Review archive unavailable; inspect the isolated folder locally.")
        return 1
    print("Review archive (inspect before sharing):", folder / "review.zip")
    if report["status"] != "complete":
        print("Partial evidence retained; do not install this seed or repeat an uncertain save.")
        return 1
    print("Verified seed directory (keep local):", folder / "seed")
    print_launch(folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
