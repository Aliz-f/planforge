"""Capture actual visible native SDK boundaries, without serializing SDK objects.

Pinned Agent Framework 1.26.0 ChatContext/AgentContext stream_result_hooks
observe finalized streams. Only Content.type=text/function_call/function_result
and fixed public error markers are inspected; reasoning/protected data are never
read. Chat responses, not aggregate AgentResponse usage, drive token metrics.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass
from time import monotonic

from agent_framework import Content, Message

from planforge.journal import ACTORS, JournalError, new_id

_USAGE_KEYS = ("input_token_count", "output_token_count", "total_token_count")
_KNOWN_ROLES = frozenset(("system", "developer", "user", "assistant", "tool"))


def visible_value(value, depth=0, budget=None):
    """Allowlisted SDK content projection. Never read raw/hidden reasoning fields."""
    if budget is None:
        budget = [4096]
    budget[0] -= 1
    if depth > 16 or budget[0] < 0:
        return {"omitted": "projection_limit"}
    if isinstance(value, Message):
        return {"role": value.role if value.role in _KNOWN_ROLES else "unknown",
                "contents": visible_value(value.contents, depth + 1, budget)}
    if isinstance(value, Content):
        kind = value.type
        if kind == "text":
            return {"type": "text", "text": value.text}
        if kind == "function_call":
            return {"type": "function_call", "name": value.name, "call_id": value.call_id,
                    "arguments": visible_value(value.arguments, depth + 1, budget)}
        if kind == "function_result":
            return {"type": "function_result", "call_id": value.call_id,
                    "result": visible_value(value.result, depth + 1, budget)}
        if kind == "error":
            # Never log provider exception text or raw error_details.
            return {"type": "error", "omitted": "provider_error_details"}
        if kind == "text_reasoning":
            return {"omitted": "hidden_reasoning"}
        if kind == "usage":
            return {"type": "usage", "usage": usage_fields(value.usage_details)}
        return {"omitted": "unsupported_content_type"}
    if value is None or type(value) in (str, int, float, bool):
        return value
    if isinstance(value, Mapping):
        out = {}
        for i, (k, v) in enumerate(value.items()):
            if i >= 512 or budget[0] <= 0:
                out["__omitted__"] = "projection_item_limit"
                break
            if type(k) is str:
                out[k] = visible_value(v, depth + 1, budget)
        return out
    if isinstance(value, (list, tuple)):
        result = []
        for i, item in enumerate(value):
            if i >= 512 or budget[0] <= 0:
                result.append({"omitted": "projection_item_limit"})
                break
            result.append(visible_value(item, depth + 1, budget))
        return result
    return {"omitted": "unsupported_value_type"}


def visible_messages(messages):
    if not isinstance(messages, (list, tuple)):
        return {"omitted": "messages_unavailable"}
    return visible_value(messages)


def response_payload(response):
    if response is None:
        return {"omitted": "response_unavailable"}
    return {"messages": visible_messages(getattr(response, "messages", None)),
            "model": getattr(response, "model", None),
            "finish_reason": getattr(response, "finish_reason", None)
                if isinstance(getattr(response, "finish_reason", None), str) else None}


def usage_fields(usage):
    def valid(value):
        return value if type(value) is int and 0 <= value <= 2**53 - 1 else None
    return {key: valid(usage.get(key)) if isinstance(usage, Mapping) else None
            for key in _USAGE_KEYS}


@dataclass
class Span:
    span_id: str
    parent_span_id: str | None
    actor: str
    kind: str
    started: float
    tool_name: str | None = None
    admitted: bool = False
    dispatched: bool = False
    reason_code: str | None = None
    outcome: str | None = None
    closed: bool = False


class ExecutionCapture:
    """One trusted, run-local journal writer and logical counters.

    Writes occur before events become queryable. No message is sent back to an
    agent from the journal. A failed write is sticky; no silent fallback.
    """
    def __init__(self, store, record, *, cancel_check=None):
        self.store = store
        self.record = record
        self.run_id = record["run_id"]
        self.started = monotonic()
        self.current_tool = ContextVar("journal_tool", default=None)
        self.active_agents = {}
        self.open_spans = {}
        self.counts = Counter()
        self.usage_sums = Counter()
        self.usage_coverage = Counter()
        self.failed = False
        self.runtime = None
        self.cancel_check = cancel_check

    def elapsed(self):
        return max(0, int((monotonic() - self.started) * 1000))

    def check_cancelled(self):
        if self.cancel_check is not None and self.cancel_check():
            import asyncio
            raise asyncio.CancelledError

    def guard(self):
        if self.failed:
            raise JournalError("Execution journal capture failed")

    def emit(self, kind, *, actor="application", status="info", payload=None,
             span=None, metadata=None):
        self.guard()
        try:
            return self.store.append_event(self.run_id, kind=kind, actor=actor, status=status,
                payload=payload, elapsed_ms=self.elapsed(),
                span_id=span.span_id if span else None,
                parent_span_id=span.parent_span_id if span else None, metadata=metadata)
        except JournalError:
            self.failed = True
            raise

    def artifact(self, kind, validation_status, payload, *, actor="application", span=None,
                 artifact_id=None):
        self.guard()
        try:
            return self.store.put_artifact(self.run_id, kind=kind, validation_status=validation_status,
                payload=payload, actor=actor, elapsed_ms=self.elapsed(),
                span_id=span.span_id if span else None,
                parent_span_id=span.parent_span_id if span else None, artifact_id=artifact_id)
        except JournalError:
            self.failed = True
            raise

    def parent_tool(self):
        return self.current_tool.get()

    def agent_span(self):
        tool = self.parent_tool()
        return self.active_agents.get(tool.span_id if tool else None)

    def span(self, kind, actor, parent=None, tool_name=None):
        handle = Span(new_id(), parent.span_id if parent else None, actor, kind, monotonic(), tool_name)
        self.open_spans[handle.span_id] = handle
        return handle

    def close(self, handle):
        handle.closed = True
        self.open_spans.pop(handle.span_id, None)

    @staticmethod
    def duration(handle):
        return max(0, int((monotonic() - handle.started) * 1000))

    def begin_agent(self, agent, messages):
        parent = self.parent_tool()
        if parent is not None:
            self.mark_dispatched(parent)
        handle = self.span("agent", agent, parent)
        self.active_agents[parent.span_id if parent else None] = handle
        self.counts["agent_invocations"] += 1
        self.emit("agent_start", actor=agent, status="started", span=handle,
                  payload={"messages": visible_messages(messages)}, metadata={"agent": agent})
        return handle

    def end_agent(self, handle, response=None, *, failed=False):
        if handle.closed:
            return response
        self.counts["agent_ends"] += 1
        if failed:
            self.counts["agent_errors"] += 1
        self.emit("agent_end", actor=handle.actor, status="error" if failed else "ok", span=handle,
                  payload={"duration_ms": self.duration(handle), "response": response_payload(response)}
                      if not failed else {"duration_ms": self.duration(handle), "error": "agent_execution_failed"},
                  metadata={"duration_ms": self.duration(handle)})
        self.active_agents.pop(handle.parent_span_id, None)
        self.close(handle)
        return response

    def begin_model(self, messages, *, stream, options=None):
        parent = self.agent_span()
        actor = parent.actor if parent else "application"
        handle = self.span("model", actor, parent)
        self.counts["model_turns"] += 1
        # In the locked ChatCompletionClient, _prepare_options prepends the
        # actual options.instructions as system messages after ChatMiddleware.
        # Record the observed instruction field separately from context.messages
        # (SDK may deduplicate leading messages); never serialize other options.
        instructions = options.get("instructions") if isinstance(options, Mapping) else None
        if isinstance(instructions, str):
            instructions = [instructions]
        system = [{"role": "system", "contents": [{"type": "text", "text": part}]}
                  for part in instructions[:128] if isinstance(part, str) and part.strip()
                  ] if isinstance(instructions, (list, tuple)) else []
        self.emit("model_request", actor=actor, status="started", span=handle,
                  payload={"messages": visible_messages(messages), "system_instructions": system,
                           "instructions_source": "sdk_options.instructions", "stream": bool(stream)},
                  metadata={"stream": bool(stream)})
        return handle

    def end_model(self, handle, response=None, *, failed=False):
        if handle.closed:
            return response
        details = usage_fields(getattr(response, "usage_details", None)) if not failed else usage_fields(None)
        if failed:
            self.counts["model_errors"] += 1
        else:
            self.counts["model_responses"] += 1
            for key, value in details.items():
                if value is not None:
                    self.usage_sums[key] += value
                    self.usage_coverage[key] += 1
        meta = {"duration_ms": self.duration(handle), "usage": details}
        self.emit("model_error" if failed else "model_response", actor=handle.actor,
                  status="error" if failed else "ok", span=handle,
                  payload={**meta, **({"error": "model_execution_failed"} if failed
                                    else response_payload(response))}, metadata=meta)
        self.close(handle)
        return response

    def begin_tool(self, name, owner, arguments):
        parent = self.agent_span()
        handle = self.span("tool", owner, parent, tool_name=name)
        self.counts["tool_requests"] += 1
        self.emit("tool_requested", actor=owner, status="started", span=handle,
                  payload={"tool_name": name, "arguments": visible_value(arguments)},
                  metadata={"tool_name": name})
        return handle

    def admit_tool(self, admitted, counters):
        handle = self.parent_tool()
        if handle is None:
            return
        handle.admitted = bool(admitted)
        if admitted:
            self.counts["tool_admitted"] += 1
            self.emit("tool_start", actor=handle.actor, status="started", span=handle,
                      payload={"tool_name": handle.tool_name, "counters": counters},
                      metadata={"tool_name": handle.tool_name, "counters": counters})

    def mark_dispatched(self, handle):
        if not handle.dispatched:
            handle.dispatched = True
            self.counts["tool_dispatched"] += 1

    def mark_argument_rejected(self):
        handle = self.parent_tool()
        if handle is not None:
            handle.reason_code = "invalid_tool_arguments"
            self.counts["tool_argument_rejected"] += 1

    def raw_tool_result(self, value):
        handle = self.parent_tool()
        if handle is None:
            return
        self.counts["tool_native_returned"] += 1
        self.emit("tool_result", actor=handle.actor, span=handle,
                  payload={"tool_name": handle.tool_name, "stage": "native_result",
                           "result": visible_value(value)},
                  metadata={"tool_name": handle.tool_name, "stage": "native_result"})

    def mark_tool(self, ok, *, reason_code=None):
        handle = self.parent_tool()
        if handle:
            handle.outcome = "ok" if ok else "error"
            if reason_code is not None:
                handle.reason_code = reason_code
            if ok:
                self.counts["tool_accepted"] += 1

    def end_tool(self, handle, result=None, *, failed=False):
        if handle.closed:
            return
        status = "blocked" if not handle.admitted else ("error" if failed else handle.outcome or "error")
        self.counts["tool_" + status] += 1
        meta = {"tool_name": handle.tool_name, "duration_ms": self.duration(handle),
                "dispatched": handle.dispatched, "reason_code": handle.reason_code}
        self.emit("tool_blocked" if status == "blocked" else "tool_end", actor=handle.actor,
                  status=status, span=handle, metadata=meta,
                  payload={**meta, "stage": "application_envelope",
                           **({"error": "tool_execution_failed"} if failed else
                              {"result": visible_value(result)})})
        self.close(handle)

    def validation(self, candidate_json, result, reference=None):
        parent = self.parent_tool()
        if parent is not None:
            self.mark_dispatched(parent)
        self.counts["validation_callbacks"] += 1
        valid = isinstance(result, dict) and result.get("valid") is True
        self.counts["validations_ok" if valid else "validations_error"] += 1
        artifact_id = self.store.reference_alias(self.run_id, reference) if reference else None
        self.artifact("candidate", "accepted" if valid and reference else "rejected",
            {"stage": "planner_validation", "candidate": candidate_json or None,
             "validation": result, "candidate_ref": reference},
            actor="ProjectPlanner", span=parent, artifact_id=artifact_id)
        self.emit("validation", actor="ProjectPlanner", span=parent,
                  status="ok" if valid and reference else "error",
                  payload={"stage": "planner_validation", "validation": result,
                           "artifact_id": artifact_id}, metadata={"valid": valid and bool(reference)})

    def proposal(self, candidate):
        self.artifact("candidate", "draft", {"stage": "before_scope_optimization", "candidate": candidate},
                      actor="ProjectPlanner", span=self.parent_tool())

    def candidate_publication(self, accepted, code, reference):
        """Separate the raw response from the application-owned handoff decision."""
        self.counts["planner_publications" if accepted else "planner_publication_rejections"] += 1
        if code == "recovered_reference_echo":
            self.counts["planner_reference_recoveries"] += 1
        meta = {"stage":"candidate_publication", "reason_code":code,
                "reference_published":bool(reference and code != "legacy_exact_planning")}
        self.emit("feedback", actor="ProjectPlanner", status="accepted" if accepted else "rejected",
                  span=self.parent_tool(), metadata=meta,
                  payload={**meta, "candidate_ref":reference})

    def specialist_artifact(self, kind, accepted, raw, *, reference=None):
        handle = self.parent_tool()
        # reference is mapped at storage boundary. A review links to the
        # exact candidate artifact; it does not become an approval by logging.
        if not accepted:
            self.counts["specialist_artifact_rejections"] += 1
        self.artifact(kind, "accepted" if accepted else "rejected",
                      {"response": visible_value(raw), "reviewed_candidate_ref": reference},
                      actor={"architecture": "SoftwareArchitect", "review": "PlanCritic",
                             "candidate": "ProjectPlanner"}[kind], span=handle)

    def close_open(self, *, cancelled=False):
        # A provider stream may terminate without a finalized response. Only
        # mark the observed open span aborted; never invent completion/usage.
        for handle in reversed(list(self.open_spans.values())):
            if handle.closed:
                continue
            if handle.kind == "agent":
                self.end_agent(handle, failed=True)
            elif handle.kind == "model":
                self.end_model(handle, failed=True)
            elif handle.kind == "provider":
                meta = {"completion":"unfinalized","error_code":"cancelled" if cancelled else "response_interrupted"}
                self.emit("provider_attempt_end",actor=handle.actor,status="cancelled" if cancelled else "error",
                          payload=meta,metadata=meta,span=handle)
                self.close(handle)
            else:
                self.end_tool(handle, failed=True)

    def metrics(self):
        turns = self.counts["model_turns"]
        totals = {key: self.usage_sums[key] if turns > 0 and self.usage_coverage[key] == turns else None
                  for key in _USAGE_KEYS}
        result = {key: self.counts[key] for key in (
            "agent_invocations", "agent_ends", "agent_errors", "model_turns", "model_responses",
            "model_errors", "tool_requests", "tool_admitted", "tool_ok", "tool_error",
            "tool_blocked", "tool_dispatched", "tool_native_returned", "tool_accepted",
            "tool_argument_rejected", "planner_publications", "planner_publication_rejections",
            "planner_reference_recoveries", "validation_callbacks", "validations_ok", "validations_error",
            "specialist_artifact_rejections")}
        result.update({"wall_duration_ms": self.elapsed(), "token_usage": totals,
                       "usage_observed_subtotal": {key: self.usage_sums[key] if self.usage_coverage[key] else None
                                                  for key in _USAGE_KEYS},
                       "usage_coverage": {key: {"observed_turns": self.usage_coverage[key], "total_turns": turns}
                                          for key in _USAGE_KEYS},
                       "transport_attempts": None, "transport_retries": None})
        if self.runtime is not None:
            if self.runtime.provider_policy is not None:
                result.update(self.runtime.provider_policy.summary())
            result["runtime_counters"] = {
                "charged_tool_calls": self.runtime.calls,
                "charged_model_turns": self.runtime.model_turns,
                "model_turn_budget": self.runtime.max_model_turns,
                "repeated_rejections": self.runtime.repeated_rejections,
                "specialist_attempts": dict(self.runtime.delegations),
                "argument_rejections": dict(self.runtime.argument_rejections),
                "validation_attempts": self.runtime.validation_attempts,
                "validation_callbacks": self.runtime.validation_callbacks,
                "tool_budget": self.runtime.max_tool_calls,
                "specialist_attempt_limit": self.runtime.max_delegations,
                "validation_attempt_limit": self.runtime.max_validation_attempts,
                "advisory_attempts": dict(self.runtime.advisory_attempts),
                "advisory_attempt_limit": 2,
            }
        return result
