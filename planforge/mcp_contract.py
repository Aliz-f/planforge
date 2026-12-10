"""Shared strict local MCP envelope and tool contract, no model authority."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from planforge.memory import (_id, _name, _revision, _run_id, _payload,
                              _path, _safe, _summary, _record, ProjectError, MAX_PAYLOAD_BYTES,
                              MAX_REVISION, MAX_SOURCES)
from planforge.rag_native import checked_rows
from planforge.schemas import MAX_CANDIDATE_CHARS

MAX_SCOPE_BYTES = 512 * 1024
MAX_ARGUMENT_BYTES = MAX_PAYLOAD_BYTES
SCOPE_VERSION = 1
TOOL_NAMES = ("list_projects","get_project","create_project","save_project_plan")
ERROR_CODES = frozenset({
    "invalid_arguments","unknown_tool","project_scope_denied","write_not_authorized",
    "invalid_project_id","invalid_project_name","invalid_revision","invalid_run_id",
    "invalid_limit","invalid_plan","unsafe_project_data","not_found","project_exists",
    "revision_conflict","revision_limit","run_conflict","invalid_database_path",
    "incompatible_schema","corrupt_project_data","database_busy","database_error",
    "protocol_error","invalid_response","invalid_scope","invalid_grant",
})
SUMMARY_FIELDS = ("id","name","revision","updated_at","run_id")
RECORD_FIELDS = frozenset((*SUMMARY_FIELDS,"requirements","assumptions","architecture",
    "tasks","deferred_requirements","decisions","capacity_hours","knowledge_sources"))
_CANDIDATE_FIELDS = frozenset(("requirements","assumptions","architecture","tasks",
                               "deferred_requirements","decisions"))
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_SOURCE_ID = re.compile(r"[a-z0-9-]{1,64}\Z")


class MCPBoundaryError(RuntimeError):
    def __init__(self,code):
        self.code = code
        super().__init__(code)


def canonical(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":"))


def digest(payload):
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def failure(code):
    return {"ok":False,"data":None,"error_code":code if code in ERROR_CODES else "protocol_error"}


def success(data):
    return {"ok":True,"data":data,"error_code":None}


def parse_json(raw):
    def pairs(items):
        result = {}
        for key,value in items:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result
    def reject(_):
        raise ValueError("nonfinite")
    value = json.loads(raw,object_pairs_hook=pairs,parse_constant=reject)
    json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
    return value


def tool_schemas():
    ident = {"type":"string","pattern":"^[A-Za-z0-9_-]{1,64}$","minLength":1,"maxLength":64}
    plan = {"type":"object","properties":{
        key:{"type":"object" if key=="architecture" else "array"}
        for key in sorted(_CANDIDATE_FIELDS)},
        "required":sorted(_CANDIDATE_FIELDS),"additionalProperties":False}
    props = {
        "list_projects":{},
        "get_project":{"project_id":ident},
        "create_project":{"project_id":ident,"name":{"type":"string","minLength":1,"maxLength":200}},
        "save_project_plan":{"project_id":ident,"expected_revision":{"type":"integer",
                             "minimum":0,"maximum":MAX_REVISION},"plan":plan},
    }
    return {name:{"type":"object","properties":p,"required":list(p),"additionalProperties":False}
            for name,p in props.items()}


def argument_error(name,args):
    if name not in TOOL_NAMES:
        return "unknown_tool"
    try:
        if not isinstance(args,dict) or set(args)!=set(tool_schemas()[name]["required"]):
            return "invalid_arguments"
        if len(canonical(args).encode("utf-8"))>MAX_ARGUMENT_BYTES:
            return "invalid_arguments"
        if name!="list_projects":
            _id(args["project_id"])
        if name=="create_project":
            _name(args["name"])
        if name=="save_project_plan":
            _revision(args["expected_revision"])
            plan = args["plan"]
            if (not isinstance(plan,dict) or set(plan)!=_CANDIDATE_FIELDS
                    or len(canonical(plan))>MAX_CANDIDATE_CHARS):
                return "invalid_arguments"
        return None
    except (ProjectError,ValueError,TypeError,OverflowError,RecursionError):
        return "invalid_arguments"


def checked_paths(db_path,journal_path):
    try:
        path = _path(db_path)
        journal = Path(journal_path).resolve()
        if path==journal or (path.exists() and journal.exists() and path.samefile(journal)):
            raise ProjectError("invalid_database_path")
        return path,journal
    except (ProjectError,OSError,ValueError,RuntimeError,TypeError):
        raise MCPBoundaryError("invalid_database_path") from None


def build_scope(settings,selected_project,create_name,save_grant):
    ident = _id(selected_project)
    if create_name is not None:
        _name(create_name)
    db,journal = checked_paths(settings.db_path,settings.journal_db_path)
    scope = {"version":SCOPE_VERSION,"db_path":str(db),"journal_path":str(journal),
             "selected_project":ident,"create_name":create_name,"save":None}
    if save_grant is not None:
        _revision(save_grant.expected_revision)
        _run_id(save_grant.run_id)
        payload = _payload(save_grant.candidate,save_grant.capacity_hours,
                           save_grant.known_source_ids,save_grant.knowledge_sources,
                           settings.api_key)
        detached = parse_json(payload)
        scope["save"] = {"digest":digest(payload),"expected_revision":save_grant.expected_revision,
                         "run_id":save_grant.run_id,"capacity_hours":detached["capacity_hours"],
                         "known_source_ids":sorted(save_grant.known_source_ids),
                         "knowledge_sources":detached["knowledge_sources"]}
    _safe(scope,settings.api_key)
    return scope


def check_scope(scope):
    """Validate private startup metadata; never accepts a scope over MCP."""
    try:
        if (not isinstance(scope,dict) or set(scope)!={"version","db_path","journal_path",
                "selected_project","create_name","save"} or type(scope["version"]) is not int
                or scope["version"]!=SCOPE_VERSION):
            raise ValueError
        _id(scope["selected_project"])
        if scope["create_name"] is not None:
            _name(scope["create_name"])
        for key in ("db_path","journal_path"):
            if not isinstance(scope[key],str) or not Path(scope[key]).is_absolute():
                raise ValueError
        checked_paths(scope["db_path"],scope["journal_path"])
        save = scope["save"]
        if save is not None:
            if (not isinstance(save,dict) or set(save)!={"digest","expected_revision","run_id",
                    "capacity_hours","known_source_ids","knowledge_sources"}
                    or not isinstance(save["digest"],str) or not _DIGEST.fullmatch(save["digest"])):
                raise ValueError
            _revision(save["expected_revision"])
            _run_id(save["run_id"])
            from planforge.validation import validate_plan
            if validate_plan([],save["capacity_hours"])["capacity_hours"] is None:
                raise ValueError
            ids = save["known_source_ids"]
            if (not isinstance(ids,list) or len(ids)>MAX_SOURCES or
                    any(not isinstance(i,str) or not _SOURCE_ID.fullmatch(i) for i in ids)
                    or ids!=sorted(set(ids))):
                raise ValueError
            rows = checked_rows({"ok":True,"chunks":save["knowledge_sources"],"error_code":None},
                                MAX_SOURCES,"")
            if not {row.id for row in rows}<=set(ids):
                raise ValueError
        return scope
    except (ProjectError,MCPBoundaryError,ValueError,TypeError,OverflowError,RecursionError):
        raise MCPBoundaryError("invalid_scope") from None


def checked_response(name,result,selected,secret,*,arguments=None):
    """Do not forward raw SDK data; shape, scope and configured-key guard."""
    try:
        value = result.structured_content
        if (not isinstance(value,dict) or set(value)!={"ok","data","error_code"}
                or type(value["ok"]) is not bool
                or result.is_error is not (not value["ok"])
                or len(canonical(value).encode("utf-8"))>MAX_PAYLOAD_BYTES+4096):
            return failure("invalid_response")
        _safe(value,secret)
        if not value["ok"]:
            if (value["data"] is not None or not isinstance(value["error_code"],str)
                    or value["error_code"] not in ERROR_CODES):
                return failure("invalid_response")
        else:
            if value["error_code"] is not None:
                return failure("invalid_response")
            data = value["data"]
            if name=="list_projects":
                if (not isinstance(data,list) or len(data)>1 or any(
                        not isinstance(row,dict) or set(row)!=set(SUMMARY_FIELDS)
                        or row["id"]!=selected for row in data)):
                    return failure("invalid_response")
                for row in data:
                    _summary(row,secret)
            else:
                if not isinstance(data,dict) or set(data)!=RECORD_FIELDS or data["id"]!=selected:
                    return failure("invalid_response")
                # Reuse the repository's exact historical record validation;
                # a successful protocol envelope alone is not valid memory.
                summary = _summary(data,secret)
                candidate = {k:data[k] for k in _CANDIDATE_FIELDS}
                payload = None if summary["revision"]==0 else canonical({
                    "candidate":candidate,"capacity_hours":data["capacity_hours"],
                    "knowledge_sources":data["knowledge_sources"]})
                if canonical(_record({**summary,"payload":payload},secret))!=canonical(data):
                    return failure("invalid_response")
                if name=="create_project":
                    if summary["revision"]!=0 or (arguments is not None and
                            summary["name"]!=arguments["name"]):
                        return failure("invalid_response")
                if name=="save_project_plan":
                    if summary["revision"]==0 or (arguments is not None and
                            (summary["revision"]!=arguments["expected_revision"]+1 or
                             canonical(candidate)!=canonical(arguments["plan"]))):
                        return failure("invalid_response")
        return value
    except ProjectError as exc:
        return failure("unsafe_project_data" if exc.code=="unsafe_project_data" else "invalid_response")
    except (AttributeError,KeyError,ValueError,TypeError,OverflowError,RecursionError):
        return failure("invalid_response")
