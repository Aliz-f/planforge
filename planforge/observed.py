"""Journal capture for one provider turn; shared lifecycle uses RunManager."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from planforge.journal import JournalError
from planforge.clarification import MAX_ROUNDS
from planforge.journal_capture import ExecutionCapture
from planforge.journal_store import JournalStore
from planforge.orchestration import _result, run_plan
from planforge.schemas import PlanResult
from planforge.project_actions import AcceptedProjectPlan
from planforge.runtime import RunState
from planforge.validation import validate_plan


@dataclass(frozen=True)
class ObservedRun:
    result: PlanResult
    run: dict
    recovery_code: str | None = None
    memory_acceptance: AcceptedProjectPlan | None = field(default=None,repr=False)


def _safe_snapshot(settings, capacity, critic_enabled, history, mode):
    return {"provider": "lehmus", "model": settings.model, "api_mode": settings.api_mode,
            "capacity_hours": capacity, "critic_enabled": critic_enabled is True,
            "interactive": history is not None, "capture_mode": mode,
            "run_timeout_seconds": settings.run_timeout_seconds,
            "max_tool_calls": settings.max_tool_calls, "max_revisions": settings.max_revisions,
            "rag_top_k": settings.rag_top_k,
            "max_model_turns": settings.max_model_turns,
            "provider_attempt_timeout_seconds":settings.provider_attempt_timeout_seconds,
            "max_provider_retries":settings.max_provider_retries,
            "max_input_chars": settings.max_input_chars,
            "max_queued_runs": settings.max_queued_runs,
            "auto_retry_run":settings.auto_retry_run,"max_run_retries":settings.max_run_retries}


def _journal_failure(capacity, critic_enabled):
    return _result("error", capacity, "Execution journal capture failed.",
                   "Inspect local journal storage, quota and permissions before retrying.",
                   critic_requested=critic_enabled is True)


async def run_observed_plan(request, project_id, allow_save, settings, *,
                            capacity_hours=None, clarification_history=None, critic_enabled=False,
                            store=None, session_id=None, parent_run_id=None, attempt=1,
                            capture_mode=None, runner=None, on_created=None,
                            _managed_record=None, cancel_check=None, cancel_write_failed=None,
                            on_cancel_journal_failure=None, prior_usage=None):
    """The shared run manager and compatibility callers use the same native run_plan.

    Creates a terminal record even for preflight failure. On a journal failure,
    return a controlled error instead of an unauditable accepted plan.
    """
    capacity = validate_plan([], capacity_hours)["capacity_hours"]
    mode = capture_mode or settings.journal_mode
    if settings.journal_mode == "metadata" and mode != "metadata":
        raise JournalError("Operator policy restricts journal capture to metadata")
    store = store or JournalStore.from_settings(settings)
    if _managed_record is not None:
        record = _managed_record
        if record["state"]!="running" or record["capture_mode"]!=mode:
            raise JournalError("Managed execution requires a started run")
    else:
        record = store.create_run(session_id=session_id, project_id=project_id,
                                  parent_run_id=parent_run_id, attempt=attempt, capture_mode=mode,
                                  settings_snapshot=_safe_snapshot(settings, capacity, critic_enabled,
                                                                   clarification_history, mode))
    capture = ExecutionCapture(store, record, cancel_check=cancel_check)
    runner = runner or run_plan
    result = None
    try:
        if on_created is not None:
            on_created(record)
        capture.emit("run_start", status="started", metadata={"capture_mode": mode},
                     payload={"capture_mode": mode})
        capture.emit("request", actor="user",
                     payload={"request": request, "capacity_hours": capacity,
                              "critic_enabled": critic_enabled is True,
                              "clarification_history": clarification_history},
                     metadata={"capacity_hours": capacity, "critic_enabled": critic_enabled is True})
        if clarification_history:
            capture.emit("clarification", actor="user", payload={"answers": clarification_history},
                         metadata={"rounds": len(clarification_history)})
        kwargs = {"capacity_hours": capacity_hours, "run_context": capture}
        if clarification_history is not None:
            kwargs["clarification_history"] = clarification_history
        if critic_enabled is True:
            kwargs["critic_enabled"] = True
        capture.check_cancelled()
        if _managed_record is not None:
            try:
                # The outer guard also bounds injected runners. Cleanup and
                # synchronous I/O remain cooperative, not hard real-time.
                loop = asyncio.get_running_loop()
                deadline = loop.time()+settings.run_timeout_seconds
                async with asyncio.timeout_at(deadline) as timeout:
                    result = await runner(request, project_id, allow_save, settings, **kwargs)
                if timeout.expired() or loop.time()>=deadline:
                    raise TimeoutError
            except TimeoutError:
                result = _result("error", capacity, "Execution deadline exceeded",
                    "Simplify the request or review the configured deadline.",
                    critic_requested=critic_enabled is True)
        else:
            result = await runner(request, project_id, allow_save, settings, **kwargs)
        capture.check_cancelled()
        capture.guard()
        memory_acceptance = None
        if project_id is not None and result["status"]=="complete":
            receipt = (getattr(capture.runtime,"memory_acceptance",None)
                       if isinstance(capture.runtime,RunState) else None)
            if (not isinstance(receipt,AcceptedProjectPlan) or receipt.run_id!=record["run_id"]
                    or receipt.project_id!=project_id or not receipt.matches_result(result)):
                result = _result("incomplete",capacity,"Missing actual native project acceptance.",
                    "Retry the selected project without bypassing the native workflow.",
                    critic_requested=critic_enabled is True)
            else:
                memory_acceptance = receipt
        capture.close_open()
        if result["clarification_questions"]:
            capture.emit("clarification", actor="RequirementsEngineer",
                         payload={"questions": result["clarification_questions"],
                                  "reason": result["reason"]},
                         metadata={"questions_count": len(result["clarification_questions"])})
        artifact = capture.artifact("plan_result", "accepted" if result["status"] == "complete" else "unvalidated",
                                    result)
        metrics = capture.metrics()
        if prior_usage is not None:
            metrics["session_usage"] = session_usage(prior_usage,metrics)
        # A model-authored incomplete notice is not an application deadline.
        # Timeout results are application-owned errors, never inferred from
        # arbitrary model text containing a keyword.
        timed_out = (result["status"]=="error" and
                     result["reason"].rstrip(".")=="Execution deadline exceeded")
        code = (capture.runtime.recovery_code if capture.runtime is not None
                and result["status"] in ("error", "incomplete")
                and not result["clarification_questions"]
                and not timed_out else None)
        metrics["workflow_recovery_code"] = code
        capture.emit("metrics", payload=metrics, metadata=metrics)
        status = result["status"]
        state = ("completed" if status == "complete" else "timed_out" if timed_out
                 else "failed" if status == "error" else "incomplete")
        waiting = (_managed_record is not None and status=="incomplete"
                   and clarification_history is not None and len(clarification_history)<MAX_ROUNDS
                   and bool(result["clarification_questions"]))
        final = store.finalize(record["run_id"], state=state, outcome=status,
                session_state="waiting_for_input" if waiting else None,
                elapsed_ms=capture.elapsed(),
                summary={"status": status, "reason": result["reason"], "next_action": result["next_action"],
                         "result_artifact_id": artifact["artifact_id"], "metrics": metrics,
                         "validation_valid": result["validation"]["valid"]},
                metadata_summary={"status": status, "result_artifact_id": artifact["artifact_id"],
                                  "metrics": metrics, "validation_valid": result["validation"]["valid"]})
        if final['state'] == 'cancelled':
            raise asyncio.CancelledError
        return ObservedRun(result, final, code, memory_acceptance if final['state']=='completed'
                           and final['journal_status']!='failed' else None)
    except asyncio.CancelledError:
        # CLI Ctrl-C and external cancellation preserve a truthful terminal row
        # where storage is healthy. In-flight upstream processing may continue.
        journal_failed = capture.failed or (cancel_write_failed is not None and cancel_write_failed())
        if not capture.failed:
            try:
                capture.close_open(cancelled=True)
            except JournalError:
                journal_failed = True
        metrics = capture.metrics()
        if prior_usage is not None:
            metrics["session_usage"] = session_usage(prior_usage,metrics)
        try:
            store.finalize(record["run_id"], state="cancelled", elapsed_ms=capture.elapsed(),
                           summary={"status": "cancelled", "metrics": metrics},
                           metadata_summary={"status": "cancelled", "metrics": metrics},
                           journal_failed=journal_failed)
        except JournalError:
            if on_cancel_journal_failure is not None:
                on_cancel_journal_failure()
        raise
    except Exception as exc:
        # Never serialize exception text, traceback, provider transport or headers.
        journal_failed = capture.failed or isinstance(exc, JournalError)
        failure = _journal_failure(capacity, critic_enabled) if journal_failed else _result(
            "error", capacity, "Planning execution failed.", "Check local provider configuration and retry.",
            critic_requested=critic_enabled is True)
        if not journal_failed:
            try:
                capture.close_open()
                capture.emit("error", status="error", payload={"code": "planning_execution_failed"})
            except JournalError:
                journal_failed = True
                failure = _journal_failure(capacity, critic_enabled)
        metrics = capture.metrics()
        if prior_usage is not None:
            metrics["session_usage"] = session_usage(prior_usage,metrics)
        try:
            final = store.finalize(record["run_id"], state="failed", outcome="error",
                summary={"status": "error", "reason": failure["reason"], "metrics": metrics},
                metadata_summary={"status": "error", "metrics": metrics},
                elapsed_ms=capture.elapsed(), journal_failed=journal_failed)
        except JournalError:
            # The database may itself be unavailable. Never claim a persisted
            # terminal row or complete capture in that case.
            failure = _journal_failure(capacity, critic_enabled)
            final = {**record, "state": "failed", "outcome": "error", "journal_status": "failed",
                     "terminal_persisted": False}
        return ObservedRun(failure, final)


def session_usage(previous, metrics):
    """Cumulative observed usage; an unavailable component stays null.

    Session caps are independently guaranteed by fixed per-turn reservations
    and the bounded number of turns, not by reading diagnostic text back.
    """
    counters = metrics.get("runtime_counters", {})
    current = {
        "active_wall_ms": metrics.get("wall_duration_ms"),
        "charged_tool_calls": counters.get("charged_tool_calls"),
        "charged_model_turns": counters.get("charged_model_turns"),
        "transport_attempts": metrics.get("transport_attempts"),
        "transport_retries": metrics.get("transport_retries"),
    }
    return {key: previous.get(key,0)+value
            if type(previous.get(key,0)) is int and type(value) is int else None
            for key,value in current.items()}
