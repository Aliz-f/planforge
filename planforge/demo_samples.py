"""Fixed sample descriptions and offline seed evidence checks (no generation)."""
from dataclasses import dataclass
import hashlib

from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from planforge.demo_evidence import check_journal, digest, require, successful_tool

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




def sha256_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()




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


