"""Phase 03.3 read-only slice: native SDK tools plus actual MCP subprocess."""
import json
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from agent_framework.openai import OpenAIChatCompletionClient

from planforge.agents import build_agents
from planforge.config import Settings
from planforge.memory import ProjectRepository
from planforge.project_read import open_project_read_session
from test_schemas import sample


class ProjectReadTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.settings = replace(Settings.from_env({}),
            db_path=root/"project.db", journal_db_path=root/"execution.db",
            api_key="synthetic-key-not-for-child")
        self.repo = ProjectRepository.from_settings(self.settings)
        self.repo.create("p1", "Selected")
        self.repo.create("other", "Other private project")
        self.source = {"id":"database-sqlite-usage", "text":"Historical source text",
                       "source":"https://www.sqlite.org/whentouse.html", "score":.4}
        candidate = sample()
        candidate["architecture"]["source_ids"] = [self.source["id"]]
        self.record = self.repo.save("p1", 0, candidate, capacity_hours=10,
            run_id="1"*32, known_source_ids=frozenset({self.source["id"]}),
            knowledge_sources=[self.source])
        self.client = OpenAIChatCompletionClient(model="offline-test",
            api_key="synthetic-key", base_url="https://example.invalid/v1")

    def build(self, session=None):
        return build_agents(self.settings, capacity_hours=10, client=self.client,
                            project_read_session=session)

    async def invoke(self, tool):
        return json.loads((await tool.invoke(arguments={}))[0].text)

    async def test_native_supervisor_tools_real_read_and_scope(self):
        default = self.build()
        self.assertEqual(len(default.supervisor.default_options["tools"]), 3)
        async with open_project_read_session(self.settings, "p1",
                                             max_context_chars=8000) as session:
            bundle = self.build(session)
            supervisor = {t.name:t for t in bundle.supervisor.default_options["tools"]}
            self.assertEqual(set(supervisor), {"consult_architect", "consult_planner",
                "get_run_status", "list_projects", "get_project"})
            for agent in (bundle.architect, bundle.planner):
                self.assertFalse({"list_projects", "get_project", "create_project",
                    "save_project_plan"} & {t.name for t in agent.default_options["tools"]})
            for name in ("list_projects", "get_project"):
                schema = supervisor[name].parameters()
                self.assertEqual(schema.get("properties", {}), {})
                self.assertFalse(schema["additionalProperties"])
            listed = await self.invoke(supervisor["list_projects"])
            self.assertTrue(listed["ok"], listed)
            self.assertEqual([row["id"] for row in listed["data"]], ["p1"])
            loaded = await self.invoke(supervisor["get_project"])
            self.assertTrue(loaded["ok"], loaded)
            self.assertEqual(loaded["data"]["revision"], 1)
            self.assertEqual(loaded["data"]["requirements"], self.record["requirements"])
            self.assertNotIn("knowledge_sources", loaded["data"])
            self.assertEqual(loaded["data"]["architecture"]["source_ids"], [])
            self.assertNotIn(self.source["id"], json.dumps(loaded))
            self.assertNotIn(self.source["text"], json.dumps(loaded))
            self.assertEqual(session.loaded_record, self.record)
            detached = session.loaded_record
            detached["requirements"].clear()
            self.assertEqual(session.loaded_record, self.record)
            self.assertEqual((await self.invoke(supervisor["get_project"]))["error_code"],
                             "memory_read_already_attempted")
            self.assertEqual(session.loaded_record, self.record)
        self.assertEqual((await self.invoke(supervisor["list_projects"]))["error_code"],
                         "memory_session_closed")
        self.assertIsNone(session.loaded_record)
        self.assertEqual(self.repo.get("p1"), self.record)
        self.assertEqual(self.repo.get("other")["revision"], 0)

    async def test_fresh_session_reopens_actual_revision(self):
        async with open_project_read_session(self.settings, "p1",
                                             max_context_chars=8000) as session:
            first = await self.invoke(session.native_tools()[1])
            self.assertEqual(first["data"]["revision"], 1)
        async with open_project_read_session(self.settings, "p1",
                                             max_context_chars=8000) as session:
            second = await self.invoke(session.native_tools()[1])
            self.assertEqual(first, second)

    async def test_context_limit_fails_closed_without_truncated_baseline(self):
        async with open_project_read_session(self.settings, "p1",
                                             max_context_chars=256) as session:
            loaded = await self.invoke(session.native_tools()[1])
            self.assertEqual(loaded, {"ok":False, "data":None,
                                     "error_code":"memory_context_too_large"})
            self.assertIsNone(session.loaded_record)

    async def test_missing_selected_project_does_not_load_other_project(self):
        async with open_project_read_session(self.settings, "missing",
                                             max_context_chars=8000) as session:
            listed, get = session.native_tools()
            self.assertEqual((await self.invoke(listed))["data"], [])
            self.assertEqual((await self.invoke(get))["error_code"], "not_found")
            self.assertIsNone(session.loaded_record)
        self.assertEqual(self.repo.get("other")["revision"], 0)
