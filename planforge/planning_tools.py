"""Read-only, draft-relative native planning advice. No acceptance or writes."""
from collections.abc import Mapping
import json

from planforge.schemas import (MAX_CANDIDATE_CHARS, validate_architecture,
                               validate_requirement_records, validate_task_records)
from planforge.validation import validate_plan
from planforge.safety import contains_configured_secret
from planforge.planning_analysis import analyze_schedule

STATUS_TOOL = "get_run_status"
COVERAGE_TOOL = "check_architecture_coverage"
SCHEDULE_TOOL = "analyze_task_schedule"
ADVISORY_TOOLS = frozenset((STATUS_TOOL, COVERAGE_TOOL, SCHEDULE_TOOL))
ADVISORY_LIMIT = 2


def rejected(code, errors=()):
    return {"advisory":True, "ok":False, "valid":False,
            "error_code":code, "errors":list(errors)[:16]}


def safe_payload(value, secret=""):
    try:
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False)
        return len(raw) <= MAX_CANDIDATE_CHARS and not contains_configured_secret(raw, secret)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False


ADVISORY_FIELDS = {
    STATUS_TOOL: (),
    COVERAGE_TOOL: ("requirements", "architecture"),
    SCHEDULE_TOOL: ("tasks",),
}

def advisory_argument_errors(name, arguments, secret=""):
    """Safe, bounded diagnostics before SDK coercion; never echo raw values."""
    if name not in ADVISORY_FIELDS:
        return ["Unknown advisory tool"]
    if not isinstance(arguments, Mapping):
        return ["Arguments must be a JSON object"]
    args = dict(arguments)
    if not safe_payload(args, secret):
        return ["Unsafe, oversized or non-JSON arguments"]
    if set(args) != set(ADVISORY_FIELDS[name]):
        return ["Expected exactly these top-level fields: " +
                (", ".join(ADVISORY_FIELDS[name]) or "none (empty object)")]
    if name == COVERAGE_TOOL:
        errors = validate_requirement_records(args["requirements"]) + validate_architecture(args["architecture"])
        if any(e.startswith("requirements") for e in errors):
            errors.insert(0, "requirements: each record requires exactly id, description, priority (must/should/could); not type or a bare ID")
        return errors[:16]
    if name == SCHEDULE_TOOL:
        errors = validate_task_records(args["tasks"])
        if errors:
            errors.insert(0, "tasks: each record requires exactly id, title, estimated_hours, priority, depends_on, requirement_ids, acceptance_criteria")
        return errors[:16]
    return []


def advisory_arguments_valid(name, arguments, secret=""):
    return not advisory_argument_errors(name, arguments, secret)


def advisory_feedback(name, response, remaining_by_tool, global_remaining):
    """Enrich an actual advisory result, without granting acceptance or new calls."""
    value = dict(response)
    remaining = remaining_by_tool[name]
    # Preserve the ADR-046 scalar contract and provide the complete trusted
    # per-tool inventory separately, rather than losing it in the envelope.
    value["advisory_attempts_remaining"] = remaining
    value["advisory_attempts_remaining_by_tool"] = dict(remaining_by_tool)
    value["tool_calls_remaining"] = global_remaining
    if remaining <= 0 or global_remaining <= 0:
        value["next_action"] = ("Do not call this optional tool again in this run. "
                                "Continue the normal required workflow if feasible; "
                                "otherwise return a truthful incomplete result.")
    elif value.get("ok") is not True:
        value["next_action"] = ("Correct the listed argument or draft errors only if useful. "
                                "Do not repeat unchanged arguments; optional advice may be skipped.")
    elif value.get("valid") is not True:
        value["next_action"] = ("Use the advisory findings to improve the draft. "
                                "Do not treat this result as candidate acceptance.")
    else:
        value["next_action"] = "Continue the required workflow; this advice does not accept or publish an artifact."
    return value


def architecture_coverage(requirements, architecture, *, secret="", known_source_ids=frozenset()):
    """Check proposed mapping, not original intent or acceptance.

    No trusted extracted original requirement records exist at this stage:
    the user request is free text and the requirements array is model data.
    """
    if not safe_payload({"requirements":requirements,"architecture":architecture}, secret):
        return rejected("unsafe_or_oversized_arguments")
    errors = validate_requirement_records(requirements) + validate_architecture(architecture)
    if errors:
        return rejected("invalid_draft", errors)
    known = {r["id"] for r in requirements}
    if len(known) != len(requirements):
        return rejected("invalid_draft", ["Duplicate requirement ID"])
    mapped = {rid for component in architecture["components"] for rid in component["requirement_ids"]}
    missing_must = sorted(r["id"] for r in requirements if r["priority"]=="must" and r["id"] not in mapped)
    missing_optional = sorted(r["id"] for r in requirements if r["priority"]!="must" and r["id"] not in mapped)
    unknown = sorted(mapped-known)
    errors = []
    if missing_must:
        errors.append("Mandatory requirement missing from architecture")
    if unknown:
        errors.append("Unknown requirement reference")
    if any(source not in known_source_ids for source in architecture["source_ids"]):
        errors.append("Unobserved knowledge source")
    return {"advisory":True,"ok":True,"valid":not errors,"basis":"supplied_draft_requirements",
            "covered_requirement_ids":sorted(mapped & known),
            "unmapped_mandatory":missing_must,"unmapped_optional":missing_optional,
            "unknown_reference_ids":unknown,"errors":errors}


def task_schedule(tasks, capacity_hours, *, secret=""):
    """Analyze the submitted draft only, with application-owned capacity."""
    if not safe_payload(tasks, secret):
        return rejected("unsafe_or_oversized_arguments")
    errors = validate_task_records(tasks)
    if errors:
        return rejected("invalid_draft", errors)
    checked = validate_plan(tasks, capacity_hours)
    errors = list(dict.fromkeys(e.split(":",1)[0] for e in checked["errors"]))
    graph_valid = checked["valid"] or checked["errors"] == ["Estimated effort exceeds capacity"]
    result = {"advisory":True,"ok":graph_valid,"valid":checked["valid"],"graph_valid":graph_valid,
              "capacity_hours":checked["capacity_hours"],"total_hours":checked["total_hours"],
              "errors":errors[:16]}
    if graph_valid:
        result["planning_analysis"] = analyze_schedule(tasks,capacity_hours,allow_over_capacity=True)
        result["basis"] = "draft_dependency_graph_unlimited_resources"
    return result
