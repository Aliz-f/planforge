"""Trusted project operations; model-facing tools never issue write grants."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass

from planforge.journal import JournalError, new_id
from planforge.journal_capture import ExecutionCapture
from planforge.mcp_client import SaveGrant, open_project_client
from planforge.mcp_contract import canonical, parse_json, tool_schemas, MCPBoundaryError
from planforge.memory import ProjectRepository, ProjectError
from planforge.schemas import validate_candidate

CANDIDATE_FIELDS = ("requirements","assumptions","architecture","tasks",
                    "deferred_requirements","decisions")
# Only errors that are definitive rejections, not lost/invalid replies or
# storage/credential failures that may obscure an already committed write.
REJECTED_CODES = frozenset(("invalid_arguments","project_scope_denied",
    "write_not_authorized","invalid_project_id","invalid_project_name",
    "invalid_revision","invalid_run_id","invalid_plan","not_found",
    "project_exists","revision_conflict","revision_limit","run_conflict",
    "database_busy","incompatible_schema","invalid_database_path"))


@dataclass(frozen=True, repr=False)
class AcceptedProjectPlan:
    """Immutable in-process receipt from actual native final acceptance.

    Never reconstruct from a journal, exported result or model response.
    The local trusted application remains the authority, not a cryptographic
    guarantee against arbitrary code running under the same OS user.
    """
    project_id: str
    expected_revision: int
    run_id: str
    capacity_hours: int | float
    candidate_json: str
    source_rows_json: str
    known_source_ids: frozenset[str]
    critic_enabled: bool
    review_json: str

    @classmethod
    def from_native(cls,state,candidate,capacity,run_id):
        if (state.project_id is None or state.memory_baseline is None
                or state.capture is None or state.capture.run_id!=run_id
                or state.missing_evidence(candidate)
                or not validate_candidate(candidate,capacity,
                    known_source_ids=state.candidate_source_ids(candidate))["valid"]):
            raise ValueError("Missing native project acceptance")
        return cls(state.project_id,state.memory_baseline["revision"],run_id,
            capacity,canonical(candidate),canonical(state.candidate_source_records(candidate)),
            state.candidate_source_ids(candidate),state.critic_enabled,
            canonical(state.review_for(candidate) if state.critic_enabled else None))

    def matches_result(self,result):
        try:
            return (result["status"]=="complete" and result["project_id"]==self.project_id
                and type(result["base_revision"]) is int and result["base_revision"]==self.expected_revision
                and result["validation"]["valid"] is True
                and canonical(result["validation"]["capacity_hours"])==canonical(self.capacity_hours)
                and result["critic_requested"] is self.critic_enabled
                and canonical(result["critic_review"])==self.review_json
                and canonical({k:result[k] for k in CANDIDATE_FIELDS})==self.candidate_json
                and canonical(result.get("knowledge_sources",[]))==self.source_rows_json)
        except (KeyError,TypeError,ValueError,RecursionError,OverflowError):
            return False

    def grant(self):
        return SaveGrant(parse_json(self.candidate_json),self.expected_revision,
            self.capacity_hours,self.run_id,self.known_source_ids,parse_json(self.source_rows_json))

    def matches_record(self,record):
        try:
            return (record["id"]==self.project_id and record["revision"]==self.expected_revision+1
                and record["run_id"]==self.run_id
                and canonical(record["capacity_hours"])==canonical(self.capacity_hours)
                and canonical({k:record[k] for k in CANDIDATE_FIELDS})==self.candidate_json
                and canonical(record["knowledge_sources"])==self.source_rows_json)
        except (KeyError,TypeError,ValueError,RecursionError,OverflowError):
            return False


def _reconcile(settings,project_id,receipt,create_name,response):
    """Independent trusted read only; never retry the write.

    A save is identifiable by exact immutable revision + accepted run ID.
    Creation has no such identity; a lost create reply remains uncertain.
    """
    try:
        repo = ProjectRepository.from_settings(settings)
        revision = receipt.expected_revision+1 if receipt is not None else 0
        record = repo.get_revision(project_id,revision)
        if receipt is not None:
            return revision if receipt.matches_record(record) else None
        if (response is not None and response.get("ok") is True
                and record["name"]==create_name and record==response["data"]):
            return 0
    except Exception:
        # Any unverified storage read leaves the commit uncertain.
        pass
    return None


async def execute_project_operation(settings,store,*,project_id,approved,
                                    create_name=None,receipt=None,capture_mode=None):
    """One exclusive managed operation linked to a completed planning run.

    Caller is the trusted RunManager. A separate managed journal run avoids
    mutating a terminal planning row and is marked interrupted after restart.
    No project mutation is attempted if journal admission or consent fails.
    """
    saving = receipt is not None
    name = "save_project_plan" if saving else "create_project"
    parent = receipt.run_id if saving else None
    snapshot = {"operation":name,"provider":"none","accepted_run_id":parent,
                "expected_revision":receipt.expected_revision if saving else None}
    record = store.create_run(project_id=project_id,parent_run_id=parent,
        capture_mode=capture_mode or settings.journal_mode,settings_snapshot=snapshot,
        submission_id=new_id())
    record = store.transition_managed(record["run_id"],"running")
    capture = ExecutionCapture(store,record)
    dispatched = False
    response = None
    interrupted = False
    failure_code = None
    journal_failed = False
    status = "not_authorized" if approved is not True else "error"
    try:
        capture.emit("run_start",status="started",payload=snapshot,metadata=snapshot)
        consent = {"stage":"project_consent","operation":name,"approved":approved is True}
        capture.emit("feedback",actor="user",status="accepted" if approved is True else "rejected",
                     payload=consent,metadata=consent)
        if approved is True:
            if saving:
                accepted = store.get_run(parent)
                if (accepted is None or accepted["state"]!="completed"
                        or accepted["outcome"]!="complete" or accepted["project_id"]!=project_id
                        or accepted["journal_status"]=="failed"):
                    raise ValueError("Accepted planning record unavailable")
            args = ({"project_id":project_id,"expected_revision":receipt.expected_revision,
                     "plan":parse_json(receipt.candidate_json)} if saving else
                    {"project_id":project_id,"name":create_name})
            grant = {"save_grant":receipt.grant()} if saving else {"create_name":create_name}
            discovery = {"stage":"mcp_discovery","protocol":"mcp_stdio","operation":name}
            capture.emit("feedback",status="started",payload=discovery,metadata=discovery)
            async with asyncio.timeout(settings.run_timeout_seconds) as timeout:
                async with open_project_client(settings,project_id,**grant) as client:
                    schemas = {item.name:item.input_schema for item in await client.list_tools()}
                    if schemas.get(name)!=tool_schemas()[name]:
                        raise MCPBoundaryError("invalid_response")
                    capture.emit("feedback",status="ok",payload=discovery,metadata=discovery)
                    span = capture.begin_tool(name,"application",args)
                    token = capture.current_tool.set(span)
                    try:
                        capture.admit_tool(True,{"charged_tool_calls":1})
                        capture.mark_dispatched(span)
                        dispatched = True
                        response = await client.call(name,args)
                        capture.raw_tool_result(response,result_metadata={"protocol":"mcp_stdio"})
                        capture.mark_tool(response["ok"],reason_code=response["error_code"])
                        capture.end_tool(span,response)
                    finally:
                        capture.current_tool.reset(token)
            if timeout.expired():
                raise TimeoutError
    except asyncio.CancelledError:
        interrupted = True
        failure_code = "operation_cancelled"
    except TimeoutError:
        failure_code = "operation_timeout"
    except JournalError:
        journal_failed = True
        failure_code = "journal_failed"
    except Exception:
        failure_code = "project_operation_failed"

    revision = None
    reconciled = False
    if dispatched:
        # Even cancellation or a lost response may have committed; never replay.
        revision = _reconcile(settings,project_id,receipt,create_name,response)
        if revision is not None:
            status = "committed"
            reconciled = bool(failure_code or response is None or response.get("ok") is not True)
        elif response is not None and response.get("ok") is False and response.get("error_code") in REJECTED_CODES:
            status = "rejected"
        else:
            status = "unknown"
        if failure_code is None and response is not None and response.get("ok") is False:
            failure_code = response.get("error_code")
        if status=="unknown" and failure_code is None:
            failure_code = "commit_unverified"
    elif interrupted:
        status = "cancelled"
    elif status=="not_authorized":
        failure_code = "write_not_authorized"
    elif failure_code is None:
        failure_code = "project_operation_failed"

    summary = {"stage":"project_operation_outcome","operation":name,"status":status,
               "revision":revision,"error_code":failure_code,"reconciled":reconciled,
               "write_attempted":dispatched}
    if not capture.failed and not journal_failed:
        try:
            capture.close_open(cancelled=interrupted)
            capture.emit("feedback",status="ok" if status=="committed" else "error",
                         payload=summary,metadata=summary)
        except JournalError:
            journal_failed = True
    journal_failed = journal_failed or capture.failed
    try:
        final = store.finalize(record["run_id"],
            state="completed" if status=="committed" else "cancelled" if interrupted else
                  "timed_out" if failure_code=="operation_timeout" else
                  "incomplete" if status in ("rejected","not_authorized") else "failed",
            outcome="complete" if status=="committed" else
                    "incomplete" if status in ("rejected","not_authorized") else "error",
            summary=summary,metadata_summary=summary,elapsed_ms=capture.elapsed(),
            journal_failed=journal_failed)
        journal_status = final["journal_status"]
    except JournalError:
        journal_status = "failed"
    return {**summary,"project_id":project_id,"journal_run_id":record["run_id"],
            "journal_status":journal_status}
