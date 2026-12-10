"""One process-local asyncio owner for the shared RunManager.

Trusted local presentation adapters submit explicit commands and poll detached snapshots.
No agent creation, automatic retry, write grant or persisted request queue here.
"""
from __future__ import annotations

import asyncio
import atexit
from concurrent.futures import Future, TimeoutError
from threading import Lock, Thread

from planforge.config import Settings, load_settings
from planforge.journal import JournalError, JournalCursorError
from planforge.memory import ProjectRepository, ProjectError
from planforge.run_manager import RunManager, ManagerError, RunOptions
from planforge.safety import contains_configured_secret
from planforge.validation import validate_plan


class WorkspaceError(RuntimeError):
    """Fixed local UI diagnostic; never exposes raw exception text."""


class WorkspaceNotFound(WorkspaceError):
    """A requested project revision does not exist."""


class WorkspaceInvalidCursor(WorkspaceError):
    """A read cursor is invalid or no longer retained."""


def validate_submission(settings, request, capacity, *, project_id=None, interactive=False):
    if not isinstance(request,str) or not request.strip() or len(request)>settings.max_input_chars:
        raise WorkspaceError("Enter a nonempty request within the configured input limit.")
    if contains_configured_secret(request,settings.api_key):
        raise WorkspaceError("Do not include credentials in a planning request.")
    if validate_plan([],capacity)["capacity_hours"] is None:
        raise WorkspaceError("Capacity must be finite and positive.")
    if project_id is not None and interactive:
        raise WorkspaceError("Selected-project clarification is not supported.")
    if not settings.api_key:
        raise WorkspaceError("Configure LEHMUS_API_KEY locally before starting.")
    if settings.api_mode!="chat_completions":
        raise WorkspaceError("Planning requires the validated Chat Completions mode.")


class Workspace:
    """Lifetime is the application process, not a browser session or rerun."""

    def __init__(self,settings: Settings,*,manager_factory=RunManager):
        self.settings = settings
        self._factory = manager_factory
        self._ready = Future()
        self._lock = Lock()
        self._closed = False
        self._loop = None
        self._stop = None
        self._manager = None
        self._thread = Thread(target=self._serve,name="planforge-workspace",daemon=True)
        self._thread.start()
        try:
            self._ready.result(timeout=15)
        except Exception:
            self.close()
            raise WorkspaceError("Cannot open local execution workspace. Check storage and whether another manager owns it.") from None

    def _serve(self):
        try:
            asyncio.run(self._lifetime())
        except BaseException:
            if not self._ready.done():
                self._ready.set_exception(WorkspaceError("Workspace initialization failed."))

    async def _lifetime(self):
        self._loop = asyncio.get_running_loop()
        self._stop = asyncio.Event()
        async with self._factory(self.settings) as manager:
            self._manager = manager
            with self._lock:
                if self._closed:
                    self._stop.set()
            self._ready.set_result(True)
            await self._stop.wait()

    async def _dispatch(self,action,args):
        manager = self._manager
        try:
            if action in ("start","retry"):
                request,options = args[-3],args[-2]
                if not isinstance(options,RunOptions):
                    raise WorkspaceError("Invalid run options.")
                validate_submission(self.settings,request,options.capacity_hours,
                    project_id=options.project_id,interactive=options.interactive)
                return getattr(manager,action)(*args)
            if action=="answer":
                if contains_configured_secret(args[1],self.settings.api_key):
                    raise WorkspaceError("Do not include credentials in clarification answers.")
                return manager.answer(*args)
            if action=="cancel_exact":
                current = manager.inspect_live(args[0])
                if current is None:
                    raise WorkspaceNotFound("Run unavailable.")
                if (current["run"]["run_id"] != args[0]
                        or manager.store.recovery_successor(args[0]) is not None):
                    raise WorkspaceError("Select the current successor before cancelling.")
                manager.cancel(args[0])
                return None
            if action=="cancel":
                manager.cancel(*args)
                return None
            if action=="create_project":
                project_id,name,mode = args
                return await manager.create_project(project_id,name,capture_mode=mode)
            if action=="save_project":
                run_id,approved = args
                return await manager.save_project_plan(run_id,approved=approved)
            if action=="journal_delete":
                return manager.maintain_journal("delete",run_id=args[0],confirmed=args[1])
            if action=="journal_purge":
                return manager.maintain_journal("purge",confirmed=args[0])
            if action=="idle":
                return manager.workspace_idle()
            if action=="journal_health":
                return {**manager.store.health(),"retention_days":manager.store.policy.retention_days,
                        "max_runs":manager.store.policy.max_runs}
            if action=="project_revision":
                try:
                    repo = ProjectRepository.from_settings(self.settings,read_only=True)
                    value = repo.get(args[0]) if args[1] is None else repo.get_revision(args[0],args[1])
                except ProjectError as exc:
                    if exc.code=="not_found":
                        raise WorkspaceNotFound("Project revision unavailable.") from None
                    raise WorkspaceError("Project revision unavailable.") from None
                if contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Project revision contains sensitive data.")
                return value
            if action=="compare_run":
                # Atomic retained export, reduced to summary and exact linked
                # artifact. Never turn a historical result into a live receipt.
                data = manager.store.export_run(args[0])
                row = data["run"]
                if row["state"] in ("queued","running","cancelling"):
                    raise WorkspaceError("Select terminal runs for comparison.")
                summary = row.get("summary") or {}
                ref = summary.get("metadata",summary).get("result_artifact_id")
                artifact = next((a for a in data["artifacts"] if a["artifact_id"]==ref
                                  and a["kind"]=="plan_result"),None)
                value = {"run":row,"artifact":artifact}
                if contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Recorded comparison contains sensitive data.")
                return value
            if action in ("api_exact", "api_page"):
                run_id = args[0]
                exact = manager.status(run_id)
                if exact is None:
                    return None
                live = manager.inspect_live(run_id)
                successor = None
                if live is not None and live["run"]["run_id"] != run_id:
                    successor = live["run"]["run_id"]
                    live = None
                if successor is None:
                    successor = manager.store.recovery_successor(run_id)
                row = exact["run"]
                idle = manager.workspace_idle()
                details = {"run": row, "control": exact["control"],
                    "result": live["result"] if live else None,
                    "elapsed_ms": live["elapsed_ms"] if live else manager.store.terminal_elapsed_ms(run_id),
                    "live_pending": bool(live and live["live_pending"]),
                    "workspace_idle": idle,
                    "save_available": bool(live and live["save_available"]),
                    "successor_run_id": successor}
                # Operation journal completion may precede the owner future.
                # Only a pending native memory operation can leave settlement
                # unknown; unrelated planning, clarification or journal failure
                # must not make all historical operations look unsettled.
                details["operation_settlement_unknown"] = (
                    row["settings_snapshot"].get("operation") is not None
                    and manager.memory_operation_pending())
                if action == "api_page":
                    page = manager.store.inspection_page(run_id, after_seq=args[1])
                    if page is None:
                        return None
                    value = {**page, "status": {
                        "state": row["state"], "control": details["control"],
                        "live_pending": details["live_pending"],
                        "workspace_idle": idle,
                        "operation_settlement_unknown": details["operation_settlement_unknown"],
                        "successor_run_id": successor}}
                else:
                    value = details
                if contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Result contains sensitive data and cannot be displayed.")
                return value
            if action=="snapshot":
                value = manager.inspect_live(*args)
                if value is not None and contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Result contains sensitive data and cannot be displayed.")
                return value
            if action in ("inspection","journal_export"):
                if action=="inspection":
                    value = manager.store.inspection_page(args[0],after_seq=args[1])
                else:
                    value = manager.store.export_run(args[0])
                    if value["run"]["state"] in ("queued","running","cancelling"):
                        raise WorkspaceError("Wait until the selected run is terminal before exporting.")
                if value is not None and contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Journal contains sensitive data and cannot be displayed or exported.")
                return value
            if action=="submission_exists":
                return manager.store.lookup_submission(args[0]) is not None
            if action=="api_runs":
                limit, before_id, project_id = args
                value = manager.store.list_run_summaries(limit=limit, before_id=before_id,
                                                          project_id=project_id)
                if contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Journal list contains sensitive data.")
                return value
            if action=="journal_runs":
                rows = manager.store.list_runs(limit=100)
                value = [{k:row[k] for k in ("run_id","state","project_id","parent_run_id",
                                             "created_at","capture_mode")} for row in rows]
                if contains_configured_secret(value,self.settings.api_key):
                    raise WorkspaceError("Journal list contains sensitive data.")
                return value
            if action=="runs":
                # Minimal status-only selection/reconnection, not journal replay.
                rows = manager.store.list_runs(limit=100)
                return [{"run_id":row["run_id"],"state":row["state"],
                         "project_id":row["project_id"]}
                        for row in rows
                        if row["settings_snapshot"].get("managed") is True
                        and row["settings_snapshot"].get("operation") is None]
            if action in ("projects","api_projects"):
                try:
                    repo = ProjectRepository.from_settings(self.settings,read_only=True)
                    value = repo.list() if action=="projects" else repo.list(limit=args[0],after_id=args[1])
                    if contains_configured_secret(value,self.settings.api_key):
                        raise WorkspaceError("Project list contains sensitive data.")
                    return value
                except ProjectError as exc:
                    if exc.code=="not_found":
                        return []
                    raise WorkspaceError("Project list unavailable.") from None
            raise WorkspaceError("Unsupported workspace command.")
        except ManagerError as exc:
            # ManagerError messages are fixed by the shared manager.
            raise WorkspaceError(str(exc)) from None
        except JournalCursorError:
            raise WorkspaceInvalidCursor("Cursor unavailable; refresh the record.") from None
        except JournalError:
            raise WorkspaceError("Local execution journal is unavailable. Inspect storage before retrying.") from None
        except WorkspaceError:
            raise
        except Exception:
            raise WorkspaceError("Workspace command failed. Inspect local status before retrying.") from None

    def submit(self,action,*args):
        """Return a future immediately; a timed-out UI must never resubmit it."""
        with self._lock:
            if self._closed or not self._thread.is_alive() or self._loop is None:
                raise WorkspaceError("Local workspace is closed.")
            coro = self._dispatch(action,args)
            try:
                return asyncio.run_coroutine_threadsafe(coro,self._loop)
            except RuntimeError:
                coro.close()
                raise WorkspaceError("Local workspace is closed.") from None

    def query(self,action,*args):
        if action not in ("snapshot","projects","runs","inspection","journal_export","journal_runs","idle","journal_health","project_revision","compare_run","submission_exists","api_runs","api_projects","api_exact","api_page"):
            raise WorkspaceError("Only read commands may be polled.")
        try:
            return self.submit(action,*args).result(timeout=5)
        except TimeoutError:
            raise WorkspaceError("Workspace is busy; status is temporarily unavailable.") from None

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            if self._loop is not None and self._stop is not None:
                try:
                    self._loop.call_soon_threadsafe(self._stop.set)
                except RuntimeError:
                    pass
        self._thread.join(timeout=15)


# Process-local registry for the legacy synchronous adapter.
# HTTP lifespan owns one Workspace explicitly; never use both owners.
# Never silently replace a failed/closed workspace; restart explicitly.
_REGISTRY_LOCK = Lock()
_WORKSPACE = None


def get_process_workspace():
    global _WORKSPACE
    with _REGISTRY_LOCK:
        if _WORKSPACE is None:
            _WORKSPACE = Workspace(load_settings())
            atexit.register(_WORKSPACE.close)
        return _WORKSPACE
