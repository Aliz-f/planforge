"""Offline runtime-image checks, executed through stdin by Docker CI.

No provider requests, user data or generated fixtures. This script is not
copied into the production image.
"""
import contextlib
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import sys
import tempfile
from importlib.metadata import version

from agent_framework import Agent, tool
from agent_framework.openai import OpenAIChatClient, OpenAIChatCompletionClient
from dotenv import load_dotenv
from fastapi import FastAPI
import uvicorn

from planforge.api.frontend import BUILD_ROOT, FrontendBuild
from planforge.config import ROOT, Settings
from planforge.rag import KnowledgeRetriever

assert ROOT == Path("/app")
assert sys.version_info[:2] == (3, 12)
assert sys.executable == "/opt/venv/bin/python"
assert os.getuid() == os.getgid() == 10001
assert version("agent-framework") == "1.26.0"
assert version("mcp") == "2.3.0"
assert version("fastapi") == "0.162.7"
assert version("uvicorn") == "0.56.0"
assert not os.access(ROOT, os.W_OK)
assert not os.access(ROOT / "planforge", os.W_OK)
assert not os.access(Path("/opt/venv"), os.W_OK)
# Local restrictive checkout modes must never leak into packaged source/assets.
for name in ("planforge", "prompts", "knowledge_base", "frontend"):
    tree = ROOT / name
    for path in (tree, *tree.rglob("*")):
        info = path.lstat()
        assert info.st_uid == info.st_gid == 0, path
        assert not path.is_symlink(), path
        mode = stat.S_IMODE(info.st_mode)
        if path.is_dir():
            assert mode == 0o755 and os.access(path, os.R_OK | os.X_OK), path
        else:
            assert path.is_file() and mode == 0o644 and os.access(path, os.R_OK), path
        assert not os.access(path, os.W_OK), path
from planforge.run_manager import WorkspaceLease
from planforge.demo_bootstrap import initialize

data = ROOT / "data"
assert stat.S_IMODE(data.stat().st_mode) == 0o700
assert os.access(data, os.W_OK)
assert not list(data.iterdir()), "Image must start with an empty data directory"
assert not os.environ.get("LEHMUS_API_KEY")
assert not Settings.from_env({}).api_key
for executable in ("node", "npm", "uv"):
    assert shutil.which(executable) is None, executable
for path in (".git", ".env", "logs", "outputs", "tests", "scripts",
             "frontend/src", "frontend/node_modules", "frontend/dist/preview.html",
             "knowledge_base/imported", "planforge/local-secret.txt"):
    assert not (ROOT / path).exists(), path
for role in ("architect", "planner", "supervisor", "clarification", "critic", "critic_supervisor"):
    assert (ROOT / "prompts" / (role + ".md")).read_text().strip()
build = FrontendBuild.load(BUILD_ROOT)
assert "/index.html" in build.files and any(p.endswith(".js") for p in build.files)
for path, (content, _) in build.files.items():
    assert b"PLANFORGE_DOCKER_TEST_SENTINEL" not in content, path
retriever = KnowledgeRetriever.from_settings(Settings.from_env({}))
assert retriever.statistics["documents"] == 15
assert retriever.search_knowledge("SQLite concurrent writes")
with tempfile.TemporaryDirectory(dir=data) as folder:
    with contextlib.closing(sqlite3.connect(Path(folder) / "probe.sqlite3")) as db:
        db.execute("CREATE TABLE probe (value INTEGER)")
        db.execute("INSERT INTO probe VALUES (1)")
        db.commit()
        assert db.execute("SELECT value FROM probe").fetchone() == (1,)
with tempfile.TemporaryDirectory() as folder:
    assert Path(folder).is_dir()
print("Offline runtime imports, nonroot permissions, compiled UI, curated RAG and SQLite passed.")
