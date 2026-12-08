"""Native role construction for Phase 01.

One fresh bundle per planning run. No LLM invocation occurs in this factory.
Runtime budget, tracing and completion enforcement belong to orchestration.
"""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Callable, Sequence

from agent_framework import Agent, tool

from planforge.config import Settings
from planforge.provider import create_client
from planforge.schemas import CandidateError, Number, decode_candidate, validate_candidate
from planforge.validation import validate_plan

PROMPT_DIR = Path(__file__).resolve().parents[1] / "prompts"
SUPERVISOR = "RequirementsEngineer"
ARCHITECT = "SoftwareArchitect"
PLANNER = "ProjectPlanner"
ARCHITECT_TOOL = "consult_architect"
PLANNER_TOOL = "consult_planner"
VALIDATION_TOOL = "check_candidate"


def _prompt(role: str) -> str:
    # Only fixed internal role names are used, never user-supplied paths.
    return (PROMPT_DIR / f"{role}.md").read_text(encoding="utf-8").strip()


def evaluate_candidate_json(candidate_json: str, capacity_hours: Number) -> str:
    """Safe deterministic tool implementation; capacity is a trusted closure value."""
    try:
        candidate = decode_candidate(candidate_json)
    except CandidateError:
        result = {
            "valid": False, "total_hours": None,
            "capacity_hours": validate_plan([], capacity_hours)["capacity_hours"],
            "errors": ["Invalid candidate JSON"],
        }
    else:
        result = validate_candidate(candidate, capacity_hours)
    return json.dumps(result, allow_nan=False, ensure_ascii=True)


@dataclass(frozen=True, repr=False)
class AgentBundle:
    supervisor: Agent
    architect: Agent
    planner: Agent
    architect_tool: Any
    planner_tool: Any
    validation_tool: Any


def build_agents(settings: Settings, *, capacity_hours: Number,
                 client: Any = None,
                 middleware: Sequence[Any] = (),
                 validation_observer: Callable[[str, str], str | None] | None = None) -> AgentBundle:
    """Construct exactly three native agents with least-privilege tool wiring.

    client injection permits offline tests; middleware is trusted application
    infrastructure for Phase 01.3, attached to all three agents. Neither is
    model-controllable. This is construction only, not a bounded run API.
    """
    if validate_plan([], capacity_hours)["capacity_hours"] is None:
        raise ValueError("Explicit positive finite capacity is required")
    if client is None:
        client = create_client(settings)

    @tool(name=VALIDATION_TOOL, approval_mode="never_require")
    def check_candidate(candidate_json: str) -> str:
        """Validate full candidate JSON using the application's fixed capacity."""
        result = evaluate_candidate_json(candidate_json, capacity_hours)
        if validation_observer is not None:
            reference = validation_observer(candidate_json, result)
            if reference is not None:
                payload = json.loads(result)
                payload["candidate_ref"] = reference
                result = json.dumps(payload, allow_nan=False, ensure_ascii=True)
        return result

    shared = {"client": client}
    if middleware:
        shared["middleware"] = list(middleware)

    architect = Agent(
        **shared, name=ARCHITECT, description="Software architecture specialist",
        instructions=_prompt("architect"),
    )
    planner = Agent(
        **shared, name=PLANNER, description="Development planning specialist",
        instructions=_prompt("planner"), tools=[check_candidate],
    )
    architect_tool = architect.as_tool(
        name=ARCHITECT_TOOL,
        description="Ask the architect to propose architecture JSON from requirements, assumptions, constraints and capacity.",
    )
    planner_tool = planner.as_tool(
        name=PLANNER_TOOL,
        description="Delegate the full requirements, assumptions, exact architect JSON and capacity. Planner must call check_candidate and return its successful candidate_ref, or a clarification notice.",
    )
    supervisor = Agent(
        **shared, name=SUPERVISOR, description="Requirements engineer and planning supervisor",
        instructions=_prompt("supervisor"), tools=[architect_tool, planner_tool],
    )
    return AgentBundle(supervisor, architect, planner, architect_tool, planner_tool, check_candidate)
