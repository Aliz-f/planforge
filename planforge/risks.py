"""Advisory risk screening of the accepted scope, without another model call.

Rules are explicit and deterministic. Ratings are qualitative screening
judgments, not measured probabilities, vulnerabilities or guarantees.
"""
from __future__ import annotations

from decimal import Decimal
import re

from planforge.planning_analysis import analyze_schedule
from planforge.schemas import Number, PlanCandidate, RiskEntry, validate_candidate


def analyze_risks(candidate: PlanCandidate, capacity_hours: Number, *, known_source_ids=frozenset()) -> list[RiskEntry]:
    """Generate bounded, stable findings on a structurally valid accepted plan.

    References refer only to retained tasks and scheduled requirements.
    Rejected alternatives and deferred-only requirements are not scanned.
    No task, architecture, estimate or validation result is changed.
    """
    if not validate_candidate(candidate, capacity_hours, known_source_ids=known_source_ids)["valid"]:
        raise ValueError("Risk screening requires a valid accepted candidate")
    tasks = sorted(candidate["tasks"], key=lambda task: task["id"])
    by_id = {task["id"]: task for task in tasks}
    active = {rid for task in tasks for rid in task["requirement_ids"]}
    reqs = {r["id"]: r["description"].casefold()
            for r in candidate["requirements"] if r["id"] in active}
    analysis = analyze_schedule(tasks, capacity_hours)
    risks: list[RiskEntry] = []

    def add(id_, category, description, likelihood, impact, evidence, assumption, mitigation, ids):
        ids = sorted(set(ids))
        refs = sorted({rid for tid in ids for rid in by_id[tid]["requirement_ids"]})
        risks.append({"id": id_, "category": category, "description": description,
                      "likelihood": likelihood, "impact": impact, "evidence": evidence,
                      "assumption": assumption, "mitigation": mitigation,
                      "task_ids": ids, "requirement_ids": refs})

    def matches(pattern, value):
        return re.search(pattern, value, re.IGNORECASE) is not None

    def relevant(pattern):
        matched = {rid for rid, text in reqs.items() if matches(pattern, text)}
        return [t["id"] for t in tasks if matched.intersection(t["requirement_ids"])
                or matches(pattern, t["title"])]

    def criteria(ids):
        return " ".join(c.casefold() for tid in ids for c in by_id[tid]["acceptance_criteria"])

    all_ids = list(by_id)
    remaining = Decimal(str(analysis["remaining_capacity_hours"]))
    capacity = Decimal(str(capacity_hours))
    tight = remaining <= capacity * Decimal("0.10")
    add("RISK-ESTIMATE", "delivery",
        "Effort estimates may be exceeded by implementation or integration surprises.",
        "high" if tight else "medium", "high" if tight else "medium",
        f"Estimated effort {analysis['total_effort_hours']:g} h; remaining capacity {analysis['remaining_capacity_hours']:g} h.",
        "Screening assumes estimates are unmeasured and a reserve of at most 10% is tight.",
        "Review estimates before starting, time-box uncertain work, track actual effort and preserve a contingency; renegotiate optional scope rather than cutting mandatory checks.",
        all_ids)

    critical = analysis["critical_task_ids"]
    if len(analysis["critical_path"]) > 1:
        add("RISK-DEPENDENCY", "delivery",
            "A delay on a zero-slack task can delay the dependency schedule.",
            "medium", "high",
            f"{len(critical)} zero-slack tasks; ideal dependency duration {analysis['ideal_parallel_hours']:g} h.",
            "The graph assumes unlimited parallel resources and the supplied dependencies are accurate.",
            "Confirm prerequisite ordering, review integration checkpoints early, and assign realistic resource availability. Recalculate the graph after changes.",
            critical)

    auth = relevant(r"\b(?:authentication|authorization|authorisation|login|log[ -]?in|passwords?|access control|user accounts?|sessions?)\b")
    if auth:
        add("RISK-ACCESS", "security",
            "Authentication or access-control defects could expose protected operations.",
            "medium", "high",
            "Accepted requirements or tasks mention authentication, authorization, accounts or session handling.",
            "The plan proposes controls; their implementation and effectiveness have not been tested.",
            "Review credential handling and session lifecycle, require server-side authorization on protected operations, and test unauthenticated and unauthorized requests.",
            auth)
        data = relevant(r"\b(?:crud|create|read|update|delete|records?|user data|personal data|task management|task api)\b")
        if data and not matches(r"\b(?:ownership|object.level authori[sz]ation|other users?|another user|cross.user|per.user|tenant isolation)\b",
                                criteria(sorted(set(auth + data)))):
            add("RISK-OWNERSHIP", "security",
                "Object-level access restrictions may be missed when authenticated users access records.",
                "medium", "high",
                "Authentication and data operations are in scope; linked acceptance criteria do not explicitly mention ownership or cross-user isolation.",
                "Multiple users or separately owned records may exist; keyword screening cannot establish whether a control is present.",
                "Confirm the ownership model, enforce access checks on every applicable read/write operation, and add tests attempting access to another user's records.",
                auth + data)

    external = relevant(r"\b(?:payments?|stripe|paypal|third.party|external api|webhooks?|oauth|email|smtp|cloud deployment|cloud hosting)\b")
    if external:
        add("RISK-INTEGRATION", "technical",
            "An external service or integration may fail or introduce unexpected constraints.",
            "medium", "high",
            "Accepted requirement descriptions or task titles identify a possible external integration.",
            "External availability, quotas, sandbox access and service contracts have not been verified.",
            "Confirm integration contracts and access early; use sandbox or mock tests, explicit timeouts and failure handling, and review data and credential boundaries.",
            external)

    storage = relevant(r"\b(?:database|persistence|persistent|storage|backup|crud|records?|data migration)\b")
    # Selected, active components only; a rejected architecture or a deferred
    # notification service must not introduce a spurious integration risk.
    for component in candidate["architecture"]["components"]:
        if active.intersection(component["requirement_ids"]) and matches(
            r"\b(?:sqlite|postgresql|database|data store|storage|persistence)\b",
            component["name"] + " " + component["responsibility"]
        ):
            storage.extend(t["id"] for t in tasks
                           if set(t["requirement_ids"]).intersection(component["requirement_ids"]))
    if storage:
        add("RISK-DATA", "technical",
            "Persisted data may be lost, corrupted or migrated incorrectly.",
            "medium", "high",
            "Accepted scope includes data operations or an active persistence component.",
            "Persistence and recovery behavior are proposed, not tested; durability needs depend on the deployment.",
            "Review transaction and schema-change behavior, test restart and migration scenarios, and decide whether backup/restore is needed before deployment.",
            storage)

    test_ids = relevant(r"\b(?:tests?|testing|pytest|verification|quality assurance)\b")
    add("RISK-QUALITY", "quality",
        "Structural plan acceptance does not establish implementation correctness.",
        "medium", "high",
        "Testing-related scope is present but no execution results exist." if test_ids
        else "No explicit testing-related requirement or task title was detected.",
        "Text matching is incomplete and planned acceptance criteria are not measured test results.",
        "Review acceptance criteria against all scheduled requirements; run positive, negative and integration tests and record actual results before release.",
        test_ids or all_ids)

    if candidate["deferred_requirements"]:
        add("RISK-SCOPE", "scope",
            "Deferred features may be mistaken for delivered scope.",
            "medium", "medium",
            f"{len(candidate['deferred_requirements'])} requirement(s) are explicitly deferred.",
            "Stakeholder acceptance of deferred features has not been independently confirmed.",
            "Confirm the selected release scope, record the deferred items in the backlog, and review any optional infrastructure still present in the selected architecture.",
            all_ids)

    # A stable priority order, independent of input order; fixed rules emit at
    # most eight entries. Never turn heuristic ratings into numeric scores.
    rank = {"high":0, "medium":1, "low":2}
    return sorted(risks, key=lambda risk:(rank[risk["impact"]], rank[risk["likelihood"]], risk["id"]))
