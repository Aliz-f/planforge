"""Deterministic dependency analysis and conservative capacity-aware scope selection.

Operate on structurally validated candidates; no model, provider or external I/O.
Estimates are supplied by the planner, not measured durations.
"""
from __future__ import annotations

from decimal import Decimal, localcontext

from planforge.schemas import PlanCandidate, PlanningAnalysis, ScopeOptimization, Task, validate_candidate
from planforge.validation import validate_plan


def analyze_schedule(tasks: list[Task], capacity_hours: int | float, *, allow_over_capacity=False) -> PlanningAnalysis:
    """CPM on a valid nonempty DAG, unlimited resources, time origin zero.

    Return one deterministic longest path, the count of all tied paths and
    all zero-slack tasks without enumerating exponentially many paths.
    """
    checked = validate_plan(tasks, capacity_hours)
    if not checked["valid"] and not (allow_over_capacity and checked["errors"] == ["Estimated effort exceeds capacity"]):
        raise ValueError("Schedule requires a valid dependency graph within capacity")
    with localcontext() as ctx:
        ctx.prec = 700
        by_id = {task["id"]: task for task in tasks}
        durations = {tid: Decimal(str(task["estimated_hours"])) for tid, task in by_id.items()}
        children = {tid: [] for tid in by_id}
        for tid, task in by_id.items():
            for dep in task["depends_on"]:
                children[dep].append(tid)
        pending = set(by_id)
        order = []
        starts, finishes, paths, counts = {}, {}, {}, {}
        zero = Decimal(0)
        while pending:
            ready = sorted(tid for tid in pending if all(dep in finishes for dep in by_id[tid]["depends_on"]))
            for tid in ready:
                deps = by_id[tid]["depends_on"]
                start = max((finishes[dep] for dep in deps), default=zero)
                tied = [dep for dep in deps if finishes[dep] == start]
                starts[tid] = start
                finishes[tid] = start + durations[tid]
                paths[tid] = min((paths[dep] for dep in tied), default=()) + (tid,)
                counts[tid] = sum(counts[dep] for dep in tied) if tied else 1
                order.append(tid)
                pending.remove(tid)
        horizon = max(finishes.values())
        ends = [tid for tid in order if finishes[tid] == horizon]
        latest_start, latest_finish = {}, {}
        for tid in reversed(order):
            latest_finish[tid] = min((latest_start[ch] for ch in children[tid]), default=horizon)
            latest_start[tid] = latest_finish[tid] - durations[tid]
        total = sum(durations.values(), zero)
        rows = []
        for tid in order:
            slack = latest_start[tid] - starts[tid]
            rows.append({"task_id":tid, "earliest_start_hours":float(starts[tid]),
                         "earliest_finish_hours":float(finishes[tid]),
                         "latest_start_hours":float(latest_start[tid]),
                         "latest_finish_hours":float(latest_finish[tid]),
                         "slack_hours":float(slack), "critical":slack == zero})
        groups = {}
        for tid in order:
            groups.setdefault(starts[tid], []).append(tid)
        return {
            "total_effort_hours":float(total),
            "remaining_capacity_hours":float(Decimal(str(capacity_hours)) - total),
            "ideal_parallel_hours":float(horizon),
            "critical_path":list(min(paths[tid] for tid in ends)),
            "critical_path_count":sum(counts[tid] for tid in ends),
            "critical_task_ids":[row["task_id"] for row in rows if row["critical"]],
            "task_schedule":rows,
            "parallel_start_groups":[{"start_hours":float(at),"task_ids":sorted(ids)}
                                     for at, ids in sorted(groups.items()) if len(ids) > 1],
        }


def fit_scope(candidate: PlanCandidate, capacity_hours: int | float, *, known_source_ids=frozenset()) -> tuple[PlanCandidate, ScopeOptimization | None]:
    """Only repair a capacity-only failure; never alter estimates or dependency edges.

    Protect all must tasks, tasks mapped to must requirements, and transitive
    prerequisites. Keep optional feature bundles together (tasks sharing an
    optional requirement); this also protects such bundles if touched by
    protected work. Greedily add remaining bundles, prioritizing should over
    could, with stable IDs for ties. Not a global optimum or semantic proof.
    """
    checked = validate_candidate(candidate, capacity_hours, known_source_ids=known_source_ids)
    if checked["errors"] != ["Estimated effort exceeds capacity"]:
        return candidate, None
    with localcontext() as ctx:
        ctx.prec = 700
        tasks = candidate["tasks"]
        by_id = {task["id"]:task for task in tasks}
        priorities = {req["id"]:req["priority"] for req in candidate["requirements"]}
        durations = {tid:Decimal(str(task["estimated_hours"])) for tid,task in by_id.items()}
        capacity = Decimal(str(capacity_hours))
        zero = Decimal(0)
        optional_groups = {}
        for tid, task in by_id.items():
            for rid in task["requirement_ids"]:
                if priorities[rid] != "must":
                    optional_groups.setdefault(rid, set()).add(tid)

        def closure(ids):
            result = set(ids)
            pending = list(ids)
            while pending:
                tid = pending.pop()
                task = by_id[tid]
                linked = set(task["depends_on"])
                for rid in task["requirement_ids"]:
                    linked.update(optional_groups.get(rid, ()))
                new = linked - result
                result.update(new)
                pending.extend(new)
            return result

        def effort(ids):
            return sum((durations[tid] for tid in ids), zero)

        protected = closure({tid for tid,task in by_id.items()
                             if task["priority"] == "must"
                             or any(priorities[rid] == "must" for rid in task["requirement_ids"])})
        original = effort(by_id)
        protected_effort = effort(protected)
        if protected_effort > capacity:
            return candidate, {"status":"blocked","original_effort_hours":float(original),
                               "protected_effort_hours":float(protected_effort),
                               "final_effort_hours":float(original),"removed_task_ids":[],
                               "newly_deferred_requirement_ids":[]}
        rank = {"must":0,"should":1,"could":2}
        kept = set(protected)
        for tid in sorted(by_id, key=lambda tid: (
            min(rank[priorities[rid]] for rid in by_id[tid]["requirement_ids"]),
            rank[by_id[tid]["priority"]], tid
        )):
            if tid not in kept:
                proposed = kept | closure({tid})
                if effort(proposed) <= capacity:
                    kept = proposed
        # A project without any remaining work is not a valid complete plan.
        if not kept:
            return candidate, None
        selected = [task for task in tasks if task["id"] in kept]
        scheduled = {rid for task in selected for rid in task["requirement_ids"]}
        previously_deferred = {d["requirement_id"]:d["reason"] for d in candidate["deferred_requirements"]}
        deferred = [{"requirement_id":req["id"], "reason":previously_deferred.get(
            req["id"], "Deferred by capacity-aware scope selection; review before implementation.")}
            for req in candidate["requirements"] if req["id"] not in scheduled]
        fitted = {**candidate,"tasks":selected,"deferred_requirements":deferred}
        # Fail closed if selection introduces any invalid structure or coverage.
        if not validate_candidate(fitted,capacity_hours,known_source_ids=known_source_ids)["valid"]:
            return candidate, None
        return fitted, {"status":"reduced","original_effort_hours":float(original),
                        "protected_effort_hours":float(protected_effort),
                        "final_effort_hours":float(effort(kept)),
                        "removed_task_ids":[task["id"] for task in tasks if task["id"] not in kept],
                        "newly_deferred_requirement_ids":[d["requirement_id"] for d in deferred
                                                           if d["requirement_id"] not in previously_deferred]}
