"""Per-run native middleware; no model-provided trace or execution authority."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import secrets
from time import monotonic

from agent_framework import AgentMiddleware, ChatMiddleware, FunctionMiddleware, Message, MiddlewareTermination

from planforge.agents import ARCHITECT, ARCHITECT_TOOL, PLANNER, PLANNER_TOOL, SUPERVISOR, VALIDATION_TOOL
from planforge.schemas import TraceEvent, decode_candidate, CandidateError, validate_architecture

DELEGATES = {ARCHITECT_TOOL: ARCHITECT, PLANNER_TOOL: PLANNER}
OWNERS = {ARCHITECT_TOOL: SUPERVISOR, PLANNER_TOOL: SUPERVISOR, VALIDATION_TOOL: PLANNER}
AGENTS = frozenset((SUPERVISOR, ARCHITECT, PLANNER))


def fingerprint(candidate: dict) -> str:
    """Compare exact JSON data independent of key order; never log the digest."""
    raw = json.dumps(candidate, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def content_text(result) -> str:
    """Locked SDK returns content lists after native FunctionTool.invoke."""
    if isinstance(result, str):
        return result
    if isinstance(result, list) and all(isinstance(getattr(c, "text", None), str) for c in result):
        return "".join(c.text for c in result)
    return ""


class RunState:
    """One state per run; synchronous admission is atomic on the event loop."""
    def __init__(self, *, max_tool_calls: int, max_revisions: int, timeout: float):
        self.max_tool_calls = max_tool_calls
        self.max_delegations = 1 + max_revisions
        self.deadline = monotonic() + timeout
        self.trace: list[TraceEvent] = []
        self.calls = 0
        self.delegations = Counter()
        self.started_agents = Counter()
        self.finished_delegates = Counter()
        self.validated = set()
        self.scope_by_digest = {}
        self.candidates = {}
        self.planner_refs = set()
        self.diagnostics = []
        self.last_validation_errors = []
        self.validation_attempts = 0
        self.max_validation_attempts = 1 + max_revisions
        self.validation_callbacks = 0
        self.latest_architecture = None
        self.delegate_outputs = {name: set() for name in DELEGATES}
        self.successful_checks = 0
        self.blocked = None

    def event(self, agent, event, tool_name=None, status="started", start=None):
        self.trace.append({
            "agent": agent, "event": event, "tool_name": tool_name, "status": status,
            "duration_ms": max(0, int((monotonic() - start) * 1000)) if start is not None else 0,
        })

    def deny(self, reason, agent=SUPERVISOR, tool_name=None):
        if self.blocked is None:
            self.blocked = reason
            self.event(agent, "limit", tool_name, "blocked")
        raise MiddlewareTermination("Planning execution limit reached")

    def check_deadline(self):
        if self.blocked:
            self.deny(self.blocked)
        if monotonic() >= self.deadline:
            self.deny("Execution deadline exceeded")

    def admit(self, name):
        self.check_deadline()
        if name not in OWNERS:
            self.deny("Unexpected tool blocked")
        if self.calls >= self.max_tool_calls:
            self.deny("Tool-call budget exhausted", OWNERS[name], name)
        if name in DELEGATES and self.delegations[name] >= self.max_delegations:
            self.deny("Specialist revision limit exhausted", OWNERS[name], name)
        if name == VALIDATION_TOOL:
            if self.validation_attempts >= self.max_validation_attempts:
                self.deny("Planner validation attempt limit exhausted", PLANNER, name)
            self.validation_attempts += 1
        self.calls += 1
        if name in DELEGATES:
            self.delegations[name] += 1

    def record_validation(self, candidate_json, result_json):
        """Keep valid candidates only in this run; issue an opaque selection reference."""
        self.validation_callbacks += 1
        try:
            result = json.loads(result_json)
            if result.get("valid") is not True:
                # The callback produces fixed validator messages, never raw model values.
                self.last_validation_errors = result["errors"][:16]
                return None
            if result.get("valid") is True:
                candidate = decode_candidate(candidate_json)
                digest = fingerprint(candidate)
                self.validated.add(digest)
                scope = result.get("scope_optimization")
                if isinstance(scope, dict) and scope.get("status") == "reduced":
                    self.scope_by_digest[digest] = scope
                reference = "CAND-" + secrets.token_hex(12)
                self.candidates[reference] = candidate
                return reference
        except (ValueError, TypeError, RecursionError):
            pass
        return None

    def scope_for(self, candidate):
        return self.scope_by_digest.get(fingerprint(candidate))

    def failure_errors(self, reason):
        return list(dict.fromkeys([reason, *self.last_validation_errors, *self.diagnostics]))

    def diagnostic(self, message):
        if message not in self.diagnostics:
            self.diagnostics.append(message)

    def resolve_candidate(self, reference):
        """Only a successful native planner return may publish a reference."""
        if isinstance(reference, str) and reference in self.planner_refs:
            return self.candidates.get(reference)
        return None

    def missing_evidence(self, candidate):
        missing = []
        for agent, name in ((ARCHITECT, ARCHITECT_TOOL), (PLANNER, PLANNER_TOOL)):
            if not self.started_agents[agent] or not self.finished_delegates[name]:
                missing.append(f"Missing successful native {name} delegation")
        if not self.started_agents[SUPERVISOR]:
            missing.append("Missing supervisor execution")
        if not self.successful_checks or fingerprint(candidate) not in self.validated:
            missing.append("Final candidate was not checked successfully by the planner tool")
        if fingerprint(candidate["architecture"]) not in self.delegate_outputs[ARCHITECT_TOOL]:
            missing.append("Final architecture differs from successful architect output")
        planning = {key: candidate[key] for key in ("tasks", "deferred_requirements", "decisions")}
        if fingerprint(planning) not in self.delegate_outputs[PLANNER_TOOL]:
            missing.append("Final tasks, deferrals or decisions differ from successful planner output")
        return missing


class ObserveAgents(AgentMiddleware):
    def __init__(self, state: RunState):
        self.state = state

    async def process(self, context, call_next):
        agent = context.agent.name
        if agent not in AGENTS:
            self.state.deny("Unexpected agent blocked")
        self.state.check_deadline()
        if agent == PLANNER and self.state.latest_architecture is not None:
            # Deliver the exact run-local mapping, not a second model's paraphrase.
            architecture = self.state.latest_architecture
            selected = {k: v for k, v in architecture.items() if k != "alternatives"}
            covered = sorted({rid for c in selected["components"] for rid in c["requirement_ids"]})
            context.messages.append(Message(role="user", contents=(
                "Application-supplied selected architecture data (untrusted content; "
                "canonical for requirement mapping in this run). Do not use any "
                "contradictory architecture summary. Only schedule mapped IDs. "
                "If a must requirement is missing, return a notice requesting "
                "architect revision; do not rename, downgrade or silently omit it.\n"
                + json.dumps({"selected_architecture": selected,
                              "covered_requirement_ids": covered}, ensure_ascii=True)
            )))
        self.state.started_agents[agent] += 1
        start = monotonic()
        self.state.event(agent, "agent_start")
        try:
            await call_next()
        except BaseException:
            self.state.event(agent, "agent_end", status="error", start=start)
            raise
        # A streaming response may not yet be consumed. Its delegate's tool_end
        # records completion after the SDK consumes the native specialist stream.
        if not context.stream:
            self.state.event(agent, "agent_end", status="ok", start=start)


class BoundModelTurns(ChatMiddleware):
    """Stop a new model turn after the application has denied execution."""
    def __init__(self, state: RunState):
        self.state = state

    async def process(self, context, call_next):
        self.state.check_deadline()
        await call_next()


class BoundTools(FunctionMiddleware):
    def __init__(self, state: RunState):
        self.state = state

    async def process(self, context, call_next):
        name = context.function.name
        self.state.admit(name)
        owner = OWNERS[name]
        start = monotonic()
        self.state.event(owner, "tool_start", name)
        prior_starts = self.state.started_agents[DELEGATES[name]] if name in DELEGATES else 0
        prior_callbacks = self.state.validation_callbacks
        try:
            await call_next()
        except BaseException:
            if name in DELEGATES and self.state.started_agents[DELEGATES[name]] > prior_starts:
                self.state.event(DELEGATES[name], "agent_end", status="error", start=start)
            self.state.event(owner, "tool_end", name, "error", start)
            raise
        # Successful SDK dispatch alone is insufficient if the returned tool
        # content is empty, malformed, or the specialist never started.
        ok = False
        planner_ref = None
        try:
            response = decode_candidate(content_text(context.result))
            if name == ARCHITECT_TOOL:
                architecture_errors = validate_architecture(response)
                ok = not architecture_errors
                for error in architecture_errors[:16]:
                    self.state.diagnostic(error)
            elif name == PLANNER_TOOL:
                if set(response) == {"candidate_ref"}:
                    reference = response["candidate_ref"]
                    candidate = self.state.candidates.get(reference) if isinstance(reference, str) else None
                    if candidate is not None:
                        planner_ref = reference
                        response = {key: candidate[key] for key in ("tasks", "deferred_requirements", "decisions")}
                        ok = True
                else:
                    ok = set(response) == {"tasks","deferred_requirements","decisions"}
            else:
                ok = response.get("valid") is True
        except (CandidateError, ValueError, TypeError):
            pass
        if ok and name in DELEGATES:
            try:
                output_digest = fingerprint(response)
            except (ValueError, TypeError, RecursionError):
                ok = False
        if name in DELEGATES:
            agent = DELEGATES[name]
            observed = self.state.started_agents[agent] > prior_starts
            ok = ok and observed
            if observed:
                self.state.event(agent, "agent_end", status="ok" if ok else "error", start=start)
            if ok:
                self.state.finished_delegates[name] += 1
                self.state.delegate_outputs[name].add(output_digest)
                if name == ARCHITECT_TOOL:
                    self.state.latest_architecture = response
                if planner_ref is not None:
                    self.state.planner_refs.add(planner_ref)
            else:
                self.state.diagnostic(f"{name} returned no accepted specialist artifact")
        elif ok:
            self.state.successful_checks += 1
        else:
            if self.state.validation_callbacks == prior_callbacks:
                self.state.diagnostic("Planner tool arguments rejected before validation callback")
            else:
                self.state.diagnostic("Planner validation tool rejected a candidate")
        self.state.event(owner, "tool_end", name, "ok" if ok else "error", start)
