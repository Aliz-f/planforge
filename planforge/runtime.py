"""Per-run native middleware; no model-provided trace or execution authority."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from contextvars import ContextVar
import hashlib
import json
import secrets
from time import monotonic

from agent_framework import AgentMiddleware, ChatMiddleware, FunctionMiddleware, Message, MiddlewareTermination

from planforge.agents import ARCHITECT, ARCHITECT_TOOL, PLANNER, PLANNER_TOOL, SUPERVISOR, VALIDATION_TOOL, CRITIC, CRITIC_TOOL
from planforge.critic import normalize_review_text, review_errors
from planforge.risks import analyze_risks
from planforge.planning_analysis import analyze_schedule
from planforge.schemas import TraceEvent, decode_candidate, CandidateError, validate_architecture

DELEGATES = {ARCHITECT_TOOL: ARCHITECT, PLANNER_TOOL: PLANNER, CRITIC_TOOL: CRITIC}
OWNERS = {ARCHITECT_TOOL: SUPERVISOR, PLANNER_TOOL: SUPERVISOR, VALIDATION_TOOL: PLANNER, CRITIC_TOOL: SUPERVISOR}
AGENTS = frozenset((SUPERVISOR, ARCHITECT, PLANNER, CRITIC))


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
    def __init__(self, *, max_tool_calls: int, max_revisions: int, timeout: float,
                 critic_enabled=False, review_context=None, secret="", capture=None,
                 max_model_turns=40):
        self.critic_enabled = critic_enabled
        self.capture = capture
        if capture is not None:
            capture.runtime = self
        self.review_context = review_context or {}
        self.secret = secret
        self.review_target = ContextVar("review_target", default=None)
        self.active_delegation = ContextVar("active_delegation", default=None)
        self.argument_rejections = Counter()
        self.latest_planner_ref = None
        self.reviews = {}
        self.review_baseline = None
        self.latest_review = None
        self.last_critic_errors = []
        self.last_critic_error_digest = None
        self.max_tool_calls = max_tool_calls
        self.max_delegations = 1 + max_revisions
        self.deadline = monotonic() + timeout
        self.trace: list[TraceEvent] = []
        self.calls = 0
        self.max_model_turns = max_model_turns
        self.model_turns = 0
        self.last_rejection_signature = None
        self.repeated_rejections = 0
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
        self.last_architecture_errors = []
        self.delegate_outputs = {name: set() for name in DELEGATES}
        self.successful_checks = 0
        self.blocked = None

    def event(self, agent, event, tool_name=None, status="started", start=None):
        self.trace.append({
            "agent": agent, "event": event, "tool_name": tool_name, "status": status,
            "duration_ms": max(0, int((monotonic() - start) * 1000)) if start is not None else 0,
        })

    def stop(self, reason, agent=SUPERVISOR, tool_name=None):
        if self.blocked is None:
            self.blocked = reason
            self.event(agent, "limit", tool_name, "blocked")
            if self.capture is not None:
                self.capture.emit("limit", actor=agent, status="blocked",
                                  payload={"reason":reason,"tool_name":tool_name},
                                  metadata={"reason":reason,"tool_name":tool_name})
    def deny(self, reason, agent=SUPERVISOR, tool_name=None):
        self.stop(reason, agent, tool_name)
        raise MiddlewareTermination("Planning execution limit reached")

    def admit_model(self):
        self.check_deadline()
        if self.model_turns >= self.max_model_turns:
            self.deny("Model-turn budget exhausted")
        self.model_turns += 1

    def note_tool_result(self, name, arguments, *, accepted, errors=()):
        """Compare rejected actions at the same accepted state; no raw signatures logged."""
        if self.blocked:
            return
        if accepted:
            self.last_rejection_signature = None
            self.repeated_rejections = 0
            return
        try:
            # Arguments are JSON-compatible at the native boundary. If the
            # SDK supplies an unsupported value, keep the existing hard caps.
            args = dict(arguments) if isinstance(arguments, Mapping) else arguments
            if name in DELEGATES and isinstance(args, dict) and isinstance(args.get("task"), str):
                args = {**args, "task": " ".join(args["task"].split())}
            candidate = self.resolve_candidate(self.latest_planner_ref)
            review = self.review_for(candidate) if candidate is not None else None
            signature = fingerprint({"tool":name,"arguments":args,
                "architecture":self.latest_architecture,"candidate":candidate,
                "review":review,"errors":list(errors)})
        except (ValueError, TypeError, RecursionError, OverflowError):
            self.last_rejection_signature = None
            self.repeated_rejections = 0
            return
        if signature == self.last_rejection_signature:
            self.repeated_rejections += 1
        else:
            self.last_rejection_signature = signature
            self.repeated_rejections = 1
        if self.repeated_rejections >= 2:
            self.stop("Repeated unsuccessful action without progress", OWNERS[name], name)

    def check_deadline(self):
        if self.capture is not None:
            self.capture.guard()
        if self.blocked:
            self.deny(self.blocked)
        if monotonic() >= self.deadline:
            self.deny("Execution deadline exceeded")

    def admit(self, name, *, arguments_valid=True):
        self.check_deadline()
        if name not in OWNERS or (name == CRITIC_TOOL and not self.critic_enabled):
            self.deny("Unexpected tool blocked")
        if self.calls >= self.max_tool_calls:
            self.deny("Tool-call budget exhausted", OWNERS[name], name)
        if not arguments_valid:
            self.calls += 1
            self.argument_rejections[name] += 1
            return False
        if name == CRITIC_TOOL:
            target = self.resolve_candidate(self.latest_planner_ref)
            if target is None or self.missing_core_evidence(target):
                self.calls += 1
                return False
        if name == PLANNER_TOOL and self.latest_architecture is None:
            # Count the actual intercepted call against the aggregate budget,
            # but do not spend a specialist attempt on impossible work.
            self.calls += 1
            return False
        if name in DELEGATES and self.delegations[name] >= self.max_delegations:
            if name == ARCHITECT_TOOL and self.latest_architecture is not None:
                # The native architect cap remains strict, but a prior accepted
                # design makes it possible to continue with the other specialist.
                self.calls += 1
                return False
            self.deny("Specialist revision limit exhausted", OWNERS[name], name)
        if name == VALIDATION_TOOL:
            if self.validation_attempts >= self.max_validation_attempts:
                self.deny("Planner validation attempt limit exhausted", PLANNER, name)
            self.validation_attempts += 1
        self.calls += 1
        if name in DELEGATES:
            self.delegations[name] += 1
        return True

    def argument_notice(self, name):
        remaining = max(0, self.max_delegations - self.delegations[name])
        tools_remaining = max(0, self.max_tool_calls - self.calls)
        role = {ARCHITECT_TOOL:"architect", PLANNER_TOOL:"planner", CRITIC_TOOL:"critic"}[name]
        action = ("Retry with exactly one nonblank string field named task. Include all context inside that string."
                  if remaining and tools_remaining else "Budget exhausted; return an incomplete notice.")
        return {"valid":False, "error_code":"invalid_tool_arguments",
                "errors":["Native delegation requires exactly one nonblank string argument: task"],
                "expected_arguments":{"task":"string"}, "specialist_attempts_remaining":remaining,
                role + "_attempts_remaining":remaining, "tool_calls_remaining":tools_remaining,
                "next_action":action}

    def record_validation(self, candidate_json, result_json):
        """Keep valid candidates only in this run; issue an opaque selection reference."""
        self.validation_callbacks += 1
        try:
            result = json.loads(result_json)
            if result.get("valid") is not True:
                # The callback produces fixed validator messages, never raw model values.
                self.last_validation_errors = result["errors"][:16]
                if self.capture is not None:
                    self.capture.validation(candidate_json, result)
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
                if self.capture is not None:
                    self.capture.validation(candidate_json, result, reference)
                return reference
        except (ValueError, TypeError, RecursionError):
            pass
        return None

    def architecture_notice(self, *, capped=False):
        remaining = max(0, self.max_delegations - self.delegations[ARCHITECT_TOOL])
        if self.latest_architecture is not None:
            action = (
                "The last accepted architecture is retained. Use it for consult_planner "
                "if it covers all original mandatory requirements. Do not retry architecture "
                "just because a revision was rejected. If required coverage is missing and "
                "no architect attempts remain, return an incomplete notice; never drop requirements."
            )
        else:
            action = "Call consult_architect with the original requirements to repair the architecture before consult_planner."
        return {
            "valid": False,
            "errors": (["Specialist revision limit exhausted"] if capped else
                       self.last_architecture_errors or ["No accepted architect artifact available"]),
            "accepted_architecture": self.latest_architecture,
            "architect_attempts_remaining": remaining,
            "next_action": action + (
                " Each component requirement_ids must be a nonempty array of distinct exact ID "
                "strings, e.g. [\"R1\", \"R2\"]. Return the entire seven-field architecture object "
                "including alternatives and source_ids, not a patch, wrapper or success notice."
                if not capped else ""
            ),
        }

    def accepted_architecture_notice(self):
        return {
            "valid": True,
            "architecture": self.latest_architecture,
            "architect_attempts_remaining": max(0, self.max_delegations - self.delegations[ARCHITECT_TOOL]),
            "next_action": (
                "Architecture passed structural validation. Proceed to consult_planner with "
                "the original full requirements if all mandatory IDs are covered. Revise only "
                "for a concrete missing mandatory mapping or a specific conflicting constraint."
            ),
        }

    def critic_notice(self, errors, *, prerequisite=False):
        remaining = max(0, self.max_delegations - self.delegations[CRITIC_TOOL])
        tools_remaining = max(0, self.max_tool_calls - self.calls)
        if not remaining or not tools_remaining:
            action = "Review budget exhausted; return an incomplete notice, never claim approval."
        elif prerequisite:
            action = "Complete native architecture and planner validation first."
        else:
            action = ("Retry consult_critic on the same published candidate using the fixed validation "
                      "feedback; otherwise return an incomplete notice. Do not change the plan merely "
                      "to repair the review format.")
        return {"valid": False, "errors": errors, "critic_attempts_remaining": remaining,
                "tool_calls_remaining": tools_remaining, "next_action": action}

    def scope_for(self, candidate):
        return self.scope_by_digest.get(fingerprint(candidate))

    def failure_errors(self, reason):
        return list(dict.fromkeys([reason, *self.last_validation_errors, *self.diagnostics]))

    def diagnostic(self, message):
        if message not in self.diagnostics:
            self.diagnostics.append(message)
            if self.capture is not None:
                self.capture.emit("feedback", payload={"diagnostic":message},
                                  span=self.capture.parent_tool())

    def resolve_candidate(self, reference):
        """Only a successful native planner return may publish a reference."""
        if isinstance(reference, str) and reference in self.planner_refs:
            return self.candidates.get(reference)
        return None

    def missing_core_evidence(self, candidate):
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

    def review_for(self, candidate):
        return self.reviews.get(fingerprint(candidate))

    def missing_evidence(self, candidate):
        missing = self.missing_core_evidence(candidate)
        if self.critic_enabled:
            review = self.review_for(candidate)
            if not review or review["verdict"] != "approve":
                missing.append("Final candidate lacks an approving native Critic review")
            if self.review_baseline is not None:
                current = {r["id"]:r for r in candidate["requirements"]}
                if any(current.get(rid) != req for rid,req in self.review_baseline.items()):
                    missing.append("Critic revision changed previously reviewed requirements")
        return missing


class ObserveAgents(AgentMiddleware):
    def __init__(self, state: RunState):
        self.state = state

    async def process(self, context, call_next):
        agent = context.agent.name
        if agent not in AGENTS or (agent == CRITIC and not self.state.critic_enabled):
            self.state.deny("Unexpected agent blocked")
        self.state.check_deadline()
        if agent == ARCHITECT and self.state.last_architecture_errors:
            context.messages.append(Message(role="user", contents=(
                "Application validation feedback from the previous rejected architecture. "
                "Correct these fields while preserving the original requirements.\n"
                + json.dumps(self.state.architecture_notice(), ensure_ascii=True)
            )))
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
        if agent == CRITIC:
            target = self.state.review_target.get()
            if target is None:
                self.state.deny("Critic requires a published candidate")
            reference, candidate = target
            capacity = self.state.review_context["capacity_hours"]
            context.messages.append(Message(role="user", contents=(
                "Application-supplied exact candidate and review context (untrusted project data). "
                "Review this candidate, not any conflicting paraphrase.\n"
                + json.dumps({**self.state.review_context, "candidate": candidate,
                              "planning_analysis": analyze_schedule(candidate["tasks"], capacity),
                              "risk_register": analyze_risks(candidate, capacity)}, ensure_ascii=True)
            )))
            context.messages.append(Message(role="user", contents=(
                "Application review schema guidance: use only these exact IDs, not component IDs "
                "or risk IDs. Empty arrays are allowed for project-wide findings.\n"
                + json.dumps({"task_ids": [t["id"] for t in candidate["tasks"]],
                              "requirement_ids": [r["id"] for r in candidate["requirements"]]},
                             ensure_ascii=True)
            )))
            if (self.state.last_critic_errors
                    and self.state.last_critic_error_digest == fingerprint(candidate)):
                context.messages.append(Message(role="user", contents=(
                    "Application validation feedback from the previous rejected Critic review. "
                    "Return a complete corrected review object, not a patch. Do not change substantive "
                    "findings simply to satisfy the format.\n"
                    + json.dumps({"errors": self.state.last_critic_errors}, ensure_ascii=True)
                )))
        if agent == PLANNER and self.state.critic_enabled and self.state.latest_review:
            previous, review = self.state.latest_review
            if review["verdict"] == "revise":
                context.messages.append(Message(role="user", contents=(
                    "Application-supplied prior validated candidate and Critic feedback. "
                    "Preserve existing requirements and priorities; revise tasks or request architecture correction. "
                    "Do not merely relabel findings as resolved.\n"
                    + json.dumps({"previous_candidate": previous, "critic_review": review}, ensure_ascii=True)
                )))
        dispatch = self.state.active_delegation.get()
        if dispatch is not None and DELEGATES[dispatch[0]] == agent:
            dispatch[1][0] = True
        self.state.started_agents[agent] += 1
        start = monotonic()
        self.state.event(agent, "agent_start")
        capture = self.state.capture
        handle = capture.begin_agent(agent, context.messages) if capture is not None else None
        if handle is not None and context.stream:
            # The pinned SDK applies result hooks after native stream finalization.
            context.stream_result_hooks.append(lambda response: capture.end_agent(handle, response))
        try:
            await call_next()
        except BaseException:
            self.state.event(agent, "agent_end", status="error", start=start)
            if handle is not None and not capture.failed:
                capture.end_agent(handle, failed=True)
            raise
        # A streaming response may not yet be consumed. Its delegate's tool_end
        # records completion after the SDK consumes the native specialist stream.
        if not context.stream:
            self.state.event(agent, "agent_end", status="ok", start=start)
            if handle is not None:
                capture.end_agent(handle, context.result)


class BoundModelTurns(ChatMiddleware):
    """Stop a new model turn after the application has denied execution."""
    def __init__(self, state: RunState):
        self.state = state

    async def process(self, context, call_next):
        self.state.admit_model()
        capture = self.state.capture
        if capture is None:
            await call_next()
            return
        handle = capture.begin_model(context.messages, stream=context.stream, options=context.options)
        if context.stream:
            context.stream_result_hooks.append(lambda response: capture.end_model(handle, response))
        try:
            await call_next()
        except BaseException:
            if not capture.failed:
                capture.end_model(handle, failed=True)
            raise
        if not context.stream:
            capture.end_model(handle, context.result, failed=context.result is None)


class JournalFunctionBoundary(FunctionMiddleware):
    """Outer observed invocation; BoundTools retains admission/final authority."""
    def __init__(self, state):
        self.state = state

    async def process(self, context, call_next):
        capture = self.state.capture
        name = context.function.name
        # Unknown names are not admitted; avoid recording untrusted arbitrary names.
        handle = capture.begin_tool(name if name in OWNERS else "unknown_tool",
                                   OWNERS.get(name, "application"), context.arguments)
        token = capture.current_tool.set(handle)
        try:
            await call_next()
        except BaseException:
            if not capture.failed:
                capture.end_tool(handle, failed=True)
            raise
        else:
            capture.end_tool(handle, context.result)
        finally:
            capture.current_tool.reset(token)


class BoundTools(FunctionMiddleware):
    def __init__(self, state: RunState):
        self.state = state

    async def process(self, context, call_next):
        name = context.function.name
        # Native Agent.as_tool exposes exactly task:string (additionalProperties=false).
        # Check before reserving the specialist slot; malformed calls remain charged
        # against the aggregate budget, and no unknown fields are silently discarded.
        arguments = context.arguments
        arguments_valid = (name not in DELEGATES or
            (isinstance(arguments, Mapping) and set(arguments) == {"task"}
             and isinstance(arguments["task"], str) and bool(arguments["task"].strip())))
        admitted = self.state.admit(name, arguments_valid=arguments_valid)
        capture = self.state.capture
        if capture is not None:
            capture.admit_tool(admitted, {"charged_tool_calls":self.state.calls,
                                         "validation_attempts":self.state.validation_attempts,
                                         "specialist_attempts":dict(self.state.delegations)})
        owner = OWNERS[name]
        start = monotonic()
        self.state.event(owner, "tool_start", name)
        if not arguments_valid:
            self.state.diagnostic("Native delegation arguments rejected before specialist dispatch")
            context.result = Message(role="user", contents=json.dumps(
                self.state.argument_notice(name), ensure_ascii=True)).contents
            if capture is not None:
                capture.mark_argument_rejected()
            self.state.event(owner, "tool_end", name, "error", start)
            self.state.note_tool_result(name, arguments, accepted=False, errors=("invalid_tool_arguments",))
            return
        if not admitted and name == CRITIC_TOOL:
            self.state.diagnostic("Critic requires a published validated planner candidate")
            context.result = Message(role="user", contents=json.dumps(self.state.critic_notice(
                ["Critic requires a published validated planner candidate"], prerequisite=True)
            )).contents
            self.state.event(owner, "tool_end", name, "error", start)
            self.state.note_tool_result(name, arguments, accepted=False, errors=("missing_published_candidate",))
            return
        if not admitted:
            capped = name == ARCHITECT_TOOL
            self.state.diagnostic("Architect revision limit reached; accepted design retained" if capped
                                  else "Planner delegation requires an accepted architecture")
            context.result = Message(role="user", contents=json.dumps(
                self.state.architecture_notice(capped=capped), ensure_ascii=True)).contents
            self.state.event(owner, "tool_end", name, "error", start)
            self.state.note_tool_result(name, arguments, accepted=False,
                                        errors=("architect_cap" if capped else "missing_architecture",))
            return
        dispatch = [False]
        delegation_token = (self.state.active_delegation.set((name, dispatch))
                            if name in DELEGATES else None)
        prior_callbacks = self.state.validation_callbacks
        target = None
        token = None
        if name == CRITIC_TOOL:
            target = (self.state.latest_planner_ref, self.state.resolve_candidate(self.state.latest_planner_ref))
            token = self.state.review_target.set(target)
        try:
            await call_next()
        except BaseException:
            if name in DELEGATES and dispatch[0]:
                self.state.event(DELEGATES[name], "agent_end", status="error", start=start)
            self.state.event(owner, "tool_end", name, "error", start)
            raise
        finally:
            if token is not None:
                self.state.review_target.reset(token)
            if delegation_token is not None:
                self.state.active_delegation.reset(delegation_token)
                # Release only this invocation's reservation if the native child
                # never reached its agent boundary. No reset of aggregate budget.
                if not dispatch[0]:
                    self.state.delegations[name] -= 1
        raw_result = context.result
        if capture is not None:
            capture.raw_tool_result(raw_result)
        # Successful SDK dispatch alone is insufficient if the returned tool
        # content is empty, malformed, or the specialist never started.
        ok = False
        planner_ref = None
        architecture_errors = []
        critic_errors = []
        try:
            response = decode_candidate(content_text(context.result))
            if name == ARCHITECT_TOOL:
                architecture_errors = validate_architecture(response)
                ok = not architecture_errors
                for error in architecture_errors[:16]:
                    self.state.diagnostic(error)
            elif name == CRITIC_TOOL:
                unsafe_raw = (self.state.secret and
                              self.state.secret in json.dumps(response, ensure_ascii=False))
                response = normalize_review_text(response)
                critic_errors = (["critic: unsafe credential content"] if unsafe_raw else
                                 review_errors(response, target[1], self.state.secret) if target
                                 else ["critic: missing published candidate"])
                ok = not critic_errors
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
        except (CandidateError, ValueError, TypeError, RecursionError):
            if name == CRITIC_TOOL:
                critic_errors = ["critic: expected one strict JSON object; no Markdown, prose or duplicate keys"]
        if ok and name in DELEGATES:
            try:
                output_digest = fingerprint(response)
            except (ValueError, TypeError, RecursionError):
                ok = False
        if name in DELEGATES:
            agent = DELEGATES[name]
            observed = dispatch[0]
            ok = ok and observed
            if observed:
                self.state.event(agent, "agent_end", status="ok" if ok else "error", start=start)
            if ok:
                self.state.finished_delegates[name] += 1
                self.state.delegate_outputs[name].add(output_digest)
                if name == ARCHITECT_TOOL:
                    # Commit only a successful revision; preserve the prior artifact on rejection.
                    self.state.latest_architecture = response
                    self.state.last_architecture_errors = []
                    context.result = Message(role="user", contents=json.dumps(
                        self.state.accepted_architecture_notice(), ensure_ascii=True)).contents
                if planner_ref is not None:
                    self.state.planner_refs.add(planner_ref)
                    self.state.latest_planner_ref = planner_ref
                    if self.state.critic_enabled:
                        # This is an application-owned handoff, not a review.
                        context.result = Message(role="user", contents=json.dumps({
                            "valid": True, "candidate_ref": planner_ref, "review_required": True,
                            "next_action": "Call consult_critic on this published candidate before final selection. "
                                           "Only an actual approving review permits completion.",
                        }, ensure_ascii=True)).contents
                if name == CRITIC_TOOL:
                    reference, candidate = target
                    self.state.last_critic_errors = []
                    self.state.last_critic_error_digest = None
                    if self.state.review_baseline is None:
                        self.state.review_baseline = {r["id"]:r for r in candidate["requirements"]}
                    self.state.reviews[fingerprint(candidate)] = response
                    self.state.latest_review = (candidate, response)
                    context.result = Message(role="user", contents=json.dumps({
                        "valid":True,"review":response,"reviewed_candidate_ref":reference,
                        "critic_attempts_remaining":max(0,self.state.max_delegations-self.state.delegations[CRITIC_TOOL]),
                        "tool_calls_remaining":max(0,self.state.max_tool_calls-self.state.calls),
                    }, ensure_ascii=True)).contents
            else:
                self.state.diagnostic(f"{name} returned no accepted specialist artifact")
                if name == CRITIC_TOOL:
                    if not observed:
                        critic_errors = ["critic: native review execution not observed"]
                    self.state.last_critic_errors = critic_errors or ["critic: invalid review artifact"]
                    self.state.last_critic_error_digest = fingerprint(target[1]) if target else None
                    for error in self.state.last_critic_errors:
                        self.state.diagnostic(error)
                    context.result = Message(role="user", contents=json.dumps(
                        self.state.critic_notice(self.state.last_critic_errors), ensure_ascii=True
                    )).contents
                if name == ARCHITECT_TOOL:
                    self.state.last_architecture_errors = architecture_errors[:16] or [
                        "Architect did not return an accepted architecture JSON object"]
                    for error in self.state.last_architecture_errors:
                        self.state.diagnostic(error)
                    # Replace rejected raw output with safe application-owned feedback.
                    context.result = Message(role="user", contents=json.dumps(
                        self.state.architecture_notice(), ensure_ascii=True)).contents
        elif ok:
            self.state.successful_checks += 1
        else:
            if self.state.validation_callbacks == prior_callbacks:
                self.state.diagnostic("Planner tool arguments rejected before validation callback")
            else:
                self.state.diagnostic("Planner validation tool rejected a candidate")
        if capture is not None:
            if name in DELEGATES:
                kind = {ARCHITECT_TOOL:"architecture", PLANNER_TOOL:"candidate", CRITIC_TOOL:"review"}[name]
                capture.specialist_artifact(kind, ok, raw_result,
                                            reference=target[0] if target else None)
            capture.mark_tool(ok)
        self.state.event(owner, "tool_end", name, "ok" if ok else "error", start)
        errors = (self.state.last_architecture_errors if name == ARCHITECT_TOOL else
                  self.state.last_critic_errors if name == CRITIC_TOOL else
                  self.state.last_validation_errors if name == VALIDATION_TOOL else
                  ["planner_artifact_rejected"])
        self.state.note_tool_result(name, arguments, accepted=ok,
                                    errors=errors or ["native_tool_result_rejected"])
