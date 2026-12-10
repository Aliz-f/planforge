"""Local SQLite execution journal; no provider dependency or external telemetry."""
from __future__ import annotations

from contextlib import contextmanager, closing
from datetime import datetime, timedelta, timezone
import json
import hashlib
import re
import os
from pathlib import Path
import sqlite3
import stat
from threading import RLock

from planforge.safety import contains_configured_secret
from planforge.journal import (
    ACTIVE_STATES, ACTORS, ARTIFACT_KINDS, Artifact, EVENT_KINDS, EVENT_STATUSES,
    JournalError, JournalCursorError, JournalEvent, JournalLimitError, JournalPolicy, MAX_EVENTS, MODES, OUTCOMES,
    Redactor, RunRecord, Sanitized, TERMINAL_STATES, VALIDATION_STATUSES, VERSION,
    check_id, check_int, encode, new_id, utc_now,
)

_SCHEMA = (
    """CREATE TABLE runs (
        run_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, project_id TEXT,
        parent_run_id TEXT, attempt INTEGER NOT NULL, created_at TEXT NOT NULL,
        started_at TEXT NOT NULL, ended_at TEXT, state TEXT NOT NULL,
        outcome TEXT, settings_snapshot TEXT NOT NULL, capture_mode TEXT NOT NULL,
        journal_status TEXT NOT NULL, summary TEXT, used_bytes INTEGER NOT NULL,
        reserved_bytes INTEGER NOT NULL, next_seq INTEGER NOT NULL
    )""",
    """CREATE TABLE events (
        run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
        seq INTEGER NOT NULL, timestamp_utc TEXT NOT NULL, elapsed_ms INTEGER NOT NULL,
        kind TEXT NOT NULL, actor TEXT NOT NULL, span_id TEXT, parent_span_id TEXT,
        status TEXT NOT NULL, payload TEXT NOT NULL, redactions INTEGER NOT NULL,
        omissions INTEGER NOT NULL, PRIMARY KEY(run_id, seq)
    )""",
    """CREATE TABLE artifacts (
        run_id TEXT NOT NULL, artifact_id TEXT NOT NULL, seq INTEGER NOT NULL,
        kind TEXT NOT NULL, validation_status TEXT NOT NULL, payload TEXT NOT NULL,
        redactions INTEGER NOT NULL, omissions INTEGER NOT NULL,
        PRIMARY KEY(run_id, artifact_id),
        FOREIGN KEY(run_id, seq) REFERENCES events(run_id, seq) ON DELETE CASCADE
    )""",
    "CREATE INDEX runs_session_idx ON runs(session_id, created_at)",
    "CREATE INDEX runs_project_idx ON runs(project_id, created_at)",
    "CREATE INDEX runs_retention_idx ON runs(ended_at)",
)
_TERMINAL_SQL = ",".join("?" for _ in TERMINAL_STATES)
_TERMINAL = tuple(sorted(TERMINAL_STATES))
_ROW_OVERHEAD = 512
# Additive control index. Existing version-1 journal records stay readable.
_CONTROL_SCHEMA = """CREATE TABLE IF NOT EXISTS managed_runs (
    run_id TEXT PRIMARY KEY REFERENCES runs(run_id) ON DELETE CASCADE,
    submission_key TEXT NOT NULL UNIQUE,
    session_state TEXT NOT NULL,
    updated_at TEXT NOT NULL
)"""
_UNPROTECTED = ("NOT EXISTS (SELECT 1 FROM managed_runs m "
                "WHERE m.run_id=runs.run_id AND m.session_state IN ('waiting_for_input','recovering')) "
                "AND NOT EXISTS (SELECT 1 FROM runs child WHERE child.parent_run_id=runs.run_id "
                "AND child.state IN ('queued','running','cancelling'))")


def _submission_key(value):
    # Trusted callers generate opaque IDs; never persist the original token.
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{32}", value):
        raise JournalError("Submission ID must be an application-generated 32-character hex ID")
    return hashlib.sha256(("planforge-submission:" + value).encode()).hexdigest()


def _row(row, *, remove=()):
    if row is None:
        return None
    obj = dict(row)
    for key in ("payload", "summary", "settings_snapshot"):
        if key in obj and obj[key] is not None:
            try:
                obj[key] = json.loads(obj[key])
            except (ValueError,TypeError,RecursionError):
                raise JournalError("Invalid stored journal JSON") from None
    for key in remove:
        obj.pop(key, None)
    obj["schema_version"] = VERSION
    return obj


def _run(row):
    record = _row(row, remove=("reserved_bytes", "next_seq"))
    if record is not None and record["started_at"] == "":
        record["started_at"] = None  # legacy NOT NULL column; queued run has not started
    return record


class JournalStore:
    """Short transactions, atomic sequencing and storage-side redaction.

    One store may be shared by threads. Separate processes serialize writers via
    SQLite BEGIN IMMEDIATE. Retention never removes active records. Physical DB
    size may exceed logical quota due to SQLite overhead; maintenance is explicit.
    """
    def __init__(self, path: Path, *, policy=None, secret=""):
        self.path = Path(path).absolute()
        self.policy = policy or JournalPolicy()
        self._secret = secret
        self._redactors = {}
        self._lock = RLock()
        try:
            if self.path.resolve()!=self.path:
                raise JournalError("Journal path must not be redirected")
            self.path.parent.mkdir(parents=True, exist_ok=True)
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(fd)
            info = self.path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
                raise JournalError("Journal path must be a regular unlinked file")
            self._identity = (info.st_dev,info.st_ino)
        except (OSError,ValueError,RuntimeError) as exc:
            if isinstance(exc,JournalError):
                raise
            raise JournalError("Cannot initialize journal file") from None
        with self._transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if db.execute("PRAGMA application_id").fetchone()[0]!=0:
                raise JournalError("Refusing to open a non-journal database")
            if version == 0:
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
                    raise JournalError("Refusing to initialize a non-journal database")
                for statement in _SCHEMA:
                    db.execute(statement)
                db.execute(f"PRAGMA user_version={VERSION}")
            elif version != VERSION:
                raise JournalError("Unsupported journal schema version")
            elif not {"runs", "events", "artifacts"}.issubset(
                    {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}):
                raise JournalError("Journal schema is incomplete")
            db.execute(_CONTROL_SCHEMA)
            try:
                os.chmod(self.path,0o600)
            except OSError:
                raise JournalError("Cannot secure journal file") from None

    def _check_file(self):
        # Do not silently follow aliases or create a new DB after replacement.
        # This is local operator-owned storage, not a hostile filesystem sandbox.
        try:
            info = self.path.lstat()
            if (self.path.resolve()!=self.path or not stat.S_ISREG(info.st_mode)
                    or info.st_nlink!=1 or (info.st_dev,info.st_ino)!=self._identity):
                raise JournalError("Journal file changed; reopen the workspace")
        except (OSError,ValueError,RuntimeError) as exc:
            if isinstance(exc,JournalError):
                raise
            raise JournalError("Journal file unavailable; reopen the workspace") from None

    def _safe_id(self,value):
        check_id(value)
        if contains_configured_secret(value,self._secret):
            raise JournalError("Sensitive journal identifier")
        return value

    @classmethod
    def from_settings(cls, settings):
        return cls(settings.journal_db_path, policy=JournalPolicy.from_settings(settings),
                   secret=settings.api_key)

    @contextmanager
    def _transaction(self, *, write=True):
        try:
            self._check_file()
            with closing(sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=2.0)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA secure_delete=ON")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                try:
                    yield db
                    db.commit()
                except BaseException:
                    db.rollback()
                    raise
        except sqlite3.Error:
            raise JournalError("Journal database operation failed") from None

    def _redactor(self, run_id):
        # Run-local references are only created during live capture. No persisted
        # reverse map; after reopening, previously stored data remains immutable.
        with self._lock:
            if run_id not in self._redactors:
                if len(self._redactors) >= 1024:
                    raise JournalLimitError("Too many active journal redactors")
                self._redactors[run_id] = Redactor(self._secret, scope=run_id)
            return self._redactors[run_id]

    def reference_alias(self, run_id, reference):
        """Stable run-local alias for an application-generated candidate reference."""
        check_id(run_id)
        return self._redactor(run_id).alias(reference)

    def _clean(self, run_id, value, mode, *, metadata=None):
        redactor = self._redactor(run_id)
        if mode == "metadata" and metadata is not None:
            # Only trusted application-owned counters/labels are provided here;
            # never model text or tool arguments. Redact even this metadata.
            safe = redactor.clean({"omitted": "metadata_only", "metadata": metadata},
                                  max_bytes=self.policy.max_payload_bytes)
            return Sanitized(safe.value, safe.redactions, safe.omissions + 1)
        return redactor.clean(value, max_bytes=self.policy.max_payload_bytes,
                              metadata=(mode == "metadata"))

    def _purge(self, db, *, reserve=0, max_terminal=None, protected_run_id=None):
        cutoff = (datetime.now(timezone.utc) - timedelta(days=self.policy.retention_days)).isoformat(timespec="milliseconds")
        # During admission the child is not yet inserted, so protect its
        # retained predecessor explicitly as well as existing active links.
        eligible = f"state IN ({_TERMINAL_SQL}) AND {_UNPROTECTED}"
        params = _TERMINAL
        if protected_run_id is not None:
            eligible += " AND run_id!=?"
            params = (*params,protected_run_id)
        rows = db.execute(f"SELECT run_id, ended_at FROM runs WHERE {eligible} "
                          "ORDER BY ended_at, run_id", params).fetchall()
        max_terminal = self.policy.max_runs if max_terminal is None else max_terminal
        removed = 0
        for row in rows:
            if row["ended_at"] < cutoff or len(rows) - removed > max_terminal:
                db.execute("DELETE FROM runs WHERE run_id=?", (row["run_id"],))
                removed += 1
            else:
                break
        # Logical committed bytes + reservations for all active runs.
        def charged():
            return db.execute("SELECT COALESCE(SUM(MAX(used_bytes,reserved_bytes)),0) FROM runs").fetchone()[0]
        if reserve:
            while charged() + reserve > self.policy.max_bytes:
                oldest = db.execute(f"SELECT run_id FROM runs WHERE {eligible} "
                                    "ORDER BY ended_at, run_id LIMIT 1", params).fetchone()
                if oldest is None:
                    raise JournalLimitError("Journal quota cannot reserve a new run")
                db.execute("DELETE FROM runs WHERE run_id=?", (oldest["run_id"],))
                removed += 1
        return removed

    def create_run(self, *, session_id=None, project_id=None, parent_run_id=None,
                   attempt=1, capture_mode="detailed", settings_snapshot=None,
                   submission_id=None, continue_run_id=None,
                   recovery_run_id=None,recovery_code=None) -> RunRecord:
        if capture_mode not in MODES:
            raise JournalError("Invalid journal capture mode")
        session_id = self._safe_id(session_id) if session_id is not None else new_id()
        project_id = self._safe_id(project_id) if project_id is not None else None
        parent_run_id = self._safe_id(parent_run_id) if parent_run_id is not None else None
        check_int(attempt, 1, 1000)
        managed = submission_id is not None
        key = _submission_key(submission_id) if managed else None
        if (continue_run_id is not None or recovery_run_id is not None) and not managed:
            raise JournalError("Continuation requires managed execution")
        if recovery_run_id is not None and (continue_run_id is not None or recovery_code not in (
                'transient_provider_exhausted','invalid_specialist_arguments','invalid_architect_output',
                'invalid_critic_output','candidate_publication_failed','invalid_supervisor_json','invalid_final_selection')):
            raise JournalError('Invalid automatic recovery linkage')
        run_id, now = new_id(), utc_now()
        # Settings are trusted operator metadata, but never exempt from redaction.
        clean = Redactor(self._secret).clean(settings_snapshot or {},
                                           max_bytes=self.policy.max_payload_bytes)
        snapshot = encode(clean.value)
        initial = len(snapshot.encode("utf-8")) + 1024
        if initial + self.policy.terminal_reserve > self.policy.run_bytes:
            raise JournalLimitError("Journal settings exceed run budget")
        with self._lock, self._transaction() as db:
            if managed and db.execute("SELECT 1 FROM managed_runs WHERE submission_key=?", (key,)).fetchone():
                raise JournalError("Submission already exists")
            if continue_run_id is not None:
                previous = db.execute(
                    "SELECT r.*,m.session_state FROM runs r JOIN managed_runs m USING(run_id) WHERE run_id=?",
                    (check_id(continue_run_id),)).fetchone()
                if (previous is None or previous["session_state"] != "waiting_for_input"
                        or previous["session_id"] != session_id or previous["attempt"]+1 != attempt
                        or previous["project_id"] != project_id or parent_run_id != continue_run_id):
                    raise JournalError("Clarification continuation is not eligible")
                db.execute("UPDATE managed_runs SET session_state='continued',updated_at=? WHERE run_id=?",
                           (now, continue_run_id))
            if recovery_run_id is not None:
                previous = db.execute(
                    "SELECT r.*,m.session_state FROM runs r JOIN managed_runs m USING(run_id) WHERE run_id=?",
                    (check_id(recovery_run_id),)).fetchone()
                if (previous is None or previous["state"] not in ("failed","incomplete")
                        or previous["session_state"]!=previous["state"]
                        or previous["journal_status"] not in ("complete","metadata")
                        or previous["session_id"]!=session_id or previous["attempt"]+1!=attempt
                        or previous["project_id"]!=project_id or parent_run_id!=recovery_run_id):
                    raise JournalError("Automatic recovery predecessor is not eligible")
                # Protect the predecessor during reservation/purge, only inside
                # this transaction; either the child and link commit together
                # or neither does.
                db.execute("UPDATE managed_runs SET session_state='recovering',updated_at=? WHERE run_id=?",
                           (now,recovery_run_id))
            self._purge(db, reserve=self.policy.run_bytes,protected_run_id=parent_run_id)
            state = "queued" if managed else "running"
            db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                run_id, session_id, project_id, parent_run_id, attempt, now, "" if managed else now, None, state,
                None, snapshot, capture_mode, "partial" if clean.omissions else "recording",
                None, initial, self.policy.run_bytes, 1))
            row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if managed:
                db.execute("INSERT INTO managed_runs VALUES (?,?,?,?)", (run_id,key,"queued",now))
                self._lifecycle_event(db,row,"queued")
                if recovery_run_id is not None:
                    row = db.execute("SELECT * FROM runs WHERE run_id=?",(run_id,)).fetchone()
                    meta = {"stage":"automatic_workflow_recovery","reason_code":recovery_code,
                            "parent_run_id":recovery_run_id,"recovery_group_id":session_id}
                    self._insert_event(db,row,kind="feedback",actor="application",status="info",
                        elapsed_ms=0,span_id=None,parent_span_id=None,
                        clean=self._clean(run_id,meta,capture_mode,metadata=meta))
                    db.execute("UPDATE managed_runs SET session_state='recovery_continued',updated_at=? WHERE run_id=?",
                               (now,recovery_run_id))
                row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        return _run(row)

    def lookup_submission(self, submission_id):
        with self._transaction(write=False) as db:
            return _run(db.execute(
                "SELECT r.* FROM runs r JOIN managed_runs m USING(run_id) WHERE m.submission_key=?",
                (_submission_key(submission_id),)).fetchone())

    def managed_status(self, run_id):
        with self._transaction(write=False) as db:
            row = db.execute("SELECT * FROM runs WHERE run_id=?", (check_id(run_id),)).fetchone()
            control = db.execute("SELECT session_state,updated_at FROM managed_runs WHERE run_id=?",
                                 (run_id,)).fetchone()
            if row is None:
                return None
            return {"run":_run(row),"control":dict(control) if control is not None else None}

    def _lifecycle_event(self, db, row, state, elapsed_ms=0):
        meta = {"state":state}
        return self._insert_event(db,row,kind="lifecycle",actor="application",status="info",
            elapsed_ms=elapsed_ms,span_id=None,parent_span_id=None,
            clean=self._clean(row["run_id"],meta,row["capture_mode"],metadata=meta))

    def transition_managed(self, run_id, state, *, elapsed_ms=0):
        """Atomic managed transition, never revive a terminal row."""
        expected = {"running":"queued","cancelling":"running"}.get(state)
        if expected is None:
            raise JournalError("Invalid lifecycle transition")
        with self._lock, self._transaction() as db:
            row = self._active(db,run_id)
            control = db.execute("SELECT session_state FROM managed_runs WHERE run_id=?",
                                 (run_id,)).fetchone()
            if row["state"] != expected or control is None or control["session_state"] != expected:
                raise JournalError("Managed lifecycle transition refused")
            if state=="running" and db.execute(
                    "SELECT 1 FROM runs r JOIN managed_runs m USING(run_id) "
                    "WHERE r.state IN ('running','cancelling') LIMIT 1").fetchone():
                raise JournalError("Another managed execution is active")
            self._lifecycle_event(db,row,state,elapsed_ms)
            now = utc_now()
            db.execute("UPDATE runs SET state=?,started_at=? WHERE run_id=?",
                       (state,now if state=="running" else row["started_at"],run_id))
            db.execute("UPDATE managed_runs SET session_state=?,updated_at=? WHERE run_id=?",
                       (state,now,run_id))
            return _run(db.execute("SELECT * FROM runs WHERE run_id=?",(run_id,)).fetchone())

    def close_waiting(self, run_id, state):
        """Close a human-wait session without rewriting its terminal provider run."""
        if state not in ("incomplete","cancelled","interrupted"):
            raise JournalError("Invalid session closure")
        with self._transaction() as db:
            result = db.execute("UPDATE managed_runs SET session_state=?,updated_at=? "
                "WHERE run_id=? AND session_state='waiting_for_input'",(state,utc_now(),check_id(run_id)))
            if result.rowcount != 1:
                raise JournalError("Session is not waiting for input")

    def recover_managed(self):
        """Call only after exclusive local workspace ownership is established."""
        with self._transaction(write=False) as db:
            rows = db.execute("SELECT r.run_id,r.state,m.session_state FROM runs r "
                "JOIN managed_runs m USING(run_id) WHERE r.state IN ('queued','running','cancelling') "
                "OR m.session_state='waiting_for_input'").fetchall()
        recovered = []
        for row in rows:
            rid = row["run_id"]
            if row["session_state"]=="waiting_for_input":
                self.close_waiting(rid,"interrupted")
            else:
                meta = {"status":"interrupted","reason_code":"workspace_restarted",
                        "prior_state":row["state"],"metrics":None}
                # Last elapsed observation is a lower bound, never fabricate
                # missing provider completion, tokens or elapsed crash time.
                with self._transaction(write=False) as db:
                    elapsed = db.execute("SELECT COALESCE(MAX(elapsed_ms),0) FROM events WHERE run_id=?",
                                         (rid,)).fetchone()[0]
                self.finalize(rid,state="interrupted",summary=meta,
                              metadata_summary=meta,elapsed_ms=elapsed)
            recovered.append(rid)
        return recovered

    def get_run(self, run_id) -> RunRecord | None:
        with self._transaction(write=False) as db:
            return _run(db.execute("SELECT * FROM runs WHERE run_id=?", (check_id(run_id),)).fetchone())

    def list_runs(self, *, session_id=None, project_id=None, limit=100):
        check_int(limit, 1, 1000)
        conditions, params = [], []
        for field, value in (("session_id", session_id), ("project_id", project_id)):
            if value is not None:
                conditions.append(field + "=?")
                params.append(check_id(value))
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with self._transaction(write=False) as db:
            return [_run(row) for row in db.execute("SELECT * FROM runs" + where
                     + " ORDER BY created_at DESC, run_id DESC LIMIT ?", (*params, limit))]

    def recovery_successor(self, run_id):
        """Read only a retained automatic-recovery edge, never a manual retry."""
        check_id(run_id)
        with self._transaction(write=False) as db:
            rows = db.execute(
                "SELECT child.run_id,child.settings_snapshot FROM runs child JOIN runs parent "
                "ON child.parent_run_id=parent.run_id AND child.session_id=parent.session_id "
                "AND child.attempt=parent.attempt+1 WHERE parent.run_id=?", (run_id,))
            found = []
            for row in rows:
                try:
                    snapshot = json.loads(row["settings_snapshot"])
                    if snapshot.get("managed") is True and snapshot.get("recovery_from_run_id") == run_id:
                        found.append(row["run_id"])
                except (ValueError,TypeError,AttributeError,RecursionError):
                    raise JournalError("Invalid stored recovery linkage") from None
            if len(found)>1:
                raise JournalError("Ambiguous retained recovery linkage")
            return found[0] if found else None

    def list_run_summaries(self, *, limit=100, before_id=None, project_id=None):
        """Stable keyset page of exact lightweight run summaries, not full exports."""
        check_int(limit, 1, 100)
        conditions, params = [], []
        if project_id is not None:
            conditions.append("r.project_id=?")
            params.append(check_id(project_id))
        with self._transaction(write=False) as db:
            if before_id is not None:
                anchor = db.execute("SELECT run_id,created_at,project_id FROM runs WHERE run_id=?",
                                    (check_id(before_id),)).fetchone()
                if anchor is None or (project_id is not None and anchor["project_id"] != project_id):
                    raise JournalCursorError("Run list cursor unavailable; refresh from first page")
                conditions.append("(r.created_at<? OR (r.created_at=? AND r.run_id<?))")
                params.extend((anchor["created_at"], anchor["created_at"], anchor["run_id"]))
            where = " WHERE " + " AND ".join(conditions) if conditions else ""
            rows = db.execute(
                "SELECT r.run_id,r.state,r.project_id,r.parent_run_id,r.created_at,r.capture_mode,"
                "r.outcome,r.settings_snapshot,(SELECT e.elapsed_ms FROM events e "
                "WHERE e.run_id=r.run_id AND e.kind='run_end' ORDER BY e.seq DESC LIMIT 1) AS elapsed_ms "
                "FROM runs r" + where + " ORDER BY r.created_at DESC,r.run_id DESC LIMIT ?",
                (*params, limit))
            result = []
            for row in rows:
                value = dict(row)
                try:
                    snapshot = json.loads(value.pop("settings_snapshot"))
                    operation = snapshot.get("operation")
                except (ValueError, TypeError, AttributeError, RecursionError):
                    raise JournalError("Invalid stored settings summary") from None
                if operation is not None and not isinstance(operation, str):
                    raise JournalError("Invalid stored operation")
                result.append({**value, "operation": operation})
            return result

    def _active(self, db, run_id):
        row = db.execute("SELECT * FROM runs WHERE run_id=?", (check_id(run_id),)).fetchone()
        if row is None or row["state"] not in ACTIVE_STATES:
            raise JournalError("Journal run is not active")
        return row

    def _metadata(self, kind, actor, status, elapsed_ms, span_id, parent_span_id):
        if kind not in EVENT_KINDS or actor not in ACTORS or status not in EVENT_STATUSES:
            raise JournalError("Invalid journal event metadata")
        check_int(elapsed_ms, 0, 2**53 - 1)
        if span_id is not None:
            self._safe_id(span_id)
        if parent_span_id is not None:
            self._safe_id(parent_span_id)

    def _insert_event(self, db, run, *, kind, actor, status, elapsed_ms, span_id,
                      parent_span_id, clean, artifact=None, terminal=False):
        self._metadata(kind, actor, status, elapsed_ms, span_id, parent_span_id)
        seq = run["next_seq"]
        payload = encode(clean.value)
        size = len(payload.encode("utf-8")) + _ROW_OVERHEAD
        if artifact is not None:
            size += len(artifact[3].encode("utf-8")) + _ROW_OVERHEAD
        cap = min(run["reserved_bytes"], self.policy.run_bytes)
        allowed = cap if terminal else cap - self.policy.terminal_reserve
        last_seq = self.policy.max_events if terminal else self.policy.max_events - 1
        if seq > last_seq or run["used_bytes"] + size > allowed:
            raise JournalLimitError("Journal run event or payload budget exhausted")
        now = utc_now()
        db.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (
            run["run_id"], seq, now, elapsed_ms, kind, actor, span_id, parent_span_id,
            status, payload, clean.redactions, clean.omissions))
        omissions = clean.omissions
        if artifact is not None:
            aid, akind, validation, apayload, reds, omits = artifact
            db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?)",
                       (run["run_id"], aid, seq, akind, validation, apayload, reds, omits))
            omissions += omits
        db.execute("UPDATE runs SET used_bytes=used_bytes+?,next_seq=next_seq+1,"
                   "journal_status=CASE WHEN ? > 0 AND journal_status='recording' THEN 'partial' "
                   "ELSE journal_status END WHERE run_id=?", (size, omissions, run["run_id"]))
        return _row(db.execute("SELECT * FROM events WHERE run_id=? AND seq=?",
                               (run["run_id"], seq)).fetchone())

    def append_event(self, run_id, *, kind, actor="application", status="info", payload=None,
                     elapsed_ms=0, span_id=None, parent_span_id=None, metadata=None) -> JournalEvent:
        with self._lock, self._transaction() as db:
            run = self._active(db, run_id)
            clean = self._clean(run_id, payload, run["capture_mode"], metadata=metadata)
            return self._insert_event(db, run, kind=kind, actor=actor, status=status,
                                      elapsed_ms=elapsed_ms, span_id=span_id,
                                      parent_span_id=parent_span_id, clean=clean)

    def put_artifact(self, run_id, *, kind, validation_status, payload, actor="application",
                     span_id=None, parent_span_id=None, elapsed_ms=0, artifact_id=None) -> Artifact:
        if kind not in ARTIFACT_KINDS or validation_status not in VALIDATION_STATUSES:
            raise JournalError("Invalid journal artifact metadata")
        aid = self._safe_id(artifact_id) if artifact_id is not None else new_id()
        with self._lock, self._transaction() as db:
            run = self._active(db, run_id)
            clean = self._clean(run_id, payload, run["capture_mode"])
            # This pointer is application-owned metadata, safe even in metadata mode.
            meta = Redactor(self._secret).clean({"artifact_id": aid, "kind": kind,
                                               "validation_status": validation_status})
            event = self._insert_event(db, run, kind="artifact", actor=actor,
                status=validation_status if validation_status in EVENT_STATUSES else "info",
                elapsed_ms=elapsed_ms, span_id=span_id, parent_span_id=parent_span_id, clean=meta,
                artifact=(aid, kind, validation_status, encode(clean.value),
                          clean.redactions, clean.omissions))
            return _row(db.execute("SELECT * FROM artifacts WHERE run_id=? AND seq=?",
                                   (run_id, event["seq"])).fetchone())

    def events(self, run_id, *, after_seq=0, limit=100) -> list[JournalEvent]:
        check_id(run_id)
        check_int(after_seq, 0, 2**53 - 1)
        check_int(limit, 1, MAX_EVENTS)
        with self._transaction(write=False) as db:
            return [_row(row) for row in db.execute("SELECT * FROM events WHERE run_id=? "
                     "AND seq>? ORDER BY seq LIMIT ?", (run_id, after_seq, limit))]

    def inspection_page(self, run_id, *, after_seq=0, limit=100):
        """One consistent bounded cursor read of a retained run, never a write."""
        check_id(run_id)
        check_int(after_seq, 0, MAX_EVENTS)
        check_int(limit, 1, 100)
        with self._transaction(write=False) as db:
            row = db.execute("SELECT * FROM runs WHERE run_id=?",(run_id,)).fetchone()
            if row is None:
                return None
            if after_seq >= row["next_seq"]:
                raise JournalCursorError("Cursor exceeds recorded event sequence")
            run = _run(row)
            control = db.execute("SELECT session_state,updated_at FROM managed_runs WHERE run_id=?",
                                 (run_id,)).fetchone()
            rows = db.execute("SELECT * FROM events WHERE run_id=? AND seq>? ORDER BY seq LIMIT ?",
                              (run_id,after_seq,limit+1)).fetchall()
            more = len(rows)>limit
            events = [_row(row) for row in rows[:limit]]
            cursor = events[-1]["seq"] if events else after_seq
            artifacts = [_row(row) for row in db.execute(
                "SELECT * FROM artifacts WHERE run_id=? AND seq>? AND seq<=? ORDER BY seq",
                (run_id,after_seq,cursor))]
            return {"run":run,"control":dict(control) if control is not None else None,
                    "events":events,"artifacts":artifacts,"cursor":cursor,"more":more}

    def terminal_elapsed_ms(self, run_id) -> int | None:
        """Read the actual persisted terminal event duration, not a wall-clock estimate."""
        with self._transaction(write=False) as db:
            row = db.execute("SELECT elapsed_ms FROM events WHERE run_id=? AND kind='run_end' "
                             "ORDER BY seq DESC LIMIT 1",(check_id(run_id),)).fetchone()
            return None if row is None else row["elapsed_ms"]

    def get_artifact(self, run_id, artifact_id) -> Artifact | None:
        with self._transaction(write=False) as db:
            return _row(db.execute("SELECT * FROM artifacts WHERE run_id=? AND artifact_id=?",
                                   (check_id(run_id), check_id(artifact_id))).fetchone())

    def finalize(self, run_id, *, state, outcome=None, summary=None,
                 elapsed_ms=0, journal_failed=False, metadata_summary=None,
                 session_state=None) -> RunRecord:
        if state not in TERMINAL_STATES or (outcome is not None and outcome not in OUTCOMES):
            raise JournalError("Invalid terminal journal state")
        check_id(run_id)
        with self._lock, self._transaction() as db:
            row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise JournalError("Journal run not found")
            if row["state"] in TERMINAL_STATES:
                return _run(row)
            control = db.execute("SELECT session_state FROM managed_runs WHERE run_id=?",(run_id,)).fetchone()
            if row["state"] == "cancelling" and state not in ("cancelled","interrupted"):
                # Cancellation wins over late model completion.
                state,outcome,session_state = "cancelled",None,None
                summary = metadata_summary = {"status":"cancelled","reason_code":"cancel_requested"}
            if control is not None and row["state"]=="queued" and state not in ("failed","cancelled","interrupted"):
                raise JournalError("Queued run cannot complete without execution")
            if session_state is not None and (control is None or session_state!="waiting_for_input" or state!="incomplete"):
                raise JournalError("Invalid terminal session state")
            # Metadata mode keeps only trusted summary counters/labels, no user/model text.
            clean = self._clean(run_id, summary or {}, row["capture_mode"], metadata=metadata_summary)
            serialized = encode(clean.value)
            summary_size = len(serialized.encode("utf-8")) + _ROW_OVERHEAD
            # Reserved terminal space cannot be consumed by ordinary events.
            terminal_data = {"state":state,"outcome":outcome,"journal_failed":bool(journal_failed)}
            if control is not None:
                terminal_data["session_state"] = session_state or state
            terminal_meta = Redactor(self._secret).clean(terminal_data)
            self._insert_event(db, row, kind="run_end", actor="application",
                status="ok" if state=="completed" else "cancelled" if control is not None and state=="cancelled" else "error",
                elapsed_ms=elapsed_ms,
                span_id=None, parent_span_id=None, clean=terminal_meta, terminal=True)
            latest = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            status = ("failed" if journal_failed else "metadata" if row["capture_mode"] == "metadata"
                      else "partial" if state=="interrupted" or clean.omissions or latest["journal_status"] == "partial"
                      else "complete")
            if latest["used_bytes"] + summary_size > row["reserved_bytes"]:
                raise JournalLimitError("Journal terminal reserve exhausted")
            db.execute("UPDATE runs SET ended_at=?,state=?,outcome=?,summary=?,journal_status=?,"
                       "used_bytes=used_bytes+?,reserved_bytes=0 WHERE run_id=?",
                       (utc_now(), state, outcome, serialized, status, summary_size, run_id))
            if control is not None:
                db.execute("UPDATE managed_runs SET session_state=?,updated_at=? WHERE run_id=?",
                           (session_state or state,utc_now(),run_id))
            finished = _run(db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone())
            self._purge(db)
        with self._lock:
            self._redactors.pop(run_id, None)
        return finished

    def export_run(self, run_id) -> dict:
        check_id(run_id)
        with self._transaction(write=False) as db:
            run = _run(db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone())
            if run is None:
                raise JournalError("Journal run not found")
            control = db.execute("SELECT session_state,updated_at FROM managed_runs WHERE run_id=?",(run_id,)).fetchone()
            return {"schema_version": VERSION, "run": run,
                    **({"control":dict(control)} if control is not None else {}),
                    "events": [_row(row) for row in db.execute(
                        "SELECT * FROM events WHERE run_id=? ORDER BY seq", (run_id,))],
                    "artifacts": [_row(row) for row in db.execute(
                        "SELECT * FROM artifacts WHERE run_id=? ORDER BY seq", (run_id,))]}

    def purge_terminal(self):
        with self._transaction() as db:
            return self._purge(db)

    def delete_run(self, run_id, *, confirm=False):
        check_id(run_id)
        if confirm is not True:
            raise JournalError("Explicit confirmation required to delete journal run")
        with self._transaction() as db:
            result = db.execute(f"DELETE FROM runs WHERE run_id=? AND state IN ({_TERMINAL_SQL}) AND {_UNPROTECTED}",
                                (run_id, *_TERMINAL))
            return bool(result.rowcount)

    def health(self):
        with self._transaction(write=False) as db:
            row = db.execute("SELECT COUNT(*) AS runs,COALESCE(SUM(used_bytes),0) AS used_bytes,"
                             "COALESCE(SUM(MAX(used_bytes,reserved_bytes)),0) AS charged_bytes FROM runs").fetchone()
            return {**dict(row), "schema_version": VERSION, "quota_bytes": self.policy.max_bytes,
                    "physical_db_bytes": self.path.stat().st_size}

    def compact(self, *, confirm=False):
        """Explicit local maintenance, never from an agent or while runs active."""
        if confirm is not True:
            raise JournalError("Explicit confirmation required for journal maintenance")
        # No cross-process manager yet: SQLite itself serializes VACUUM and writers.
        # Avoid automatic compaction; it can require additional disk space.
        try:
            self._check_file()
            with self._lock, closing(sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=2.0)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                if db.execute("SELECT 1 FROM runs WHERE ended_at IS NULL LIMIT 1").fetchone():
                    raise JournalError("Cannot compact an active journal")
                db.execute("VACUUM")
        except sqlite3.Error:
            raise JournalError("Journal maintenance failed") from None
