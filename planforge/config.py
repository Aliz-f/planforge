"""Central configuration; pure validation works offline."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
from urllib.parse import urlsplit
from collections.abc import Mapping

ROOT = Path(__file__).resolve().parents[1]

def _int(env, name, default, lo, hi):
    try:
        value = int(env.get(name, str(default)))
    except (ValueError, TypeError):
        raise ValueError(f"{name} must be an integer") from None
    if not lo <= value <= hi:
        raise ValueError(f"{name} must be between {lo} and {hi}")
    return value

def _path(env, name, default, folder, *, reject_redirect=False):
    raw = env.get(name, default)
    if not raw.strip():
        raise ValueError(f"{name} cannot be empty")
    lexical = (ROOT / raw).absolute()
    try:
        path = lexical.resolve()
        base = (ROOT / folder).resolve()
    except (OSError, RuntimeError, ValueError):
        raise ValueError(f"{name} has an invalid path") from None
    if reject_redirect and (lexical != path or base != (ROOT / folder).absolute()):
        raise ValueError(f"{name} must not use symlinks or redirected paths")
    if not path.is_relative_to(base):
        raise ValueError(f"{name} must stay inside {folder}/")
    return path

def _bool(env,name,default=False):
    value = env.get(name,"true" if default else "false")
    if value not in ("true","false"):
        raise ValueError(f"{name} must be true or false")
    return value == "true"

@dataclass(frozen=True, repr=False)
class Settings:
    api_key: str
    base_url: str
    model: str
    api_mode: str
    run_timeout_seconds: int
    max_input_chars: int
    max_tool_calls: int
    max_revisions: int
    rag_top_k: int
    knowledge_dir: Path
    db_path: Path
    log_level: str
    ui_port: int
    journal_db_path: Path
    journal_mode: str
    journal_retention_days: int
    journal_max_runs: int
    journal_max_mib: int
    journal_run_mib: int
    max_model_turns: int
    provider_attempt_timeout_seconds: int
    max_provider_retries: int
    max_queued_runs: int
    auto_retry_run: bool
    max_run_retries: int

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None):
        e = os.environ if env is None else env
        key = e.get("LEHMUS_API_KEY", "")
        if any(c.isspace() for c in key):
            raise ValueError("LEHMUS_API_KEY must not contain whitespace")
        url = e.get("LEHMUS_BASE_URL", "https://api.lehmus-ai.oulu.fi/v1").rstrip("/")
        try:
            parsed = urlsplit(url)
            port = parsed.port  # validates malformed and out-of-range ports
            valid_url = (parsed.scheme == "https" and parsed.hostname and not parsed.username
                         and not parsed.password and not parsed.query and not parsed.fragment
                         and parsed.path.endswith("/v1") and (port is None or 1 <= port <= 65535)
                         and not any(c.isspace() for c in url))
        except ValueError:
            valid_url = False
        if not valid_url:
            raise ValueError("LEHMUS_BASE_URL must be an HTTPS /v1 base URL without credentials")
        model = e.get("LEHMUS_MODEL", "azsydsttjnlbfjbgqnwd")
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", model):
            raise ValueError("LEHMUS_MODEL is invalid")
        api_mode = e.get("LEHMUS_API_MODE", "chat_completions")
        if api_mode not in {"responses", "chat_completions"}:
            raise ValueError("LEHMUS_API_MODE must be responses or chat_completions")
        db = _path(e, "PLANFORGE_DB_PATH", "data/planforge.sqlite3", "data", reject_redirect=True)
        if db.suffix not in {".db", ".sqlite3"}:
            raise ValueError("PLANFORGE_DB_PATH must end in .db or .sqlite3")
        level = e.get("PLANFORGE_LOG_LEVEL", "INFO")
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
            raise ValueError("PLANFORGE_LOG_LEVEL is invalid")
        journal_db = _path(e, "PLANFORGE_JOURNAL_DB_PATH", "data/execution.sqlite3", "data", reject_redirect=True)
        if journal_db.suffix not in {".db", ".sqlite3"} or journal_db == db:
            raise ValueError("PLANFORGE_JOURNAL_DB_PATH must be a separate .db or .sqlite3")
        mode = e.get("PLANFORGE_JOURNAL_MODE", "detailed")
        if mode not in {"detailed", "metadata"}:
            raise ValueError("PLANFORGE_JOURNAL_MODE is invalid")
        total_mib = _int(e, "PLANFORGE_JOURNAL_MAX_MIB", 1024, 64, 4096)
        run_mib = _int(e, "PLANFORGE_JOURNAL_RUN_MIB", 32, 1, 64)
        if run_mib > total_mib:
            raise ValueError("Journal run quota cannot exceed total quota")
        return cls(key, url, model, api_mode,
            _int(e,"PLANFORGE_RUN_TIMEOUT_SECONDS",180,15,600),
            _int(e,"PLANFORGE_MAX_INPUT_CHARS",8000,256,32000),
            _int(e,"PLANFORGE_MAX_TOOL_CALLS",16,3,64),
            _int(e,"PLANFORGE_MAX_REVISIONS",2,0,5),
            _int(e,"PLANFORGE_RAG_TOP_K",3,1,10),
            _path(e,"PLANFORGE_KNOWLEDGE_DIR","knowledge_base","knowledge_base",reject_redirect=True),
            db, level, _int(e,"PLANFORGE_UI_PORT",8501,1024,65535),
            journal_db, mode, _int(e,"PLANFORGE_JOURNAL_RETENTION_DAYS",30,1,365),
            _int(e,"PLANFORGE_JOURNAL_MAX_RUNS",100,1,1000), total_mib, run_mib,
            _int(e,"PLANFORGE_MAX_MODEL_TURNS",40,4,128),
            _int(e,"PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS",45,5,180),
            _int(e,"PLANFORGE_MAX_PROVIDER_RETRIES",2,0,3),
            _int(e,"PLANFORGE_MAX_QUEUED_RUNS",3,0,10),
            _bool(e,"PLANFORGE_AUTO_RETRY_RUN"),
            _int(e,"PLANFORGE_MAX_RUN_RETRIES",1,0,1))

    def require_key(self):
        if not self.api_key:
            raise ValueError("Set LEHMUS_API_KEY locally in .env")
        return self.api_key

def load_settings():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    return Settings.from_env()
