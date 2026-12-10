"""Actual MCP SDK client/server over subprocess stdio, synthetic local data."""
import copy
from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from planforge.config import Settings
from planforge.memory import ProjectRepository, ProjectError
from planforge.mcp_client import open_project_client, SaveGrant, MCPBoundaryError
from test_schemas import sample

RUN = "1"*32
SOURCE = {"id":"database-sqlite-usage","text":"Local storage",
          "source":"https://www.sqlite.org/whentouse.html","score":.4}
TOOLS = {"list_projects","get_project","create_project","save_project_plan"}


class MCPStdioTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.settings = replace(Settings.from_env({}),db_path=root/"project.db",
                                journal_db_path=root/"execution.db",api_key="test-key-never-child")
        self.repo = ProjectRepository.from_settings(self.settings)
        self.repo.create("other","Private other project")

    def grant(self,candidate=None,**kwargs):
        return SaveGrant(candidate=sample() if candidate is None else candidate,
                         expected_revision=kwargs.pop("expected_revision",0),
                         capacity_hours=kwargs.pop("capacity_hours",10),
                         run_id=kwargs.pop("run_id",RUN),**kwargs)

    def fail(self,result,code):
        self.assertEqual(result,{"ok":False,"data":None,"error_code":code})

    async def test_real_discovery_read_scope_and_default_denials(self):
        self.repo.create("p1","Selected")
        async with open_project_client(self.settings,"p1") as client:
            tools = await client.list_tools()
            self.assertEqual({tool.name for tool in tools},TOOLS)
            for tool in tools:
                self.assertFalse(tool.input_schema["additionalProperties"])
            self.assertEqual((await client.call("list_projects"))["data"],self.repo.list(after_id="other"))
            self.assertEqual((await client.call("get_project",{"project_id":"p1"}))["data"],self.repo.get("p1"))
            self.fail(await client.call("get_project",{"project_id":"other"}),"project_scope_denied")
            self.fail(await client.call("get_project",{"project_id":"absent"}),"project_scope_denied")
            self.fail(await client.call("create_project",{"project_id":"p1","name":"Selected"}),"write_not_authorized")
            self.fail(await client.call("save_project_plan",{"project_id":"p1","expected_revision":0,"plan":sample()}),"write_not_authorized")
        self.assertEqual(self.repo.get("p1")["revision"],0)

    async def test_granted_create_save_exact_evidence_and_restart(self):
        candidate = sample()
        candidate["architecture"]["source_ids"] = [SOURCE["id"]]
        grant = self.grant(candidate,known_source_ids=frozenset({SOURCE["id"]}),knowledge_sources=[SOURCE])
        async with open_project_client(self.settings,"p1",create_name="One",save_grant=grant) as client:
            self.assertEqual((await client.call("list_projects"))["data"],[])
            self.fail(await client.call("create_project",{"project_id":"other","name":"One"}),"project_scope_denied")
            self.fail(await client.call("create_project",{"project_id":"p1","name":"Changed"}),"write_not_authorized")
            empty = await client.call("create_project",{"project_id":"p1","name":"One"})
            self.assertTrue(empty["ok"])
            self.assertEqual(empty["data"]["revision"],0)
            self.fail(await client.call("create_project",{"project_id":"p1","name":"One"}),"write_not_authorized")
            args = {"project_id":"p1","expected_revision":0,"plan":candidate}
            changed = copy.deepcopy(args)
            changed["plan"]["decisions"].append("Unapproved alteration")
            self.fail(await client.call("save_project_plan",changed),"write_not_authorized")
            self.fail(await client.call("save_project_plan",{**args,"expected_revision":1}),"write_not_authorized")
            saved = await client.call("save_project_plan",args)
            self.assertTrue(saved["ok"])
            self.assertEqual(saved["data"]["revision"],1)
            self.assertEqual(saved["data"]["knowledge_sources"],[SOURCE])
            self.assertEqual(saved["data"]["run_id"],RUN)
            self.fail(await client.call("save_project_plan",args),"write_not_authorized")
        async with open_project_client(self.settings,"p1") as reopened:
            self.assertEqual((await reopened.call("get_project",{"project_id":"p1"}))["data"],saved["data"])
        self.assertEqual(self.repo.get("other")["revision"],0)
        self.assertEqual(self.repo.get_revision("p1",0)["revision"],0)
        self.assertFalse(self.settings.journal_db_path.exists())

    async def test_stale_grant_consumed_after_conflict(self):
        self.repo.create("p1","One")
        self.repo.save("p1",0,sample(),capacity_hours=10,run_id="2"*32)
        async with open_project_client(self.settings,"p1",save_grant=self.grant()) as client:
            args={"project_id":"p1","expected_revision":0,"plan":sample()}
            self.fail(await client.call("save_project_plan",args),"revision_conflict")
            self.fail(await client.call("save_project_plan",args),"write_not_authorized")
        self.assertEqual(self.repo.get("p1")["revision"],1)

    async def test_invalid_args_and_no_extra_authority(self):
        self.repo.create("p1","One")
        async with open_project_client(self.settings,"p1",save_grant=self.grant()) as client:
            for name,args in [
                ("list_projects",{"all":True}),("get_project",{"project_id":1}),
                ("get_project",{}),("get_project",{"project_id":"p1","path":"/tmp/other.db"}),
                ("save_project_plan",{"project_id":"p1","expected_revision":False,"plan":sample()}),
                ("save_project_plan",{"project_id":"p1","expected_revision":0,"plan":sample(),"capacity_hours":100}),
            ]:
                self.fail(await client.call(name,args),"invalid_arguments")
            self.fail(await client.call("delete_project",{"project_id":"p1"}),"unknown_tool")
        self.assertEqual(self.repo.get("p1")["revision"],0)

    async def test_host_rejects_bad_grant_and_configured_secret(self):
        for candidate in ({**sample(),"status":"complete"}, {**sample(),"decisions":[self.settings.api_key]}):
            with self.assertRaises((ProjectError,MCPBoundaryError)):
                async with open_project_client(self.settings,"p1",save_grant=self.grant(candidate)):
                    self.fail("unexpected","not reached")
        self.assertFalse(any(x["id"]=="p1" for x in self.repo.list()))

    async def test_minimal_environment_and_cleanup(self):
        # Actual child refuses forbidden environment, so successful protocol
        # invocation while these are present in parent proves they did not leak.
        with patch.dict(os.environ,{"LEHMUS_API_KEY":self.settings.api_key,
                                   "OPENAI_API_KEY":"synthetic-not-child",
                                   "HTTPS_PROXY":"http://invalid.local",
                                   "PYTHONPATH":"/not/a/trusted/path",
                                   "PLANFORGE_TEST_SENTINEL":"not-child"}):
            async with open_project_client(self.settings,"p1") as client:
                scope = client.scope_path
                self.assertTrue(scope.exists())
                self.assertEqual(scope.stat().st_mode & 0o777,0o600)
                self.assertNotIn(self.settings.api_key,scope.read_text())
                self.assertEqual((await client.call("list_projects"))["data"],[])
            self.assertFalse(scope.exists())
            self.assertFalse(scope.parent.exists())

    async def test_host_blocks_credential_in_existing_record(self):
        # Legacy local data entered without a configured key must not reach agent.
        ProjectRepository(self.settings.db_path).create("p1",self.settings.api_key)
        async with open_project_client(self.settings,"p1") as client:
            self.fail(await client.call("get_project",{"project_id":"p1"}),"unsafe_project_data")
            self.fail(await client.call("list_projects"),"unsafe_project_data")

    async def test_server_enforces_scope_independent_of_host_adapter(self):
        self.repo.create("p1","One")
        async with open_project_client(self.settings,"p1",save_grant=self.grant()) as client:
            await client.list_tools()
            session = client._client.session
            raw = await session.call_tool("get_project",{"project_id":"other"})
            self.assertTrue(raw.is_error)
            self.fail(raw.structured_content,"project_scope_denied")
            raw = await session.call_tool("save_project_plan",{"project_id":"p1",
                "expected_revision":0,"plan":{**sample(),"decisions":["Different"]}})
            self.assertTrue(raw.is_error)
            self.fail(raw.structured_content,"write_not_authorized")
            raw = await session.call_tool("save_project_plan",{"project_id":"p1",
                "expected_revision":0,"plan":sample()})
            self.assertFalse(raw.is_error)
            self.assertEqual(raw.structured_content["data"]["revision"],1)

    async def test_reopened_grant_cannot_replay_same_run(self):
        self.repo.create("p1","One")
        args={"project_id":"p1","expected_revision":0,"plan":sample()}
        async with open_project_client(self.settings,"p1",save_grant=self.grant()) as client:
            self.assertTrue((await client.call("save_project_plan",args))["ok"])
        async with open_project_client(self.settings,"p1",save_grant=self.grant(expected_revision=1)) as client:
            self.fail(await client.call("save_project_plan",{**args,"expected_revision":1}),"run_conflict")
        self.assertEqual(self.repo.get("p1")["revision"],1)

    async def test_caller_exception_not_rewritten_and_scope_cleaned(self):
        with self.assertRaisesRegex(RuntimeError,"caller exception"):
            async with open_project_client(self.settings,"p1") as client:
                scope = client.scope_path
                raise RuntimeError("caller exception")
        self.assertFalse(scope.exists())

    async def test_untrusted_scope_file_and_missing_scope_rejected(self):
        from planforge.mcp_contract import build_scope, canonical
        from planforge.mcp_server import read_scope
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/"scope.json"
            p.write_text(canonical(build_scope(self.settings,"p1",None,None)),encoding="utf-8")
            p.chmod(0o644)
            with self.assertRaisesRegex(MCPBoundaryError,"invalid_scope"):
                read_scope(p)
            p.chmod(0o600)
            self.assertEqual(read_scope(p)["selected_project"],"p1")
            alias = p.parent/"alias.json"
            alias.symlink_to(p)
            with self.assertRaisesRegex(MCPBoundaryError,"invalid_scope"):
                read_scope(alias)
            with self.assertRaisesRegex(MCPBoundaryError,"invalid_scope"):
                read_scope(p.parent/"missing.json")

    async def test_host_invalid_paths_and_unobserved_evidence(self):
        candidate = sample()
        candidate["architecture"]["source_ids"] = [SOURCE["id"]]
        with self.assertRaises(ProjectError):
            async with open_project_client(self.settings,"p1",save_grant=self.grant(candidate,knowledge_sources=[SOURCE])):
                self.fail("unexpected","not reached")
        bad = replace(self.settings,db_path=self.settings.journal_db_path)
        with self.assertRaisesRegex(MCPBoundaryError,"invalid_database_path"):
            async with open_project_client(bad,"p1"):
                self.fail("unexpected","not reached")
        self.assertFalse(self.settings.journal_db_path.exists())
