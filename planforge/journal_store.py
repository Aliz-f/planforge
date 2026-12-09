"""Local SQLite execution journal; no provider dependency or external telemetry."""
from __future__ import annotations

from contextlib import contextmanager, closing
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
import stat
from threading import RLock

from planforge.journal import (
    ACTIVE_STATES, ACTORS, ARTIFACT_KINDS, Artifact, EVENT_KINDS, EVENT_STATUSES,
    JournalError, JournalEvent, JournalLimitError, JournalPolicy, MAX_EVENTS, MODES, OUTCOMES,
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


def _row(row, *, remove=()):
    if row is None:
        return None
    obj = dict(row)
    for key in ("payload", "summary", "settings_snapshot"):
        if key in obj and obj[key] is not None:
            obj[key] = json.loads(obj[key])
    for key in remove:
        obj.pop(key, None)
    obj["schema_version"] = VERSION
    return obj


def _run(row):
    return _row(row, remove=("reserved_bytes", "next_seq"))


class JournalStore:
    """Short transactions, atomic sequencing and storage-side redaction.

    One store may be shared by threads. Separate processes serialize writers via
    SQLite BEGIN IMMEDIATE. Retention never removes active records. Physical DB
    size may exceed logical quota due to SQLite overhead; maintenance is explicit.
    """
    def __init__(self, path: Path, *, policy=None, secret=""):
        self.path = Path(path)
        self.policy = policy or JournalPolicy()
        self._secret = secret
        self._redactors = {}
        self._lock = RLock()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                if not stat.S_ISREG(self.path.lstat().st_mode):
                    raise JournalError("Journal path is not a regular file")
            else:
                os.close(fd)
            if self.path.is_symlink() or self.path.stat().st_nlink != 1:
                raise JournalError("Journal path must not be a link")
            os.chmod(self.path, 0o600)
        except OSError:
            raise JournalError("Cannot initialize journal file") from None
        with self._transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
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

    @classmethod
    def from_settings(cls, settings):
        return cls(settings.journal_db_path, policy=JournalPolicy.from_settings(settings),
                   secret=settings.api_key)

    @contextmanager
    def _transaction(self, *, write=True):
        try:
            with closing(sqlite3.connect(self.path, timeout=2.0)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA foreign_keys=ON")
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

    def _purge(self, db, *, reserve=0, max_terminal=None):
        cutoff = (datetime.now(timezone.utc) - timedelta(days=self.policy.retention_days)).isoformat(timespec="milliseconds")
        rows = db.execute(f"SELECT run_id, ended_at FROM runs WHERE state IN ({_TERMINAL_SQL}) "
                          "ORDER BY ended_at, run_id", _TERMINAL).fetchall()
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
                oldest = db.execute(f"SELECT run_id FROM runs WHERE state IN ({_TERMINAL_SQL}) "
                                    "ORDER BY ended_at, run_id LIMIT 1", _TERMINAL).fetchone()
                if oldest is None:
                    raise JournalLimitError("Journal quota cannot reserve a new run")
                db.execute("DELETE FROM runs WHERE run_id=?", (oldest["run_id"],))
                removed += 1
        return removed

    def create_run(self, *, session_id=None, project_id=None, parent_run_id=None,
                   attempt=1, capture_mode="detailed", settings_snapshot=None) -> RunRecord:
        if capture_mode not in MODES:
            raise JournalError("Invalid journal capture mode")
        session_id = check_id(session_id) if session_id is not None else new_id()
        project_id = check_id(project_id) if project_id is not None else None
        parent_run_id = check_id(parent_run_id) if parent_run_id is not None else None
        check_int(attempt, 1, 1000)
        run_id, now = new_id(), utc_now()
        # Settings are trusted operator metadata, but never exempt from redaction.
        clean = Redactor(self._secret).clean(settings_snapshot or {},
                                           max_bytes=self.policy.max_payload_bytes)
        snapshot = encode(clean.value)
        initial = len(snapshot.encode("utf-8")) + 1024
        if initial + self.policy.terminal_reserve > self.policy.run_bytes:
            raise JournalLimitError("Journal settings exceed run budget")
        with self._transaction() as db:
            self._purge(db, reserve=self.policy.run_bytes)
            db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                run_id, session_id, project_id, parent_run_id, attempt, now, now, None, "running",
                None, snapshot, capture_mode, "partial" if clean.omissions else "recording",
                None, initial, self.policy.run_bytes, 1))
            row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        return _run(row)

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
            check_id(span_id)
        if parent_span_id is not None:
            check_id(parent_span_id)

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
        aid = check_id(artifact_id) if artifact_id is not None else new_id()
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

    def get_artifact(self, run_id, artifact_id) -> Artifact | None:
        with self._transaction(write=False) as db:
            return _row(db.execute("SELECT * FROM artifacts WHERE run_id=? AND artifact_id=?",
                                   (check_id(run_id), check_id(artifact_id))).fetchone())

    def finalize(self, run_id, *, state, outcome=None, summary=None,
                 elapsed_ms=0, journal_failed=False, metadata_summary=None) -> RunRecord:
        if state not in TERMINAL_STATES or (outcome is not None and outcome not in OUTCOMES):
            raise JournalError("Invalid terminal journal state")
        check_id(run_id)
        with self._lock, self._transaction() as db:
            row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise JournalError("Journal run not found")
            if row["state"] in TERMINAL_STATES:
                return _run(row)
            # Metadata mode keeps only trusted summary counters/labels, no user/model text.
            clean = self._clean(run_id, summary or {}, row["capture_mode"], metadata=metadata_summary)
            serialized = encode(clean.value)
            summary_size = len(serialized.encode("utf-8")) + _ROW_OVERHEAD
            # Reserved terminal space cannot be consumed by ordinary events.
            terminal_meta = Redactor(self._secret).clean({"state": state, "outcome": outcome,
                                                         "journal_failed": bool(journal_failed)})
            self._insert_event(db, row, kind="run_end", actor="application",
                status="ok" if state == "completed" else "error", elapsed_ms=elapsed_ms,
                span_id=None, parent_span_id=None, clean=terminal_meta, terminal=True)
            latest = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            status = ("failed" if journal_failed else "metadata" if row["capture_mode"] == "metadata"
                      else "partial" if clean.omissions or latest["journal_status"] == "partial"
                      else "complete")
            if latest["used_bytes"] + summary_size > row["reserved_bytes"]:
                raise JournalLimitError("Journal terminal reserve exhausted")
            db.execute("UPDATE runs SET ended_at=?,state=?,outcome=?,summary=?,journal_status=?,"
                       "used_bytes=used_bytes+?,reserved_bytes=0 WHERE run_id=?",
                       (utc_now(), state, outcome, serialized, status, summary_size, run_id))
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
            return {"schema_version": VERSION, "run": run,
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
            result = db.execute(f"DELETE FROM runs WHERE run_id=? AND state IN ({_TERMINAL_SQL})",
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
            with self._lock, closing(sqlite3.connect(self.path, timeout=2.0)) as db:
                if db.execute("SELECT 1 FROM runs WHERE ended_at IS NULL LIMIT 1").fetchone():
                    raise JournalError("Cannot compact an active journal")
                db.execute("VACUUM")
        except sqlite3.Error:
            raise JournalError("Journal maintenance failed") from None
