"""Framework-independent JSON contracts and deterministic candidate validation.

The model proposes a candidate, never the trusted result/status/trace. Keep this
module independent of the provider, RAG, MCP and UI. Validation establishes
structural consistency, not semantic quality or guaranteed estimates.
"""
from __future__ import annotations

import json
import re
from typing import Literal, NotRequired, TypedDict, cast

from planforge.validation import validate_plan

Priority = Literal["must", "should", "could"]
Status = Literal["complete", "incomplete", "infeasible", "error"]
Number = int | float
MAX_ITEMS = 128
MAX_TEXT_CHARS = 4000
MAX_CANDIDATE_CHARS = 100_000
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")

class Requirement(TypedDict):
    id: str
    description: str
    priority: Priority

class Component(TypedDict):
    id: str
    name: str
    responsibility: str
    requirement_ids: list[str]

class ArchitectureAlternative(TypedDict):
    pattern: str
    advantages: str
    disadvantages: str
    reason_not_selected: str

class Architecture(TypedDict):
    pattern: str
    components: list[Component]
    stack: list[str]
    rationale: str
    tradeoffs: list[str]
    source_ids: list[str]
    alternatives: list[ArchitectureAlternative]

class Task(TypedDict):
    id: str
    title: str
    estimated_hours: Number
    priority: Priority
    depends_on: list[str]
    requirement_ids: list[str]
    acceptance_criteria: list[str]

class DeferredRequirement(TypedDict):
    requirement_id: str
    reason: str

class PlanCandidate(TypedDict):
    requirements: list[Requirement]
    assumptions: list[str]
    architecture: Architecture
    tasks: list[Task]
    deferred_requirements: list[DeferredRequirement]
    decisions: list[str]

class PlanNotice(TypedDict):
    reason: str
    next_action: str

class ClarificationAnswer(TypedDict):
    question: str
    answer: str

class ClarificationNotice(PlanNotice):
    questions: list[str]

class ValidationResult(TypedDict):
    valid: bool
    total_hours: Number | None
    capacity_hours: Number | None
    errors: list[str]

class TraceEvent(TypedDict):
    agent: str
    event: Literal["agent_start", "agent_end", "tool_start", "tool_end", "limit"]
    tool_name: str | None
    status: Literal["started", "ok", "error", "blocked"]
    duration_ms: int

class TaskSchedule(TypedDict):
    task_id: str
    earliest_start_hours: float
    earliest_finish_hours: float
    latest_start_hours: float
    latest_finish_hours: float
    slack_hours: float
    critical: bool

class ParallelStartGroup(TypedDict):
    start_hours: float
    task_ids: list[str]

class PlanningAnalysis(TypedDict):
    total_effort_hours: float
    remaining_capacity_hours: float
    ideal_parallel_hours: float
    critical_path: list[str]
    critical_path_count: int
    critical_task_ids: list[str]
    task_schedule: list[TaskSchedule]
    parallel_start_groups: list[ParallelStartGroup]

class ScopeOptimization(TypedDict):
    status: Literal["reduced", "blocked"]
    original_effort_hours: float
    protected_effort_hours: float
    final_effort_hours: float
    removed_task_ids: list[str]
    newly_deferred_requirement_ids: list[str]

RiskLevel = Literal["low", "medium", "high"]

class RiskEntry(TypedDict):
    id: str
    category: Literal["delivery", "security", "technical", "quality", "scope"]
    description: str
    likelihood: RiskLevel
    impact: RiskLevel
    evidence: str
    assumption: str
    mitigation: str
    task_ids: list[str]
    requirement_ids: list[str]

class CriticFinding(TypedDict):
    severity: Literal["major", "minor"]
    issue: str
    recommendation: str
    task_ids: list[str]
    requirement_ids: list[str]

class CriticReview(TypedDict):
    verdict: Literal["approve", "revise"]
    summary: str
    findings: list[CriticFinding]

class RetrievedChunk(TypedDict):
    id: str
    text: str
    source: str
    score: float


class PlanResult(TypedDict):
    status: Status
    project_id: str | None
    base_revision: NotRequired[int]
    persistence: NotRequired[dict[str,object]]
    requirements: list[Requirement]
    assumptions: list[str]
    architecture: Architecture | None
    tasks: list[Task]
    deferred_requirements: list[DeferredRequirement]
    decisions: list[str]
    validation: ValidationResult
    markdown: str
    trace: list[TraceEvent]
    reason: str
    next_action: str
    clarification_questions: list[str]
    clarification_rounds: int
    planning_analysis: PlanningAnalysis | None
    scope_optimization: ScopeOptimization | None
    risk_register: list[RiskEntry]
    critic_requested: bool
    critic_review: CriticReview | None
    knowledge_sources: NotRequired[list[RetrievedChunk]]

class CandidateError(ValueError):
    """Fixed, safe diagnostic text; never contains raw model output."""

def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise CandidateError("Duplicate JSON key")
        result[key] = value
    return result

def _reject_constant(_value):
    raise CandidateError("Non-finite JSON number")

def decode_candidate(text: str) -> dict:
    """Parse exactly one bounded JSON object; do not strip prose or code fences."""
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_CANDIDATE_CHARS:
        raise CandidateError("Missing or oversized candidate JSON")
    try:
        value = json.loads(text, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)
        # Exponent overflow and escaped lone surrogates are not safe JSON
        # transport values even when Python's permissive decoder accepts them.
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except CandidateError:
        raise
    except (ValueError, RecursionError, OverflowError):
        raise CandidateError("Invalid candidate JSON") from None
    if not isinstance(value, dict):
        raise CandidateError("Candidate must be a JSON object")
    return value

def _text(value):
    if not isinstance(value, str) or not 0 < len(value) <= MAX_TEXT_CHARS or not value.strip():
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True

def _id(value):
    return isinstance(value, str) and _ID.fullmatch(value) is not None

def _priority(value):
    return isinstance(value, str) and value in ("must", "should", "could")

def _list(value, check, *, nonempty=False, unique=False):
    return (isinstance(value, list) and (not nonempty or bool(value))
            and len(value) <= MAX_ITEMS and all(check(item) for item in value)
            and (not unique or len(set(value)) == len(value)))

def _object(value, fields, path, errors):
    if not isinstance(value, dict) or set(value) != set(fields):
        errors.append(f"{path}: missing or unexpected fields")
        return False
    ok = True
    for name, check in fields.items():
        if not check(value[name]):
            errors.append(f"{path}.{name}: invalid value")
            ok = False
    return ok

def _objects(value, fields, path, errors, *, nonempty=False):
    if not isinstance(value, list) or len(value) > MAX_ITEMS or (nonempty and not value):
        errors.append(f"{path}: invalid list length or type")
        return False
    ok = True
    for index, item in enumerate(value):
        if not _object(item, fields, f"{path}[{index}]", errors):
            ok = False
    return ok

def _hours(value):
    # Reuse the decimal-aware validator rather than comparing rounded floats.
    return validate_plan([{"id":"probe","estimated_hours":value,"depends_on":[]}], value)["valid"]

def validate_architecture(architecture: object) -> list[str]:
    """Check selected architecture and alternatives before accepting delegation.

    Structural validation only; relevance, feasibility and tradeoff quality
    remain matters for human or later Critic review.
    """
    errors: list[str] = []
    text_list = lambda v: _list(v, _text)
    if not _object(architecture, {
        "pattern": _text, "components": lambda v: isinstance(v, list),
        "stack": lambda v: _list(v, _text, nonempty=True, unique=True),
        "rationale": _text, "tradeoffs": text_list,
        "source_ids": lambda v: _list(v, _text, unique=True),
        "alternatives": lambda v: isinstance(v, list) and 2 <= len(v) <= 3,
    }, "architecture", errors):
        if isinstance(architecture, dict):
            expected = {"pattern", "components", "stack", "rationale", "tradeoffs", "source_ids", "alternatives"}
            missing = sorted(expected - set(architecture))
            if missing:
                errors.append("architecture: missing required fields: " + ", ".join(missing))
            if set(architecture) - expected:
                # Unknown names are model data and can contain sensitive text.
                errors.append("architecture: unexpected fields present")
        return errors
    arch = cast(Architecture, architecture)
    if _objects(arch["components"], {
        "id": _id, "name": _text, "responsibility": _text,
        "requirement_ids": lambda v: _list(v, _id, nonempty=True, unique=True),
    }, "architecture.components", errors, nonempty=True):
        if len({c["id"] for c in arch["components"]}) != len(arch["components"]):
            errors.append("Duplicate component ID")
    if _objects(arch["alternatives"], {
        "pattern": _text, "advantages": _text, "disadvantages": _text,
        "reason_not_selected": _text,
    }, "architecture.alternatives", errors, nonempty=True):
        patterns = [arch["pattern"], *(option["pattern"] for option in arch["alternatives"])]
        normalized = [" ".join(pattern.casefold().split()) for pattern in patterns]
        if len(set(normalized)) != len(normalized):
            errors.append("Architecture comparison patterns must be distinct")
    return errors


def validate_requirement_records(requirements):
    """Reuse the candidate's typed requirement shape for advisory drafts."""
    errors = []
    _objects(requirements, {"id":_id,"description":_text,"priority":_priority},
             "requirements",errors,nonempty=True)
    return errors


def validate_task_records(tasks):
    """Reuse the candidate's typed task shape for advisory drafts."""
    errors = []
    _objects(tasks, {"id":_id,"title":_text,"estimated_hours":_hours,
                     "priority":_priority,"depends_on":lambda v:_list(v,_id,unique=True),
                     "requirement_ids":lambda v:_list(v,_id,nonempty=True,unique=True),
                     "acceptance_criteria":lambda v:_list(v,_text,nonempty=True)},
             "tasks",errors,nonempty=True)
    return errors


def _shape(value, errors):
    top = {"requirements", "assumptions", "architecture", "tasks", "deferred_requirements", "decisions"}
    if not isinstance(value, dict) or set(value) != top:
        errors.append("candidate: missing or unexpected fields")
        return False
    text_list = lambda v: _list(v, _text)
    requirement_errors = validate_requirement_records(value["requirements"])
    errors.extend(requirement_errors)
    ok = not requirement_errors
    for field in ("assumptions","decisions"):
        if not text_list(value[field]):
            errors.append(f"{field}: invalid list")
            ok = False
    architecture_errors = validate_architecture(value["architecture"])
    errors.extend(architecture_errors)
    if architecture_errors:
        ok = False
    task_errors = validate_task_records(value["tasks"])
    errors.extend(task_errors)
    if task_errors:
        ok = False
    if not _objects(value["deferred_requirements"], {"requirement_id":_id,"reason":_text},
                    "deferred_requirements",errors):
        ok = False
    return ok

def validate_candidate(candidate: object, capacity_hours: Number | None,
                       *, known_source_ids: frozenset[str] = frozenset()) -> ValidationResult:
    """Validate a proposed complete plan against trusted capacity and retrieval evidence.

    No capacity means no complete plan. Sources default to empty without trusted observed retrieval evidence.
    Errors contain field locations/categories only, not untrusted payload contents.
    """
    errors: list[str] = []
    capacity = validate_plan([],capacity_hours)["capacity_hours"]
    if capacity is None:
        errors.append("Explicit positive finite capacity is required")
    if not _shape(candidate, errors):
        return {"valid":False,"total_hours":None,"capacity_hours":capacity,"errors":errors}
    draft = cast(PlanCandidate,candidate)
    requirements = draft["requirements"]
    req_ids = {r["id"] for r in requirements}
    if len(req_ids) != len(requirements):
        errors.append("Duplicate requirement ID")
    priorities = {r["id"]:r["priority"] for r in requirements}
    components = draft["architecture"]["components"]
    arch_ids = {rid for component in components for rid in component["requirement_ids"]}
    task_ids = {rid for task in draft["tasks"] for rid in task["requirement_ids"]}
    deferred = [entry["requirement_id"] for entry in draft["deferred_requirements"]]
    deferred_ids = set(deferred)
    if len(deferred_ids) != len(deferred):
        errors.append("Duplicate deferred requirement")
    if (arch_ids | task_ids | deferred_ids) - req_ids:
        errors.append("Unknown requirement reference")
    if any(priorities.get(rid) == "must" for rid in deferred_ids):
        errors.append("Must requirement cannot be deferred in a complete plan")
    if deferred_ids & task_ids:
        errors.append("Requirement is both scheduled and deferred")
    if req_ids - task_ids - deferred_ids:
        errors.append("Requirement missing from tasks or explicit deferrals")
    if {r["id"] for r in requirements if r["priority"] == "must"} - arch_ids:
        errors.append("Mandatory requirement missing from architecture")
    if task_ids - arch_ids:
        errors.append("Scheduled requirement missing from architecture")
    if any(source not in known_source_ids for source in draft["architecture"]["source_ids"]):
        errors.append("Unobserved knowledge source")
    structural = validate_plan(draft["tasks"],capacity_hours)
    # The low-level validator may include untrusted IDs in its errors. Map to fixed
    # diagnostic categories at this boundary, where the model may see them again.
    for error in structural["errors"]:
        if error == "Capacity must be finite and positive":
            continue
        category = error.split(":",1)[0]
        if category not in errors:
            errors.append(category)
    return {"valid":not errors,"total_hours":structural["total_hours"],
            "capacity_hours":capacity,"errors":errors}
