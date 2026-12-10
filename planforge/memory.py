"""Versioned local project memory; trusted application callers only.

Structural validation is not proof of native acceptance or user authorization.
No journal reads, provider calls, MCP, agent registration or automatic retries.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
from typing import TypedDict

from planforge.schemas import (Architecture, DeferredRequirement, Number,
                               Requirement, RetrievedChunk, Task,
                               decode_candidate, validate_candidate)
from planforge.rag_native import checked_rows
from planforge.safety import contains_configured_secret

APPLICATION_ID = 0x50464D31
VERSION = 1
MAX_REVISION = 2**63 - 1
MAX_PAYLOAD_BYTES = 768 * 1024
MAX_SOURCES = 30
MAX_LIST = 100
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_RUN_ID = re.compile(r"[0-9a-f]{32}\Z")
_SOURCE_ID = re.compile(r"[a-z0-9-]{1,64}\Z")

_SCHEMA = {
    "projects": """CREATE TABLE projects (
        id TEXT PRIMARY KEY NOT NULL,
        name TEXT NOT NULL,
        current_revision INTEGER NOT NULL CHECK(current_revision >= 0),
        FOREIGN KEY(id,current_revision) REFERENCES project_revisions(project_id,revision)
            DEFERRABLE INITIALLY DEFERRED
    )""",
    "project_revisions": """CREATE TABLE project_revisions (
        project_id TEXT NOT NULL REFERENCES projects(id),
        revision INTEGER NOT NULL CHECK(revision >= 0),
        updated_at TEXT NOT NULL,
        run_id TEXT UNIQUE,
        payload TEXT,
        PRIMARY KEY(project_id,revision),
        CHECK((revision=0 AND run_id IS NULL AND payload IS NULL)
            OR (revision>0 AND run_id IS NOT NULL AND payload IS NOT NULL))
    )""",
}


class ProjectError(RuntimeError):
    """Fixed diagnostic codes; callers must not expose raw SQLite exceptions."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class ProjectSummary(TypedDict):
    id: str
    name: str
    revision: int
    updated_at: str
    run_id: str | None


class ProjectRecord(ProjectSummary):
    requirements: list[Requirement]
    assumptions: list[str]
    architecture: Architecture | None
    tasks: list[Task]
    deferred_requirements: list[DeferredRequirement]
    decisions: list[str]
    capacity_hours: Number | None
    knowledge_sources: list[RetrievedChunk]


def _id(value):
    if not isinstance(value,str) or not _ID.fullmatch(value):
        raise ProjectError("invalid_project_id")
    return value


def _name(value):
    if (not isinstance(value,str) or not 1 <= len(value) <= 200
            or not value.strip() or not value.isprintable()):
        raise ProjectError("invalid_project_name")
    return value


def _revision(value):
    if type(value) is not int or not 0 <= value <= MAX_REVISION:
        raise ProjectError("invalid_revision")
    return value


def _run_id(value):
    if not isinstance(value,str) or not _RUN_ID.fullmatch(value):
        raise ProjectError("invalid_run_id")
    return value


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _safe(value,secret):
    if not secret:
        return

    def inspect(item):
        # Check decoded fields as well as serialized objects. Re-encoding
        # an already escaped credential can otherwise hide its spelling.
        if isinstance(item,str):
            if contains_configured_secret(item,secret):
                raise ProjectError("unsafe_project_data")
        elif isinstance(item,dict):
            for key,child in item.items():
                inspect(key)
                inspect(child)
        elif isinstance(item,(list,tuple)):
            for child in item:
                inspect(child)

    try:
        inspect(value)
        if contains_configured_secret(value,secret):
            raise ProjectError("unsafe_project_data")
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise ProjectError("invalid_plan") from None


def _json(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,
                      sort_keys=True,separators=(",",":"))


def _pairs(pairs):
    value = {}
    for key,item in pairs:
        if key in value:
            raise ValueError("duplicate key")
        value[key] = item
    return value


def _nonfinite(_):
    raise ValueError("nonfinite")


def _payload(candidate,capacity_hours,known_source_ids,knowledge_sources,secret):
    """Canonical detached payload; observed membership comes from trusted caller."""
    try:
        if (type(known_source_ids) is not frozenset or len(known_source_ids)>MAX_SOURCES
                or any(not isinstance(i,str) or not _SOURCE_ID.fullmatch(i) for i in known_source_ids)):
            raise ValueError
        if knowledge_sources is None:
            knowledge_sources = []
        if not isinstance(knowledge_sources,list) or len(knowledge_sources)>MAX_SOURCES:
            raise ValueError
        # Validate before JSON normalization so tuples or noncanonical keys
        # cannot become admissible merely by serialization.
        if not validate_candidate(candidate,capacity_hours,known_source_ids=known_source_ids)["valid"]:
            raise ValueError
        canonical = _json(candidate)
        decoded = decode_candidate(canonical)
        _safe(candidate,secret)
        _safe(knowledge_sources,secret)
        rows = checked_rows({"ok":True,"chunks":knowledge_sources,"error_code":None},
                            MAX_SOURCES,secret)
        ids = [row.id for row in rows]
        if ids != decoded["architecture"]["source_ids"] or not set(ids)<=known_source_ids:
            raise ValueError
        value = {"candidate":decoded,"capacity_hours":capacity_hours,
                 "knowledge_sources":[row.record() for row in rows]}
        encoded = _json(value)
        if len(encoded.encode("utf-8"))>MAX_PAYLOAD_BYTES:
            raise ValueError
        _safe(encoded,secret)
        return encoded
    except ProjectError:
        raise
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise ProjectError("invalid_plan") from None


def _decode_payload(raw,secret):
    """Validate historical data on read, without granting fresh source authority."""
    try:
        if not isinstance(raw,str) or len(raw.encode("utf-8"))>MAX_PAYLOAD_BYTES:
            raise ValueError
        value = json.loads(raw,object_pairs_hook=_pairs,parse_constant=_nonfinite)
        if not isinstance(value,dict) or set(value)!={"candidate","capacity_hours","knowledge_sources"}:
            raise ValueError
        sources = value["knowledge_sources"]
        if not isinstance(sources,list) or len(sources)>MAX_SOURCES:
            raise ValueError
        rows = checked_rows({"ok":True,"chunks":sources,"error_code":None},MAX_SOURCES,secret)
        historical_ids = frozenset(row.id for row in rows)
        _payload(value["candidate"],value["capacity_hours"],historical_ids,sources,secret)
        return value
    except (ProjectError,ValueError,TypeError,OverflowError,RecursionError):
        raise ProjectError("corrupt_project_data") from None


def _path(path):
    try:
        path = Path(path).absolute()
        if path.suffix not in (".db",".sqlite3") or path.resolve()!=path:
            raise ProjectError("invalid_database_path")
        if path.exists():
            mode = path.lstat()
            if not stat.S_ISREG(mode.st_mode) or mode.st_nlink!=1:
                raise ProjectError("invalid_database_path")
        return path
    except (OSError,ValueError,TypeError,RuntimeError) as exc:
        if isinstance(exc,ProjectError):
            raise
        raise ProjectError("invalid_database_path") from None


def _schema(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    identity = db.execute("PRAGMA application_id").fetchone()[0]
    objects = {(row["type"],row["name"]):row["sql"] for row in db.execute(
        "SELECT type,name,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
    return identity,version,objects


def _check_schema(db):
    if _schema(db)!=(APPLICATION_ID,VERSION,{("table",k):v for k,v in _SCHEMA.items()}):
        raise ProjectError("incompatible_schema")


def _advance(db,project_id,expected_revision,next_revision):
    count = db.execute("UPDATE projects SET current_revision=? WHERE id=? AND current_revision=?",
                       (next_revision,project_id,expected_revision)).rowcount
    if count!=1:
        raise ProjectError("revision_conflict")


def _summary(row,secret):
    try:
        if row["updated_at"] is None:
            raise ValueError
        ident = _id(row["id"])
        name = _name(row["name"])
        revision = _revision(row["revision"])
        timestamp = row["updated_at"]
        if not isinstance(timestamp,str) or len(timestamp)>40:
            raise ValueError
        parsed = datetime.fromisoformat(timestamp)
        if parsed.utcoffset()!=timezone.utc.utcoffset(None):
            raise ValueError
        run_id = row["run_id"]
        if revision==0:
            if run_id is not None:
                raise ValueError
        else:
            _run_id(run_id)
        result = {"id":ident,"name":name,"revision":revision,"updated_at":timestamp,"run_id":run_id}
        _safe(result,secret)
        return result
    except (ProjectError,ValueError,TypeError,OverflowError):
        raise ProjectError("corrupt_project_data") from None


def _record(row,secret):
    summary = _summary(row,secret)
    if summary["revision"]==0:
        if row["payload"] is not None:
            raise ProjectError("corrupt_project_data")
        return {**summary,"requirements":[],"assumptions":[],"architecture":None,
                "tasks":[],"deferred_requirements":[],"decisions":[],
                "capacity_hours":None,"knowledge_sources":[]}
    value = _decode_payload(row["payload"],secret)
    return {**summary,**value["candidate"],"capacity_hours":value["capacity_hours"],
            "knowledge_sources":value["knowledge_sources"]}


_CURRENT = """SELECT p.id,p.name,p.current_revision AS revision,r.updated_at,r.run_id,r.payload
    FROM projects p LEFT JOIN project_revisions r
      ON p.id=r.project_id AND p.current_revision=r.revision WHERE p.id=?"""
_HISTORY = """SELECT p.id,p.name,r.revision,r.updated_at,r.run_id,r.payload
    FROM projects p JOIN project_revisions r ON p.id=r.project_id
    WHERE p.id=? AND r.revision=?"""
_SUMMARIES = """SELECT p.id,p.name,p.current_revision AS revision,r.updated_at,r.run_id
    FROM projects p LEFT JOIN project_revisions r
      ON p.id=r.project_id AND p.current_revision=r.revision
    WHERE p.id>? ORDER BY p.id COLLATE BINARY LIMIT ?"""


class ProjectRepository:
    """Short transactions over a distinct operator-owned SQLite database.

    Each method owns its connection; independent processes serialize writers.
    File checks protect normal local use, not concurrent hostile FS mutation.
    """
    def __init__(self,path: Path,*,secret: str="",read_only=False):
        self.path = _path(path)
        self._secret = secret
        self._read_only = read_only
        if read_only:
            if not self.path.exists():
                raise ProjectError("not_found")
            with self._transaction(write=False):
                pass
            return
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            try:
                fd = os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            except FileExistsError:
                _path(self.path)
            else:
                os.close(fd)
        except OSError:
            raise ProjectError("invalid_database_path") from None
        with self._transaction(initialize=True) as db:
            if _schema(db)==(0,0,{}):
                for sql in _SCHEMA.values():
                    db.execute(sql)
                db.execute(f"PRAGMA application_id={APPLICATION_ID}")
                db.execute(f"PRAGMA user_version={VERSION}")
            _check_schema(db)
            try:
                os.chmod(self.path,0o600)
            except OSError:
                raise ProjectError("invalid_database_path") from None

    @classmethod
    def from_settings(cls,settings,*,read_only=False):
        path = _path(settings.db_path)
        try:
            journal = Path(settings.journal_db_path).resolve()
            if path==journal or (path.exists() and journal.exists() and path.samefile(journal)):
                raise ProjectError("invalid_database_path")
        except (OSError,ValueError,RuntimeError) as exc:
            if isinstance(exc,ProjectError):
                raise
            raise ProjectError("invalid_database_path") from None
        return cls(path,secret=settings.api_key,read_only=read_only)

    @contextmanager
    def _transaction(self,*,write=True,initialize=False):
        _path(self.path)
        if write and self._read_only:
            raise ProjectError("write_not_authorized")
        try:
            # Both modes refuse a disappeared database; explicit read-only
            # queries never initialize or mutate project storage.
            mode = "ro" if self._read_only else "rw"
            with closing(sqlite3.connect(self.path.as_uri()+"?mode="+mode,uri=True,timeout=2.0)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                try:
                    if not initialize:
                        _check_schema(db)
                    yield db
                    db.commit()
                except BaseException:
                    db.rollback()
                    raise
        except sqlite3.Error as exc:
            code = getattr(exc,"sqlite_errorcode",0) & 255
            if code in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
                raise ProjectError("database_busy") from None
            raise ProjectError("database_error") from None

    def _current(self,db,project_id):
        row = db.execute(_CURRENT,(project_id,)).fetchone()
        if row is None:
            raise ProjectError("not_found")
        return _record(row,self._secret)

    def create(self,project_id: str,name: str) -> ProjectRecord:
        ident,name = _id(project_id),_name(name)
        _safe([ident,name],self._secret)
        with self._transaction() as db:
            if db.execute("SELECT 1 FROM projects WHERE id=?",(ident,)).fetchone():
                raise ProjectError("project_exists")
            db.execute("INSERT INTO projects(id,name,current_revision) VALUES(?,?,0)",(ident,name))
            db.execute("""INSERT INTO project_revisions(project_id,revision,updated_at,run_id,payload)
                          VALUES(?,0,?,NULL,NULL)""",(ident,_now()))
            return self._current(db,ident)

    def get(self,project_id: str) -> ProjectRecord:
        ident = _id(project_id)
        with self._transaction(write=False) as db:
            return self._current(db,ident)

    def list(self,*,limit: int=100,after_id: str | None=None) -> list[ProjectSummary]:
        if type(limit) is not int or not 1<=limit<=MAX_LIST:
            raise ProjectError("invalid_limit")
        cursor = "" if after_id is None else _id(after_id)
        with self._transaction(write=False) as db:
            return [_summary(row,self._secret) for row in db.execute(_SUMMARIES,(cursor,limit))]

    def get_revision(self,project_id: str,revision: int) -> ProjectRecord:
        ident,revision = _id(project_id),_revision(revision)
        with self._transaction(write=False) as db:
            row = db.execute(_HISTORY,(ident,revision)).fetchone()
            if row is None:
                raise ProjectError("not_found")
            return _record(row,self._secret)

    def save(self,project_id: str,expected_revision: int,candidate,*,capacity_hours: Number,
             run_id: str,known_source_ids: frozenset[str]=frozenset(),
             knowledge_sources: list[RetrievedChunk] | None=None) -> ProjectRecord:
        ident,revision,run_id = _id(project_id),_revision(expected_revision),_run_id(run_id)
        _safe([ident,run_id],self._secret)
        payload = _payload(candidate,capacity_hours,known_source_ids,knowledge_sources,self._secret)
        with self._transaction() as db:
            current = self._current(db,ident)
            if current["revision"]!=revision:
                raise ProjectError("revision_conflict")
            if revision==MAX_REVISION:
                raise ProjectError("revision_limit")
            if db.execute("SELECT 1 FROM project_revisions WHERE run_id=?",(run_id,)).fetchone():
                raise ProjectError("run_conflict")
            next_revision = revision+1
            db.execute("""INSERT INTO project_revisions(project_id,revision,updated_at,run_id,payload)
                          VALUES(?,?,?,?,?)""",(ident,next_revision,_now(),run_id,payload))
            _advance(db,ident,revision,next_revision)
            return self._current(db,ident)
