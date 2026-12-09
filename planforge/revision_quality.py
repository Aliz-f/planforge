"""Auditable estimate changes during a Critic-driven revision."""
from decimal import Decimal


def estimate_revision_errors(previous, candidate):
    """Require a new task-specific decision for a decreased retained estimate.

    Call only on structurally validated candidates. Replacements and semantic
    adequacy remain matters for independent Critic and human evaluation.
    """
    if previous is None:
        return []
    baseline = {task["id"]:task for task in previous["tasks"]}
    new_decisions = set(candidate["decisions"]) - set(previous["decisions"])
    errors = []
    for index, task in enumerate(candidate["tasks"]):
        old = baseline.get(task["id"])
        if old is None or Decimal(str(task["estimated_hours"])) >= Decimal(str(old["estimated_hours"])):
            continue
        prefix = "Estimate revision " + task["id"] + ": "
        if not any(d.startswith(prefix) and d[len(prefix):].strip() for d in new_decisions):
            errors.append(f"tasks[{index}]: decreased estimate requires a new task-specific Estimate revision ID: explanation decision")
    return errors
