"""Managed journal capture for a single provider turn; lifecycle manager follows #53."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass

from planforge.journal import JournalError
from planforge.journal_capture import ExecutionCapture
from planforge.journal_store import JournalStore
from planforge.orchestration import _result, run_plan
from planforge.schemas import PlanResult
from planforge.validation import validate_plan


@dataclass(frozen=True)
class ObservedRun:
    result: PlanResult
    run: dict


def _safe_snapshot(settings, capacity, critic_enabled, history, mode):
    return {"provider": "lehmus", "model": settings.model, "api_mode": settings.api_mode,
            "capacity_hours": capacity, "critic_enabled": critic_enabled is True,
            "interactive": history is not None, "capture_mode": mode,
            "run_timeout_seconds": settings.run_timeout_seconds,
            "max_tool_calls": settings.max_tool_calls, "max_revisions": settings.max_revisions,
            "max_model_turns": settings.max_model_turns,
            "provider_attempt_timeout_seconds":settings.provider_attempt_timeout_seconds,
            "max_provider_retries":settings.max_provider_retries,
            "max_input_chars": settings.max_input_chars}


def _journal_failure(capacity, critic_enabled):
    return _result("error", capacity, "Execution journal capture failed.",
                   "Inspect local journal storage, quota and permissions before retrying.",
                   critic_requested=critic_enabled is True)


async def run_observed_plan(request, project_id, allow_save, settings, *,
                            capacity_hours=None, clarification_history=None, critic_enabled=False,
                            store=None, session_id=None, parent_run_id=None, attempt=1,
                            capture_mode=None, runner=None, on_created=None):
    """The CLI and future run manager share the same native run_plan.

    Creates a terminal record even for preflight failure. On a journal failure,
    return a controlled error instead of an unauditable accepted plan.
    """
    capacity = validate_plan([], capacity_hours)["capacity_hours"]
    mode = capture_mode or settings.journal_mode
    if settings.journal_mode == "metadata" and mode != "metadata":
        raise JournalError("Operator policy restricts journal capture to metadata")
    store = store or JournalStore.from_settings(settings)
    record = store.create_run(session_id=session_id, project_id=project_id,
                              parent_run_id=parent_run_id, attempt=attempt, capture_mode=mode,
                              settings_snapshot=_safe_snapshot(settings, capacity, critic_enabled,
                                                               clarification_history, mode))
    capture = ExecutionCapture(store, record)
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
        result = await runner(request, project_id, allow_save, settings, **kwargs)
        capture.guard()
        capture.close_open()
        if result["clarification_questions"]:
            capture.emit("clarification", actor="RequirementsEngineer",
                         payload={"questions": result["clarification_questions"],
                                  "reason": result["reason"]},
                         metadata={"questions_count": len(result["clarification_questions"])})
        artifact = capture.artifact("plan_result", "accepted" if result["status"] == "complete" else "unvalidated",
                                    result)
        metrics = capture.metrics()
        capture.emit("metrics", payload=metrics, metadata=metrics)
        status = result["status"]
        state = ("completed" if status == "complete" else "timed_out" if "Execution deadline exceeded" in result["reason"]
                 else "failed" if status == "error" else "incomplete")
        final = store.finalize(record["run_id"], state=state, outcome=status,
                elapsed_ms=capture.elapsed(),
                summary={"status": status, "reason": result["reason"], "next_action": result["next_action"],
                         "result_artifact_id": artifact["artifact_id"], "metrics": metrics,
                         "validation_valid": result["validation"]["valid"]},
                metadata_summary={"status": status, "result_artifact_id": artifact["artifact_id"],
                                  "metrics": metrics, "validation_valid": result["validation"]["valid"]})
        return ObservedRun(result, final)
    except asyncio.CancelledError:
        # CLI Ctrl-C and external cancellation preserve a truthful terminal row
        # where storage is healthy. In-flight upstream processing may continue.
        try:
            if not capture.failed:
                capture.close_open(cancelled=True)
            store.finalize(record["run_id"], state="cancelled", elapsed_ms=capture.elapsed(),
                           summary={"status": "cancelled", "metrics": capture.metrics()},
                           metadata_summary={"status": "cancelled", "metrics": capture.metrics()},
                           journal_failed=capture.failed)
        except JournalError:
            pass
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
        try:
            final = store.finalize(record["run_id"], state="failed", outcome="error",
                summary={"status": "error", "reason": failure["reason"], "metrics": capture.metrics()},
                metadata_summary={"status": "error", "metrics": capture.metrics()},
                elapsed_ms=capture.elapsed(), journal_failed=journal_failed)
        except JournalError:
            # The database may itself be unavailable. Never claim a persisted
            # terminal row or complete capture in that case.
            failure = _journal_failure(capacity, critic_enabled)
            final = {**record, "state": "failed", "outcome": "error", "journal_status": "failed",
                     "terminal_persisted": False}
        return ObservedRun(failure, final)
