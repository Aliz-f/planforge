"""Read-only continuation through native SDK, loopback provider and actual MCP."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from planforge.config import Settings
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository
from planforge.observed import run_observed_plan
from test_orchestration import local_gateway
from test_schemas import sample


class ProjectRunTests(unittest.TestCase):
    def invoke(self, *, calls=(("get_project",{}),), selected="p1",
               changed=None, max_tool_calls=None):
        with tempfile.TemporaryDirectory() as folder, local_gateway("fixed_selection") as (gateway,client):
            settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                db_path=Path(folder)/"project.db",journal_db_path=Path(folder)/"execution.db")
            if max_tool_calls is not None:
                settings = replace(settings,max_tool_calls=max_tool_calls)
            repo = ProjectRepository.from_settings(settings)
            repo.create("p1","Selected")
            repo.create("other","Private other project")
            source = {"id":"database-sqlite-usage","text":"Historical private evidence marker",
                      "source":"https://www.sqlite.org/whentouse.html","score":.4}
            baseline = sample()
            baseline["architecture"]["source_ids"] = [source["id"]]
            prior = repo.save("p1",0,baseline,capacity_hours=10,run_id="1"*32,
                known_source_ids=frozenset({source["id"]}),knowledge_sources=[source])
            gateway.memory_calls = list(calls)
            if changed is not None:
                changed(gateway.candidate)
            store = JournalStore.from_settings(settings)
            with patch("planforge.agents.create_client",return_value=client):
                observed = asyncio.run(run_observed_plan("Continue the existing project",selected,False,
                    settings,capacity_hours=10,store=store))
            data = store.export_run(observed.run["run_id"])
            self.assertIsNone(gateway.failure)
            self.assertEqual(repo.get("p1"),prior)
            self.assertEqual(repo.get("other")["revision"],0)
            return observed.result,data,gateway

    def test_selected_project_requires_actual_native_get_and_records_protocol(self):
        result,data,gateway = self.invoke()
        self.assertEqual(result["status"],"complete",result)
        self.assertEqual(result["project_id"],"p1")
        self.assertEqual(result["base_revision"],1)
        self.assertEqual(result["architecture"]["source_ids"],[])
        self.assertNotIn("knowledge_sources",result)
        self.assertNotIn("Historical private evidence marker",json.dumps(gateway.supervisor_messages))
        starts = [e["tool_name"] for e in result["trace"] if e["event"]=="tool_start"]
        self.assertEqual(starts,["get_project","consult_architect","consult_planner","check_candidate"])
        self.assertTrue(any(e["kind"]=="feedback" and e["payload"].get("stage")=="mcp_protocol"
            and e["payload"].get("arguments")=={"project_id":"p1"} for e in data["events"]))
        self.assertTrue(any(e["kind"]=="tool_end" and e["payload"].get("tool_name")=="get_project"
            and e["status"]=="ok" for e in data["events"]))
        self.assertEqual(data["run"]["project_id"],"p1")

    def test_no_read_cannot_delegate_or_complete(self):
        result,_,gateway = self.invoke(calls=())
        self.assertNotEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["architect"],0)
        self.assertEqual(gateway.requests["planner"],0)

    def test_missing_project_cannot_fallback_to_fresh_plan(self):
        result,_,gateway = self.invoke(selected="missing")
        self.assertNotEqual(result["status"],"complete",result)
        self.assertEqual(gateway.requests["architect"],0)
        self.assertEqual(gateway.requests["planner"],0)

    def test_continuation_rejects_changed_prior_requirements_and_decisions(self):
        for changed in (lambda c:c["requirements"][0].update(description="Different requirement"),
                        lambda c:c["decisions"].clear()):
            with self.subTest(changed=changed):
                result,_,_ = self.invoke(changed=changed)
                self.assertNotEqual(result["status"],"complete",result)
                self.assertTrue(any("prior" in e.lower() for e in result["validation"]["errors"]),result)

    def test_memory_read_is_charged_to_aggregate_budget(self):
        result,_,_ = self.invoke(max_tool_calls=3)
        self.assertNotEqual(result["status"],"complete",result)

    def test_historical_source_not_fresh_observed_evidence(self):
        result,_,_ = self.invoke(changed=lambda c:c["architecture"].update(
            source_ids=["database-sqlite-usage"]))
        self.assertNotEqual(result["status"],"complete",result)
