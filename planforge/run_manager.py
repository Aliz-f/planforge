"""Local managed execution: one workspace owner, bounded queue and sessions.

All mutations happen on one asyncio event loop. The journal stores durable
control state and sanitized observations, never a resumable request queue.
Pending requests/answers stay in memory; restart never replays a model call.
"""
from __future__ import annotations

import asyncio
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field, replace
import os
from pathlib import Path
import stat
from time import monotonic

from planforge.clarification import MAX_ROUNDS, validate_history
from planforge.config import Settings
from planforge.journal import JournalError, TERMINAL_STATES, new_id
from planforge.journal_store import JournalStore
from planforge.observed import ObservedRun, _safe_snapshot, run_observed_plan
from planforge.orchestration import _result
from planforge.validation import validate_plan
from planforge.memory import ProjectRepository, ProjectError, _id, _name, _safe
from planforge.project_actions import AcceptedProjectPlan, execute_project_operation


class ManagerError(JournalError):
    """Fixed local control errors, suitable for operator-facing display."""


class WorkspaceLease:
    """Exclusive POSIX advisory lock on a stable sibling of the journal DB.

    Never unlink the lock file: another process could otherwise lock a new
    inode while the old owner still holds the original. Kernel releases locks
    on process death. This is a local filesystem, single-user contract.
    """
    def __init__(self,path):
        self.path = Path(str(Path(path).resolve())+".manager.lock")
        self.fd = None

    def acquire(self):
        try:
            import fcntl
        except ImportError:
            raise ManagerError("Managed execution requires a POSIX local filesystem lock") from None
        fd = None
        try:
            fd = os.open(self.path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
                raise ManagerError("Unsafe workspace lock path")
            os.fchmod(fd,0o600)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.fd = fd
        except BlockingIOError:
            if fd is not None:
                os.close(fd)
            raise ManagerError("Workspace already has an active run manager") from None
        except (OSError,ManagerError):
            if fd is not None:
                os.close(fd)
            raise ManagerError("Cannot acquire safe local workspace ownership") from None

    def release(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


@dataclass(frozen=True)
class RunOptions:
    """Trusted local caller options; neither model text nor tool arguments."""
    capacity_hours: float | None = None
    critic_enabled: bool = False
    interactive: bool = False
    capture_mode: str | None = None
    project_id: str | None = None


@dataclass
class Session:
    session_id: str
    request: str = field(repr=False)
    options: RunOptions
    settings: Settings = field(repr=False)
    mode: str
    history: list | None = field(repr=False)
    parent_run_id: str | None = None
    last_run_id: str | None = None
    attempts: int = 0
    recoveries: int = 0
    active_ms: int = 0
    usage: dict = field(default_factory=dict)
    questions: list[str] = field(default_factory=list,repr=False)

    @property
    def recovery_limit(self):
        return self.settings.max_run_retries if self.settings.auto_retry_run and self.options.project_id is None else 0

    @property
    def max_runs(self):
        return (MAX_ROUNDS+1 if self.options.interactive else 1)+self.recovery_limit

    def limits(self):
        n = self.max_runs
        s = self.settings
        return {"runs":n,"answered_rounds":MAX_ROUNDS if self.options.interactive else 0,
                "automatic_retries":self.recovery_limit,
                "tool_calls":n*s.max_tool_calls,"model_turns":n*s.max_model_turns,
                "transport_attempts":n*(s.max_model_turns+s.max_provider_retries),
                "provider_retries":n*s.max_provider_retries,
                "active_timeout_seconds":n*s.run_timeout_seconds}


@dataclass
class Job:
    record: dict
    session: Session | None = field(repr=False)
    settings: Settings = field(repr=False)
    future: asyncio.Future = field(repr=False)
    task: asyncio.Task | None = field(default=None,repr=False)
    started: float | None = None
    cancel_requested: bool = False
    cancel_write_failed: bool = False
    accounted: bool = False
    successor: Job | None = field(default=None,repr=False)
    memory_save_attempted: bool = False


class RunManager:
    """Shared asynchronous CLI/UI service.

    start/answer/retry/cancel are atomic non-awaiting commands on the owner
    loop; wait is shielded from caller cancellation. UI can marshal commands
    onto its worker loop and read persisted events by cursor. Low-level
    run_plan and run_observed_plan remain compatibility/test boundaries, not
    alternate managed entry points. No cross-process remote job service.
    """
    def __init__(self,settings: Settings,*,store=None,runner=None):
        self.settings = settings
        self.store = store or JournalStore.from_settings(settings)
        self.runner = runner
        self.lease = WorkspaceLease(self.store.path)
        self._loop = None
        self._closing = False
        self._failed = False
        self._queue = deque()
        self._jobs = {}
        self._sessions = {}
        self._active = None
        self._worker = None
        self._memory_task = None
        self.recovered = []

    async def __aenter__(self):
        if self._loop is not None or self._closing:
            raise ManagerError("Run manager cannot be entered twice")
        self.lease.acquire()
        try:
            self.recovered = self.store.recover_managed()
            self._loop = asyncio.get_running_loop()
        except BaseException:
            self.lease.release()
            raise
        return self

    async def __aexit__(self,typ,value,tb):
        try:
            await self.close()
        finally:
            self.lease.release()

    def _owner(self,*,allow_closing=False):
        if asyncio.get_running_loop() is not self._loop or (self._closing and not allow_closing):
            raise ManagerError("Run manager is not accepting commands")

    def _admission(self):
        self._owner()
        if self._failed:
            raise ManagerError("Workspace journal failure; reopen and inspect before submitting")
        if self._memory_task is not None:
            raise ManagerError("Project operation is active")
        if len(self._queue)+(self._active is not None)>=1+self.settings.max_queued_runs:
            raise ManagerError("Local run queue is full")

    def _duplicate(self,submission_id,*,parent=None,continuation=False):
        row = self.store.lookup_submission(submission_id)
        if row is not None:
            if row["parent_run_id"]!=parent or (row["attempt"]>1)!=continuation:
                raise ManagerError("Submission ID already belongs to another operation")
            return row["run_id"]
        return None

    def _capture_mode(self,capture_mode):
        mode = self.settings.journal_mode if capture_mode is None else capture_mode
        if mode not in ("detailed","metadata") or (self.settings.journal_mode=="metadata" and mode!="metadata"):
            raise ManagerError("Operator policy restricts journal capture")
        return mode

    def _new_session(self,request,options,parent):
        if not isinstance(options,RunOptions) or type(options.critic_enabled) is not bool or type(options.interactive) is not bool:
            raise ManagerError("Invalid trusted run options")
        if options.project_id is not None:
            try:
                _safe(_id(options.project_id),self.settings.api_key)
            except ProjectError:
                raise ManagerError("Invalid selected project") from None
            if options.interactive:
                raise ManagerError("Selected-project interactive clarification is not supported")
        if not isinstance(request,str) or len(request)>128000:
            raise ManagerError("Request is not bounded text")
        mode = self._capture_mode(options.capture_mode)
        # Waiting sessions release the execution slot but still retain bounded
        # input/history in memory. Cap all live sessions as well as FIFO jobs.
        if len(self._sessions)>=1+self.settings.max_queued_runs:
            raise ManagerError("Local live-session capacity is full")
        return Session(new_id(),request,options,self.settings,mode,
                       [] if options.interactive else None,parent)

    def start(self,request,options: RunOptions,submission_id):
        self._owner()
        duplicate = self._duplicate(submission_id)
        if duplicate is not None:
            return duplicate
        self._admission()
        session = self._new_session(request,options,None)
        return self._submit(session,submission_id)

    def retry(self,run_id,request,options: RunOptions,submission_id):
        """Explicit fresh session, linked to a retained non-successful run.

        Caller supplies input again; do not load a prior diagnostic payload as
        model instructions. Current trusted operator policy applies.
        """
        self._owner()
        duplicate = self._duplicate(submission_id,parent=run_id)
        if duplicate is not None:
            return duplicate
        self._admission()
        previous = self.store.managed_status(run_id)
        if (previous is None or previous["run"]["state"] not in TERMINAL_STATES-{"completed"}
                or previous["run"]["session_id"] in self._sessions
                or (previous["control"] or {}).get("session_state")=="waiting_for_input"):
            raise ManagerError("Retry requires a retained finished unsuccessful session")
        if (not isinstance(options,RunOptions) or previous["run"]["project_id"]!=options.project_id
                or previous["run"]["settings_snapshot"].get("operation") is not None):
            raise ManagerError("Retry requires the same project and a planning run")
        session = self._new_session(request,options,run_id)
        return self._submit(session,submission_id)

    def answer(self,run_id,answers,submission_id):
        self._owner()
        duplicate = self._duplicate(submission_id,parent=run_id,continuation=True)
        if duplicate is not None:
            return duplicate
        self._admission()
        previous = self.store.managed_status(run_id)
        if previous is None:
            raise ManagerError("Unknown clarification run")
        sid = previous["run"]["session_id"]
        session = self._sessions.get(sid)
        if (session is None or session.last_run_id!=run_id or not session.questions
                or (previous["control"] or {}).get("session_state")!="waiting_for_input"
                or session.history is None or len(session.history)>=MAX_ROUNDS or session.attempts>=session.max_runs):
            raise ManagerError("Session is not waiting for these answers")
        if not isinstance(answers,list) or len(answers)!=len(session.questions):
            raise ManagerError("Answer every current clarification question")
        history = [*session.history,[{"question":q,"answer":a} for q,a in zip(session.questions,answers)]]
        if (not validate_history(history) or
                (self.settings.api_key and any(self.settings.api_key in pair["answer"]
                    for group in history for pair in group))):
            raise ManagerError("Invalid or sensitive clarification answer")
        return self._submit(session,submission_id,history=history,continuing=run_id)

    def _submit(self,session,submission_id,*,history=None,continuing=None,recovering=None,recovery_code=None):
        if recovering is None:
            self._admission()
        elif self._closing or self._failed or self._active is None or self._active.session is not session:
            raise ManagerError("Automatic recovery cannot acquire the existing execution slot")
        if session.attempts>=session.max_runs:
            raise ManagerError("Session run budget exhausted")
        remaining_ms = session.limits()["active_timeout_seconds"]*1000-session.active_ms
        if remaining_ms<1000:
            raise ManagerError("Session active execution deadline exhausted")
        timeout = min(session.settings.run_timeout_seconds,remaining_ms//1000)
        effective = (session.settings if timeout==session.settings.run_timeout_seconds else
                     replace(session.settings,run_timeout_seconds=timeout))
        history = session.history if continuing is None else history
        ordinal = session.attempts+1
        cap = validate_plan([],session.options.capacity_hours)["capacity_hours"]
        snapshot = _safe_snapshot(effective,cap,session.options.critic_enabled,history,session.mode)
        snapshot.update({"managed":True,"session_limits":session.limits(),
                         "session_turn":ordinal,
                         "recovery_group_id":session.session_id,
                         "automatic_retries_used":session.recoveries+int(recovering is not None),
                         "recovery_from_run_id":recovering,
                         "recovery_code":recovery_code,
                         "session_reserved":{"runs":ordinal,
                             "tool_calls":ordinal*session.settings.max_tool_calls,
                             "model_turns":ordinal*session.settings.max_model_turns,
                             "transport_attempts":ordinal*(session.settings.max_model_turns+session.settings.max_provider_retries),
                             "provider_retries":ordinal*session.settings.max_provider_retries,
                             "active_timeout_seconds":ordinal*session.settings.run_timeout_seconds},
                         "session_active_wall_ms_before":session.active_ms})
        record = self.store.create_run(session_id=session.session_id,project_id=session.options.project_id,
                    parent_run_id=recovering or continuing or session.parent_run_id,attempt=ordinal,
                    capture_mode=session.mode,settings_snapshot=snapshot,
                    submission_id=submission_id,continue_run_id=continuing,
                    recovery_run_id=recovering,recovery_code=recovery_code)
        session.history = history
        session.questions = []
        session.attempts = ordinal
        session.recoveries += int(recovering is not None)
        session.last_run_id = record["run_id"]
        self._sessions[session.session_id] = session
        job = Job(record,session,effective,self._loop.create_future())
        self._jobs[record["run_id"]] = job
        if recovering is not None:
            self._queue.appendleft(job)
        else:
            self._queue.append(job)
        if self._worker is None or self._worker.done():
            self._worker = self._loop.create_task(self._drain())
        return record["run_id"]

    def _memory_admission(self):
        self._owner()
        if self._failed:
            raise ManagerError("Workspace journal failure; reopen and inspect before submitting")
        if self._memory_task is not None or self._active is not None or self._queue or self._sessions:
            raise ManagerError("Project operation requires an idle workspace")

    def list_projects(self):
        self._owner()
        try:
            return ProjectRepository.from_settings(self.settings).list()
        except ProjectError:
            raise ManagerError("Project list unavailable") from None

    def get_project(self,project_id,revision=None):
        self._owner()
        try:
            repo = ProjectRepository.from_settings(self.settings)
            return repo.get(project_id) if revision is None else repo.get_revision(project_id,revision)
        except ProjectError:
            raise ManagerError("Project revision unavailable") from None

    async def _run_memory_operation(self,**kwargs):
        self._memory_admission()
        task = self._loop.create_task(execute_project_operation(self.settings,self.store,**kwargs))
        self._memory_task = task
        try:
            result = await task
            if result["journal_status"]=="failed":
                self._failed = True
            return result
        except JournalError:
            self._failed = True
            raise ManagerError("Project operation journal failure; inspect storage before retrying") from None
        finally:
            self._memory_task = None

    async def create_project(self,project_id,name,*,capture_mode=None):
        self._memory_admission()
        mode = self._capture_mode(capture_mode)
        try:
            _safe([_id(project_id),_name(name)],self.settings.api_key)
        except ProjectError:
            raise ManagerError("Invalid project ID or name") from None
        return await self._run_memory_operation(project_id=project_id,approved=True,
            create_name=name,capture_mode=mode)

    def memory_operation_pending(self):
        """Only native persistence work can leave a memory operation settling."""
        self._owner()
        return self._memory_task is not None

    def workspace_idle(self):
        try:
            self._memory_admission()
            return True
        except ManagerError:
            return False

    def _live_save_context(self,run_id):
        job = self._jobs.get(run_id)
        if job is None or not job.future.done() or job.future.cancelled() or job.memory_save_attempted:
            raise ManagerError("No unused live accepted project plan")
        observed = job.future.result()
        receipt = observed.memory_acceptance
        row = self.store.get_run(run_id)
        if (not isinstance(receipt,AcceptedProjectPlan) or receipt.run_id!=run_id
                or not receipt.matches_result(observed.result) or row is None
                or row["state"]!="completed" or row["outcome"]!="complete"
                or row["project_id"]!=receipt.project_id or row["journal_status"]=="failed"):
            raise ManagerError("No exact accepted project plan available for saving")
        return job,receipt,row

    def save_available(self,run_id):
        self._owner()
        try:
            self._live_save_context(run_id)
            return self.workspace_idle()
        except ManagerError:
            return False

    async def save_project_plan(self,run_id,*,approved):
        self._memory_admission()
        if type(approved) is not bool:
            raise ManagerError("Explicit project save consent is required")
        job,receipt,row = self._live_save_context(run_id)
        if approved:
            job.memory_save_attempted = True
        return await self._run_memory_operation(project_id=receipt.project_id,approved=approved,
            receipt=receipt,capture_mode=row["capture_mode"])

    def maintain_journal(self,action,*,confirmed,run_id=None):
        self._memory_admission()
        if confirmed is not True:
            raise ManagerError("Explicit journal maintenance confirmation required")
        if action=="delete":
            # Keep the same protection for API, legacy UI and other trusted
            # callers: an unused live acceptance must not be discarded by a
            # single-record deletion. Explicit retention remains separate.
            if self.save_available(run_id):
                raise ManagerError("Journal record has an unused live save receipt")
            deleted = self.store.delete_run(run_id,confirm=True)
            return {"operation":"delete","deleted":deleted,"run_id":run_id}
        if action=="purge":
            return {"operation":"purge","removed":self.store.purge_terminal()}
        raise ManagerError("Unsupported journal maintenance operation")

    def status(self,run_id):
        return self.store.managed_status(run_id)

    def inspect_live(self,run_id):
        """Nonblocking detached UI view; follow actual automatic recovery links.

        Unlike wait(), this never waits for a provider turn. Persisted lifecycle
        is authoritative; a live result is only available in this process.
        """
        self._owner()
        job = self._jobs.get(run_id)
        while job is not None and job.successor is not None:
            job = job.successor
            run_id = job.record["run_id"]
        current = self.status(run_id)
        if current is None:
            return None
        result = None
        # RunRecord has no elapsed_ms column. The terminal event stores the
        # measured duration even in metadata-only mode or after restart.
        elapsed = (self.store.terminal_elapsed_ms(run_id)
                   if current["run"]["state"] in TERMINAL_STATES else None)
        if job is not None:
            if job.future.done() and not job.future.cancelled():
                observed = job.future.result()
                result = observed.result
            elif job.started is not None:
                elapsed = max(0,int((monotonic()-job.started)*1000))
        return deepcopy({"run":current["run"],"control":current["control"],
                         "result":result,"elapsed_ms":elapsed,
                         "live_pending":job is not None and not job.future.done(),
                         "save_available":self.save_available(run_id)})

    async def wait(self,run_id):
        self._owner()
        job = self._jobs.get(run_id)
        if job is None:
            raise ManagerError("Live result is unavailable; inspect the retained journal")
        while True:
            observed = await asyncio.shield(job.future)
            if job.successor is None:
                return observed
            job = job.successor

    def _terminal(self,job,state,*,journal_failed=False):
        cap = job.record["settings_snapshot"].get("capacity_hours")
        critic = job.record["settings_snapshot"].get("critic_enabled") is True
        reason = "Execution cancelled." if state=="cancelled" else "Managed execution failed."
        action = ("Start an explicit fresh retry if needed." if state=="cancelled" else
                  "Inspect local journal storage before retrying.")
        result = _result("error",cap,reason,action,critic_requested=critic)
        meta = {"status":state,"reason_code":"cancel_requested" if state=="cancelled" else "managed_execution_failed",
                "metrics":None}
        try:
            # Finalization is idempotent; preserve any observed cancellation
            # metrics already committed by run_observed_plan.
            row = self.store.finalize(job.record["run_id"],state=state,
                outcome="error" if state=="failed" else None,summary=meta,metadata_summary=meta,
                elapsed_ms=0 if job.started is None else max(0,int((monotonic()-job.started)*1000)),
                journal_failed=journal_failed)
        except JournalError:
            self._failed = True
            row = {**job.record,"state":state,"outcome":None,"journal_status":"failed",
                   "terminal_persisted":False}
        return ObservedRun(result,row)

    def _account(self,job,observed):
        session = job.session
        if session is None or job.accounted:
            return
        job.accounted = True
        if job.started is not None:
            session.active_ms += max(0,int((monotonic()-job.started)*1000))
        summary = observed.run.get("summary") or {}
        metrics = summary.get("metadata",summary).get("metrics") or {}
        session.usage = metrics.get("session_usage",{
            "active_wall_ms":None,"charged_tool_calls":None,"charged_model_turns":None,
            "transport_attempts":None,"transport_retries":None})
    def _retire(self,job,observed):
        session = job.session
        if session is None:
            return
        self._account(job,observed)
        questions = observed.result["clarification_questions"]
        waiting = (observed.run["state"]=="incomplete" and questions and session.history is not None
                   and len(session.history)<MAX_ROUNDS and session.attempts<session.max_runs
                   and not self._closing and not self._failed)
        if waiting:
            session.questions = list(questions)
        else:
            # A just-finalized question may have raced orderly shutdown.
            if questions and observed.run["state"]=="incomplete" and session.attempts<session.max_runs:
                try:
                    current = self.store.managed_status(job.record["run_id"])
                    if current and (current["control"] or {}).get("session_state")=="waiting_for_input":
                        self.store.close_waiting(job.record["run_id"],"incomplete")
                except JournalError:
                    self._failed = True
            self._sessions.pop(session.session_id,None)
        job.session = None  # drop original request/history for terminal jobs
        job.task = None
        if not job.future.done():
            job.future.set_result(observed)
        # Keep a bounded live-result cache, not a second persistent history.
        # A waiting session's question turn is retained until it is answered.
        protected = {rid for rid,j in self._jobs.items()
                     if j.record["session_id"] in self._sessions}
        done = [rid for rid,j in self._jobs.items() if j.future.done() and rid not in protected]
        for rid in done[:-self.settings.journal_max_runs]:
            self._jobs.pop(rid,None)

    def _automatic_recovery(self,job,observed):
        session = job.session
        if (session is None or self._closing or self._failed or job.cancel_requested
                or session.recoveries>=session.recovery_limit or session.attempts>=session.max_runs
                or observed.run.get("state") not in ("failed","incomplete")
                or observed.run.get("outcome") not in ("error","incomplete")
                or observed.run.get("journal_status") not in ("complete","metadata")
                or observed.run.get("terminal_persisted") is False
                or observed.result["clarification_questions"]
                or observed.recovery_code not in (
                    "transient_provider_exhausted","invalid_specialist_arguments",
                    "invalid_architect_output","invalid_critic_output",
                    "candidate_publication_failed","invalid_supervisor_json","invalid_final_selection")):
            return False
        self._account(job,observed)
        try:
            child = self._submit(session,new_id(),recovering=job.record["run_id"],
                                 recovery_code=observed.recovery_code)
        except ManagerError:
            # Remaining active budget is insufficient; keep the original failure.
            return False
        except JournalError:
            # Never dispatch a recovery that could not be recorded.
            self._failed = True
            return False
        job.successor = self._jobs[child]
        job.session = None
        job.task = None
        job.future.set_result(observed)
        return True

    def _cancel_journal_failure(self,job):
        job.cancel_write_failed = self._failed = True

    async def _execute(self,job):
        session = job.session
        if session is None or job.cancel_requested:
            raise asyncio.CancelledError
        job.record = self.store.transition_managed(job.record["run_id"],"running")
        job.started = monotonic()
        return await run_observed_plan(session.request,session.options.project_id,False,job.settings,
            capacity_hours=session.options.capacity_hours,
            clarification_history=session.history,critic_enabled=session.options.critic_enabled,
            store=self.store,capture_mode=session.mode,runner=self.runner,
            _managed_record=job.record,cancel_check=lambda:job.cancel_requested,
            cancel_write_failed=lambda:job.cancel_write_failed,
            on_cancel_journal_failure=lambda:self._cancel_journal_failure(job),prior_usage=session.usage)

    async def _drain(self):
        while self._queue:
            job = self._queue.popleft()
            if job.future.done():
                continue
            self._active = job
            if self._closing or self._failed:
                self._retire(job,self._terminal(job,"cancelled" if self._closing else "failed",
                                                journal_failed=self._failed))
                self._active = None
                continue
            job.task = self._loop.create_task(self._execute(job))
            try:
                observed = await job.task
            except asyncio.CancelledError:
                observed = self._terminal(job,"cancelled",journal_failed=job.cancel_write_failed)
            except Exception:
                self._failed = True
                observed = self._terminal(job,"failed",journal_failed=True)
            if observed.run.get("terminal_persisted") is False or observed.run["journal_status"]=="failed":
                self._failed = True
            if not job.future.done() and not self._automatic_recovery(job,observed):
                self._retire(job,observed)
            self._active = None

    def cancel(self,run_id):
        """Cooperative cancellation; remote provider processing may continue."""
        self._owner(allow_closing=True)
        job = self._jobs.get(run_id)
        while job is not None and job.successor is not None:
            job = job.successor
            run_id = job.record['run_id']
        if job is None or job.future.done():
            current = self.store.managed_status(run_id)
            if current is None or current["control"] is None:
                raise ManagerError("Unknown managed run")
            sid = current["run"]["session_id"]
            if (current["control"] or {}).get("session_state")=="waiting_for_input":
                session = self._sessions.get(sid)
                if session is None or session.last_run_id!=run_id:
                    raise ManagerError("Waiting session is not owned by this manager")
                self.store.close_waiting(run_id,"cancelled")
                self._sessions.pop(sid,None)
            return self.status(run_id)
        if job.cancel_requested:
            return self.status(run_id)
        job.cancel_requested = True
        if job.started is None:
            if job in self._queue:
                self._queue.remove(job)
            task = job.task
            self._retire(job,self._terminal(job,"cancelled"))
            if task is not None:
                task.cancel()
        else:
            try:
                self.store.transition_managed(run_id,"cancelling",
                    elapsed_ms=max(0,int((monotonic()-job.started)*1000)))
            except JournalError:
                # A failed lifecycle write must not permit more execution.
                job.cancel_write_failed = self._failed = True
            finally:
                if job.task is not None:
                    job.task.cancel()
        return self.status(run_id)

    async def close(self):
        self._owner(allow_closing=True)
        if self._closing:
            return
        self._closing = True
        try:
            if self._memory_task is not None:
                task = self._memory_task
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            for job in list(self._jobs.values()):
                if not job.future.done():
                    try:
                        self.cancel(job.record["run_id"])
                    except JournalError:
                        self._failed = True
            if self._worker is not None:
                await self._worker
            for session in list(self._sessions.values()):
                if session.questions:
                    self.store.close_waiting(session.last_run_id,"incomplete")
        finally:
            self._sessions.clear()
