"""Deterministic plan checks; no LLM or network needed."""
from math import isfinite

def _positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) and value > 0

def calculate_effort(tasks: list[dict]) -> float:
    if not isinstance(tasks, list) or not tasks or any(not isinstance(t, dict) or not _positive(t.get("estimated_hours")) for t in tasks):
        raise ValueError("Tasks must contain finite positive estimated_hours")
    total = sum(t["estimated_hours"] for t in tasks)
    if not isfinite(total):
        raise ValueError("Total effort is not finite")
    return round(total, 4)

def validate_plan(tasks: list[dict], capacity_hours: float) -> dict:
    errors = []
    capacity = capacity_hours if _positive(capacity_hours) else None
    if capacity is None:
        errors.append("Capacity must be finite and positive")
    try:
        total = calculate_effort(tasks)
    except (ValueError, OverflowError):
        total = None
        errors.append("Invalid task effort")
    if total is not None and capacity is not None and total > capacity:
        errors.append("Estimated effort exceeds capacity")
    graph = {}
    if not isinstance(tasks, list) or not tasks:
        errors.append("At least one task is required")
        tasks = []
    for t in tasks:
        if not isinstance(t, dict) or not isinstance(t.get("id"), str) or not t["id"].strip():
            errors.append("Task ID must be nonempty text")
            continue
        ident = t["id"]
        if ident in graph:
            errors.append(f"Duplicate task ID: {ident}")
            continue
        deps = t.get("depends_on")
        if not isinstance(deps, list) or any(not isinstance(d, str) or not d.strip() for d in deps):
            errors.append(f"Invalid dependencies: {ident}")
            deps = []
        if len(set(deps)) != len(deps):
            errors.append(f"Duplicate dependency: {ident}")
        graph[ident] = set(deps)
    for ident, deps in graph.items():
        for dep in sorted(deps - graph.keys()):
            errors.append(f"Unknown dependency: {ident} -> {dep}")
    pending = {key: set(value) & graph.keys() for key,value in graph.items()}
    while pending:
        ready = {k for k,v in pending.items() if not v}
        if not ready:
            errors.append("Dependency cycle detected")
            break
        pending = {k:v-ready for k,v in pending.items() if k not in ready}
    return {"valid": not errors, "total_hours": total, "capacity_hours": capacity, "errors": errors}
