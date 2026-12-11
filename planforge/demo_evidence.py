"""Shared recorded-evidence predicates; no model execution or write authority."""
import hashlib
import json

FIELDS = ("requirements", "assumptions", "architecture", "tasks",
          "deferred_requirements", "decisions", "knowledge_sources")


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


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


