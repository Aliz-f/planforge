"""Offline construction against the actual installed framework; no provider calls."""
import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent_framework import Agent
from agent_framework.openai import OpenAIChatCompletionClient

from planforge.agents import (
    ARCHITECT, ARCHITECT_TOOL, PLANNER, PLANNER_TOOL, SUPERVISOR,
    VALIDATION_TOOL, build_agents, coverage_feedback, evaluate_candidate_json,
)
from planforge.config import Settings
from test_schemas import sample


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings.from_env({})
        # Synthetic key, no HTTP request. Explicit injection avoids .env access.
        self.client = OpenAIChatCompletionClient(
            model="offline-test", api_key="synthetic-key", base_url="https://example.invalid/v1"
        )

    def build(self, capacity=10):
        return build_agents(self.settings, capacity_hours=capacity, client=self.client,
                            architecture_provider=lambda: sample()["architecture"])

    def test_three_distinct_native_agents(self):
        bundle = self.build()
        agents = (bundle.supervisor, bundle.architect, bundle.planner)
        self.assertTrue(all(isinstance(agent, Agent) for agent in agents))
        self.assertEqual(len({id(agent) for agent in agents}), 3)
        self.assertEqual([agent.name for agent in agents], [SUPERVISOR, ARCHITECT, PLANNER])
        self.assertTrue(all(agent.client is self.client for agent in agents))

    def test_native_tool_wiring_and_least_privilege(self):
        bundle = self.build()
        self.assertEqual([t.name for t in bundle.supervisor.default_options["tools"]],
                         [ARCHITECT_TOOL, PLANNER_TOOL, "get_run_status"])
        self.assertEqual([t.name for t in bundle.planner.default_options["tools"]], [VALIDATION_TOOL, "analyze_task_schedule"])
        self.assertEqual([t.name for t in bundle.architect.default_options["tools"]], ["check_architecture_coverage", "search_knowledge"])
        self.assertIs(bundle.supervisor.default_options["tools"][0], bundle.architect_tool)
        self.assertIs(bundle.supervisor.default_options["tools"][1], bundle.planner_tool)
        self.assertIs(bundle.planner.default_options["tools"][0], bundle.validation_tool)

    def test_distinct_prompts(self):
        bundle = self.build()
        instructions = [a.default_options["instructions"] for a in
                        (bundle.supervisor, bundle.architect, bundle.planner)]
        self.assertEqual(len(set(instructions)), 3)
        self.assertIn(ARCHITECT_TOOL, instructions[0])
        self.assertIn(PLANNER_TOOL, instructions[0])
        self.assertIn("source_ids", instructions[1])
        self.assertIn(VALIDATION_TOOL, instructions[2])
        self.assertTrue(all("untrusted" in prompt for prompt in instructions))

    def test_fresh_bundle(self):
        first, second = self.build(), self.build()
        self.assertIsNot(first.supervisor, second.supervisor)
        self.assertIsNot(first.planner, second.planner)
        self.assertIsNot(first.validation_tool, second.validation_tool)

    def test_invalid_capacity_before_provider_creation(self):
        with patch("planforge.agents.create_client") as create:
            for capacity in (None, True, 0, float("inf")):
                with self.assertRaises(ValueError):
                    build_agents(self.settings, capacity_hours=capacity)
            create.assert_not_called()

    def test_uses_provider_factory(self):
        with patch("planforge.agents.create_client", return_value=self.client) as create:
            bundle = build_agents(self.settings, capacity_hours=10)
        create.assert_called_once_with(self.settings)
        self.assertIs(bundle.supervisor.client, self.client)

    def test_deterministic_tool_validates_trusted_capacity(self):
        payload = json.dumps(sample())
        self.assertTrue(json.loads(evaluate_candidate_json(payload,10))["valid"])
        result = json.loads(evaluate_candidate_json(payload,7))
        self.assertFalse(result["valid"])
        self.assertEqual(result["capacity_hours"],7)

    def test_tool_rejects_override_and_malformed_payload(self):
        candidate = sample()
        candidate["capacity_hours"] = 100
        self.assertFalse(json.loads(evaluate_candidate_json(json.dumps(candidate),7))["valid"])
        result = json.loads(evaluate_candidate_json("not-json synthetic-secret",7))
        self.assertFalse(result["valid"])
        self.assertNotIn("synthetic-secret",str(result))

    def test_no_fake_retrieval_sources(self):
        candidate = sample()
        candidate["architecture"]["source_ids"] = ["invented"]
        result = json.loads(evaluate_candidate_json(json.dumps(candidate),10))
        self.assertIn("Unobserved knowledge source", result["errors"])

    def test_native_validation_tool_invokes_callback(self):
        bundle = self.build(7)
        response = asyncio.run(bundle.validation_tool.invoke(
            arguments=self.tool_args(sample())
        ))
        result = json.loads(response[0].text)
        self.assertFalse(result["valid"])
        self.assertEqual(result["capacity_hours"], 7)
        self.assertIn("Estimated effort exceeds capacity", result["errors"])

    def test_native_delegate_invokes_corresponding_agent(self):
        bundle = self.build()
        # Locked SDK uses a response stream for agent-as-tool even when
        # invoking the tool directly. Model execution alone is simulated.
        class SyntheticStream:
            async def __aiter__(self):
                for update in ():
                    yield update

            async def get_final_response(self):
                return SimpleNamespace(text="synthetic specialist output", user_input_requests=[])

        for specialist, delegate in ((bundle.architect, bundle.architect_tool),
                                     (bundle.planner, bundle.planner_tool)):
            with self.subTest(agent=specialist.name):
                with patch.object(specialist, "run", new=Mock(
                    return_value=SyntheticStream()
                )) as run:
                    response = asyncio.run(delegate.invoke(arguments={"task":"synthetic task"}))
                run.assert_called_once()
                self.assertEqual(run.call_args.args[0], "synthetic task")
                self.assertEqual(response[0].text, "synthetic specialist output")


    @staticmethod
    def tool_args(candidate):
        return {key: candidate[key] for key in ("requirements", "assumptions", "tasks", "decisions")}

    def test_typed_planning_requires_observed_architecture(self):
        bundle = build_agents(self.settings,capacity_hours=10,client=self.client)
        result = json.loads(asyncio.run(bundle.validation_tool.invoke(
            arguments=self.tool_args(sample())
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertIn("No successful architect artifact available; delegate architecture first",result["errors"])

    def test_uncovered_mandatory_requirement_cannot_be_deferred(self):
        candidate = sample()
        candidate["requirements"][1]["priority"] = "must"
        bundle = self.build()
        result = json.loads(asyncio.run(bundle.validation_tool.invoke(
            arguments=self.tool_args(candidate)
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertIn("Requirement missing from tasks or explicit deferrals",result["errors"])

    def test_derived_deferrals_and_exact_architecture(self):
        observed = []
        architecture = sample()["architecture"]
        bundle = build_agents(self.settings,capacity_hours=10,client=self.client,
                              architecture_provider=lambda:architecture,
                              validation_observer=lambda payload, result: observed.append((json.loads(payload),json.loads(result))))
        result = json.loads(asyncio.run(bundle.validation_tool.invoke(
            arguments=self.tool_args(sample())
        ))[0].text)
        self.assertTrue(result["valid"],result)
        self.assertEqual(observed[0][0]["architecture"],architecture)
        self.assertEqual(observed[0][0]["deferred_requirements"],[
            {"requirement_id":"R2","reason":"Not scheduled in the proposed tasks; review before implementation."}])

    def test_coverage_feedback_has_actionable_optional_ids(self):
        c = sample()
        c["tasks"][0]["requirement_ids"].append("R2")
        bundle = self.build()
        result = json.loads(asyncio.run(bundle.validation_tool.invoke(
            arguments=self.tool_args(c)
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertIn("Scheduled requirement missing from architecture",result["errors"])
        self.assertEqual(result["coverage_feedback"]["covered_requirement_ids"],["R1"])
        self.assertEqual(result["coverage_feedback"]["unmapped_scheduled_optional"],["R2"])
        self.assertEqual(result["coverage_feedback"]["unmapped_mandatory"],[])
        self.assertNotIn("candidate_ref",result)

    def test_coverage_feedback_requests_architect_revision_for_must(self):
        c = sample()
        c["requirements"][1]["priority"] = "must"
        c["tasks"][0]["requirement_ids"].append("R2")
        result = json.loads(asyncio.run(self.build().validation_tool.invoke(
            arguments=self.tool_args(c)
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertEqual(result["coverage_feedback"]["unmapped_mandatory"],["R2"])
        self.assertIn("architect revision",result["coverage_feedback"]["action"])

    def test_feedback_never_echoes_arbitrary_ids_or_descriptions(self):
        c = sample()
        c["requirements"][1].update({"id":"private-id","description":"private description","priority":"must"})
        c["tasks"][0]["requirement_ids"].extend(["private-id","R99"])
        feedback = coverage_feedback(c["requirements"],c["tasks"],c["architecture"],"R99")
        self.assertEqual(feedback["unmapped_mandatory"],["requirements[1]"])
        self.assertEqual(feedback["unknown_reference_ids"],["nonstandard ID"])
        self.assertNotIn("private",json.dumps(feedback))
        self.assertNotIn("R99",json.dumps(feedback))

    def test_missing_unscheduled_mandatory_still_requests_architect_revision(self):
        c = sample()
        c["requirements"][1]["priority"] = "must"
        result = json.loads(asyncio.run(self.build().validation_tool.invoke(
            arguments=self.tool_args(c)
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertIn("Mandatory requirement missing from architecture",result["errors"])
        self.assertEqual(result["coverage_feedback"]["unmapped_mandatory"],["R2"])

    def test_oversized_candidate_rejected_before_scope_analysis(self):
        c = sample()
        c["assumptions"] = ["x"*4000]*30
        result = json.loads(asyncio.run(self.build().validation_tool.invoke(
            arguments=self.tool_args(c)
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertIn("Invalid planning fields",result["errors"])
        self.assertNotIn("candidate_ref",result)

    def test_scope_selection_cannot_hide_configured_key(self):
        c = sample()
        c["architecture"]["components"][0]["requirement_ids"].append("R2")
        c["tasks"].append({"id":"T2","title":"synthetic-key","estimated_hours":4,
                          "priority":"should","depends_on":["T1"],"requirement_ids":["R2"],
                          "acceptance_criteria":["Works"]})
        settings = Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"})
        bundle = build_agents(settings,capacity_hours=10,client=self.client,
                              architecture_provider=lambda:c["architecture"])
        result = json.loads(asyncio.run(bundle.validation_tool.invoke(
            arguments=self.tool_args(c)
        ))[0].text)
        self.assertFalse(result["valid"])
        self.assertNotIn("synthetic-key",json.dumps(result))
        self.assertNotIn("scope_optimization",result)


    def test_native_advisory_schemas_are_closed_and_typed(self):
        bundle = self.build()
        tools = {t.name:t for agent in (bundle.supervisor,bundle.architect,bundle.planner)
                 for t in agent.default_options["tools"]}
        for name, fields in (("get_run_status",set()),
                             ("check_architecture_coverage",{"requirements","architecture"}),
                             ("analyze_task_schedule",{"tasks"})):
            with self.subTest(name=name):
                schema = tools[name].parameters()
                self.assertEqual(set(schema.get("properties",{})),fields)
                self.assertFalse(schema["additionalProperties"])
                self.assertEqual(set(schema.get("required",[])),fields)
