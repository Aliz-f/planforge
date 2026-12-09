"""Read-only, draft-relative native planning advice. No acceptance or writes."""
from collections.abc import Mapping
import json

from planforge.schemas import (MAX_CANDIDATE_CHARS, validate_architecture,
                               validate_requirement_records, validate_task_records)
from planforge.validation import validate_plan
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
        return len(raw) <= MAX_CANDIDATE_CHARS and not (secret and secret in raw)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False


def advisory_arguments_valid(name, arguments, secret=""):
    """Exact raw argument fields before SDK coercion; bound size and shapes."""
    if not isinstance(arguments, Mapping):
        return False
    args = dict(arguments)
    if not safe_payload(args, secret):
        return False
    if name == STATUS_TOOL:
        return not args
    if name == COVERAGE_TOOL:
        return (set(args) == {"requirements","architecture"}
                and not validate_requirement_records(args["requirements"])
                and not validate_architecture(args["architecture"]))
    if name == SCHEDULE_TOOL:
        return set(args) == {"tasks"} and not validate_task_records(args["tasks"])
    return False


def architecture_coverage(requirements, architecture, *, secret=""):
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
    if architecture["source_ids"]:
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
