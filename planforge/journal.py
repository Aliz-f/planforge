"""Versioned, bounded, redacted diagnostic data (not project memory)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import hashlib
import math
import re
from typing import TypedDict
from urllib.parse import quote, quote_plus
from uuid import uuid4

VERSION = 1
MIB = 1024 * 1024
MAX_PAYLOAD_BYTES = 256 * 1024
MAX_EVENTS = 2000
TERMINAL_STATES = frozenset(("completed", "incomplete", "failed", "timed_out", "cancelled", "interrupted"))
ACTIVE_STATES = frozenset(("running", "queued", "cancelling"))
OUTCOMES = frozenset(("complete", "incomplete", "infeasible", "error"))
MODES = frozenset(("detailed", "metadata"))
EVENT_KINDS = frozenset((
    "run_start", "run_end", "request", "clarification", "agent_start", "agent_end",
    "model_request", "model_response", "model_error", "provider_attempt",
    "provider_attempt_end", "provider_retry", "tool_requested", "tool_start",
    "tool_result", "tool_end", "tool_blocked", "validation", "artifact", "limit",
    "error", "feedback", "metrics", "lifecycle",
))
EVENT_STATUSES = frozenset(("started", "ok", "error", "blocked", "info", "accepted", "rejected", "cancelled"))
ARTIFACT_KINDS = frozenset(("requirements", "architecture", "candidate", "review", "plan_result", "analysis"))
ACTORS = frozenset(("application", "user", "RequirementsEngineer", "SoftwareArchitect", "ProjectPlanner", "PlanCritic"))
VALIDATION_STATUSES = frozenset(("accepted", "rejected", "draft", "unvalidated"))
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_REFERENCE = re.compile(r"\bCAND-[0-9a-f]{24}\b", re.I)
_KEY_NAMES = frozenset((
    "apikey", "lehmusapikey", "authorization", "proxyauthorization", "xapikey",
    "password", "passwd", "secret", "clientsecret", "accesstoken", "refreshtoken",
    "idtoken", "token", "credential", "credentials", "cookie", "setcookie",
    "headers", "httpheaders", "requestheaders", "responseheaders", "privatekey",
    "reasoning", "reasoningcontent", "chainofthought", "thinking", "analysis",
    "reasoningtokens", "hiddenreasoning", "fingerprint", "candidatedigest",
))
# Visible text is untrusted. These are conservative, non-exhaustive heuristics.
_BEARER = re.compile(r"(?i)\bBearer\s+[^\s,;\"'<>]+")
_CREDENTIAL = re.compile(
    r"""(?ix)(\b(?:api[_ -]?key|lehmus_api_key|password|passwd|secret|client[_ -]?secret|access[_ -]?token|refresh[_ -]?token|authorization|cookie|private[_ -]?key)\b["']?\s*[:=]\s*)(?:"[^"\r\n]*"|'[^'\r\n]*'|[^\s,;}\]]+)"""
)
_KEY_PATTERN = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{12,}|github_pat_[A-Za-z0-9_]{12,}|AKIA[A-Z0-9]{16})\b")
_PRIVATE_KEY = re.compile(r"-----BEGIN [^-]*PRIVATE KEY-----[\s\S]*?(?:-----END [^-]*PRIVATE KEY-----|\Z)", re.I)
_HIDDEN = re.compile(r"<(?:think|thinking|reasoning|analysis)\b[^>]*>[\s\S]*?(?:</(?:think|thinking|reasoning|analysis)>|\Z)", re.I)
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
_MARKER = "[REDACTED]"
_OMITTED = "[OMITTED: unsupported or bounded content]"


class JournalError(RuntimeError):
    """Fixed application diagnostic; never include underlying exception text."""


class JournalCursorError(JournalError):
    """Cursor is outside the available record; refresh from an observed position."""


class JournalLimitError(JournalError):
    pass


class RunRecord(TypedDict):
    schema_version: int
    run_id: str
    session_id: str
    project_id: str | None
    parent_run_id: str | None
    attempt: int
    created_at: str
    started_at: str | None
    ended_at: str | None
    state: str
    outcome: str | None
    settings_snapshot: dict
    capture_mode: str
    journal_status: str
    summary: dict | None
    used_bytes: int


class JournalEvent(TypedDict):
    schema_version: int
    run_id: str
    seq: int
    timestamp_utc: str
    elapsed_ms: int
    kind: str
    actor: str
    span_id: str | None
    parent_span_id: str | None
    status: str
    payload: object
    redactions: int
    omissions: int


class Artifact(TypedDict):
    schema_version: int
    run_id: str
    artifact_id: str
    seq: int
    kind: str
    validation_status: str
    payload: object
    redactions: int
    omissions: int


def new_id() -> str:
    return uuid4().hex


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def check_id(value: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise JournalError("Invalid journal identifier")
    return value


def check_int(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise JournalError("Invalid journal numeric bound")
    return value


def encode(value) -> str:
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class JournalPolicy:
    retention_days: int = 30
    max_runs: int = 100
    max_bytes: int = 1024 * MIB
    run_bytes: int = 32 * MIB
    max_payload_bytes: int = MAX_PAYLOAD_BYTES
    max_events: int = MAX_EVENTS

    def __post_init__(self):
        check_int(self.retention_days, 1, 365)
        check_int(self.max_runs, 1, 1000)
        check_int(self.max_bytes, 1, 4096 * MIB)
        check_int(self.run_bytes, 1, min(64 * MIB, self.max_bytes))
        check_int(self.max_payload_bytes, 256, MAX_PAYLOAD_BYTES)
        check_int(self.max_events, 2, MAX_EVENTS)
        # Terminal event + terminal summary, metadata and row overhead reserved.
        if self.run_bytes < self.terminal_reserve + 4096:
            raise JournalError("Journal run budget cannot reserve terminal record")

    @property
    def terminal_reserve(self):
        return 2 * self.max_payload_bytes + 4096

    @classmethod
    def from_settings(cls, settings):
        return cls(settings.journal_retention_days, settings.journal_max_runs,
                   settings.journal_max_mib * MIB, settings.journal_run_mib * MIB)


@dataclass(frozen=True)
class Sanitized:
    value: object
    redactions: int
    omissions: int


class Redactor:
    """Only explicit JSON primitives; never stringify arbitrary SDK objects.

    Aliases are deterministic within the run scope, with no persisted
    mapping to the original candidate reference. All public store writes sanitize.
    """
    def __init__(self, secret: str = "", *, scope: str = ""):
        variants = set()
        if secret:
            variants.update((secret, quote(secret, safe=""), quote_plus(secret, safe=""),
                             json.dumps(secret, ensure_ascii=True)[1:-1],
                             json.dumps(secret, ensure_ascii=False)[1:-1]))
        self._secrets = tuple(sorted(filter(None, variants), key=len, reverse=True))
        self._scope = scope or new_id()

    def alias(self, reference: str) -> str:
        # Derive a journal-only alias from the random reference, not the
        # candidate fingerprint. Stable across connections for the same run.
        digest = hashlib.sha256((self._scope + ":" + reference.lower()).encode()).hexdigest()
        return "candidate-" + digest[:24]

    def clean(self, value, *, max_bytes=MAX_PAYLOAD_BYTES, metadata=False) -> Sanitized:
        if metadata:
            return Sanitized({"omitted": "metadata_only"}, 0, 1)
        redactions = omissions = 0
        nodes = 0
        remaining = max_bytes

        def clean_text(text):
            nonlocal redactions, omissions, remaining
            # Bound memory before scanning; never preserve a prefix of a cut secret.
            if len(text) > max_bytes:
                omissions += 1
                return "[OMITTED: text exceeds payload limit]"
            for secret in self._secrets:
                if secret in text:
                    redactions += text.count(secret)
                    text = text.replace(secret, _MARKER)
            for pattern, replacement in ((_PRIVATE_KEY, _MARKER), (_HIDDEN, "[OMITTED: hidden reasoning]"),
                                         (_BEARER, "Bearer " + _MARKER), (_KEY_PATTERN, _MARKER),
                                         (_CREDENTIAL, lambda m: m.group(1) + _MARKER),
                                         (_CONTROL, "")):
                text, count = pattern.subn(replacement, text)
                redactions += count
            text, count = _REFERENCE.subn(lambda m: self.alias(m.group(0)), text)
            redactions += count
            size = len(encode(text).encode("utf-8"))
            if size > remaining:
                omissions += 1
                return "[OMITTED: payload budget]"
            remaining -= size
            return text

        def walk(v, depth=0):
            nonlocal redactions, omissions, nodes, remaining
            nodes += 1
            if depth > 16 or nodes > 4096 or remaining <= 0:
                omissions += 1
                return _OMITTED
            if v is None or type(v) is bool:
                remaining -= 8
                return v
            if type(v) is int:
                if v.bit_length() > 256:
                    omissions += 1
                    return _OMITTED
                remaining -= 80
                return v
            if type(v) is float:
                if not math.isfinite(v):
                    omissions += 1
                    return _OMITTED
                remaining -= 32
                return v
            if type(v) is str:
                # Decode structured JSON strings so nested sensitive fields are
                # excluded even when delivered as a visible tool-result string.
                if len(v) <= max_bytes and v.lstrip().startswith(("{", "[")):
                    try:
                        parsed = json.loads(v)
                    except (ValueError, RecursionError):
                        parsed = None
                    if type(parsed) in (dict, list):
                        return walk(parsed, depth + 1)
                return clean_text(v)
            if type(v) is dict:
                if v.get("omitted") in ("projection_limit", "projection_item_limit", "unsupported_content_type",
                                        "unsupported_value_type", "messages_unavailable", "response_unavailable") or v.get("__omitted__") == "projection_item_limit":
                    omissions += 1
                out = {}
                for i, (k, item) in enumerate(v.items()):
                    if i >= 512 or nodes > 4096 or remaining <= 0:
                        omissions += 1
                        out["__omitted__"] = True
                        break
                    if type(k) is not str:
                        omissions += 1
                        continue
                    normalized = re.sub(r"[^a-z0-9]", "", k.lower())
                    if normalized in _KEY_NAMES:
                        redactions += 1
                        continue
                    key = clean_text(k)
                    if key in out:
                        omissions += 1
                        continue
                    out[key] = walk(item, depth + 1)
                return out
            if type(v) in (list, tuple):
                out = []
                for i, item in enumerate(v):
                    if i >= 512 or nodes > 4096 or remaining <= 0:
                        omissions += 1
                        out.append(_OMITTED)
                        break
                    out.append(walk(item, depth + 1))
                return out
            omissions += 1
            return _OMITTED

        safe = walk(value)
        if len(encode(safe).encode("utf-8")) > max_bytes:
            safe = {"omitted": "serialized_payload_limit"}
            omissions += 1
        return Sanitized(safe, redactions, omissions)
