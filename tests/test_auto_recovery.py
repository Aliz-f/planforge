"""Offline recovery acceptance: real SDK, controlled loopback HTTP, no live provider."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from planforge.config import Settings
from planforge.journal import new_id
from planforge.journal_store import JournalStore
from planforge.run_manager import ManagerError, RunManager, RunOptions
from test_orchestration import local_gateway


class AutomaticRecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                                journal_db_path=Path(folder.name)/"execution.db",
                                auto_retry_run=True, max_queued_runs=0)
        self.store = JournalStore.from_settings(self.settings)

    async def execute(self, gateway, **overrides):
        settings = replace(self.settings, base_url=gateway.base_url, **overrides)
        async with RunManager(settings, store=self.store) as manager:
            key = new_id()
            options = RunOptions(10, critic_enabled=True)
            first = manager.start("Plan a task manager", options, key)
            result = await manager.wait(first)
            self.assertEqual(manager.start("Plan a task manager", options, key), first)
        self.assertIsNone(gateway.failure)
        return first, result

    async def test_transient_exhaustion_then_native_success(self):
        with local_gateway("critic_fixed") as (gateway, _):
            gateway.faults = {1:(503,{},{}), 2:(503,{},{})}
            first, final = await self.execute(gateway)
            self.assertEqual(gateway.wire_requests, 10)
        child = final.run["run_id"]
        self.assertNotEqual(first, child)
        self.assertEqual(final.result["status"], "complete", final.result)
        old, new = self.store.export_run(first), self.store.export_run(child)
        self.assertEqual(old["run"]["state"], "failed")
        self.assertEqual(old["control"]["session_state"], "recovery_continued")
        self.assertEqual(new["run"]["parent_run_id"], first)
        self.assertEqual(new["run"]["session_id"], old["run"]["session_id"])
        self.assertEqual(new["run"]["attempt"], 2)
        snapshot = new["run"]["settings_snapshot"]
        self.assertEqual(snapshot["automatic_retries_used"], 1)
        self.assertEqual(snapshot["recovery_code"], "transient_provider_exhausted")
        self.assertEqual(snapshot["session_limits"]["runs"], 2)
        self.assertEqual(snapshot["session_limits"]["model_turns"], 80)
        self.assertEqual(snapshot["session_limits"]["transport_attempts"], 84)
        self.assertEqual(snapshot["session_limits"]["tool_calls"], 32)
        metrics = new["run"]["summary"]["metrics"]
        self.assertEqual(metrics["session_usage"]["transport_attempts"], 10)
        self.assertEqual(metrics["session_usage"]["transport_retries"], 1)
        self.assertEqual(metrics["session_usage"]["charged_model_turns"], 9)
        self.assertEqual(metrics["tool_accepted"], 4)
        self.assertTrue(any(e["kind"] == "feedback" and
                            e["payload"].get("stage") == "automatic_workflow_recovery"
                            for e in new["events"]))

    async def test_permanent_and_retry_after_fail_closed(self):
        for fault in ((401,{},{}), (429,{},{"error":{"code":"insufficient_quota"}}),
                      (503,{"x-should-retry":"false"},{}),
                      (429,{"Retry-After":"9999"},{})):
            with self.subTest(fault=fault), local_gateway("critic_fixed") as (gateway, _):
                gateway.faults = {1:fault}
                first, final = await self.execute(gateway)
                self.assertEqual(gateway.wire_requests, 1)
                self.assertEqual(first, final.run["run_id"])
                self.assertEqual(final.result["status"], "error")

    async def test_disabled_and_zero_limit(self):
        for overrides in ({"auto_retry_run":False}, {"max_run_retries":0}):
            with self.subTest(overrides=overrides), local_gateway("critic_fixed") as (gateway, _):
                gateway.faults = {1:(503,{},{}), 2:(503,{},{})}
                first, final = await self.execute(gateway, **overrides)
                self.assertEqual(first, final.run["run_id"])
                self.assertEqual(gateway.wire_requests, 2)

    async def test_malformed_supervisor_only_one_retry(self):
        with local_gateway("malformed") as (gateway, _):
            first, final = await self.execute(gateway)
            self.assertEqual(gateway.wire_requests, 2)
        self.assertEqual(final.result["status"], "incomplete")
        self.assertEqual(final.run["parent_run_id"], first)
        self.assertEqual(final.run["attempt"], 2)
        self.assertEqual(final.run["settings_snapshot"]["recovery_code"], "invalid_supervisor_json")

    async def test_generic_notice_not_retried(self):
        with local_gateway("notice") as (gateway, _):
            first, final = await self.execute(gateway)
            self.assertEqual(first, final.run["run_id"])
            self.assertEqual(gateway.wire_requests, 1)

    async def test_interactive_history_and_round_limit_survive_recovery(self):
        with local_gateway("questions_always") as (gateway, _):
            # One initial question, then exhaust transport on the answered turn.
            gateway.faults = {2:(503,{},{}), 3:(503,{},{})}
            settings = replace(self.settings, base_url=gateway.base_url)
            async with RunManager(settings, store=self.store) as manager:
                first = manager.start("Plan", RunOptions(10, interactive=True), new_id())
                await manager.wait(first)
                second = manager.answer(first, ["SQLite"], new_id())
                recovered = await manager.wait(second)
                child = recovered.run["run_id"]
                self.assertNotEqual(second, child)
                self.assertEqual(manager.status(child)["control"]["session_state"], "waiting_for_input")
                self.assertIn("SQLite", str(gateway.supervisor_messages[-1]))
                last = manager.answer(child, ["Local only"], new_id())
                await manager.wait(last)
                self.assertEqual(manager.status(last)["control"]["session_state"], "incomplete")
                with self.assertRaises(ManagerError):
                    manager.answer(last, ["Extra"], new_id())
            self.assertEqual(gateway.wire_requests, 5)
            self.assertIsNone(gateway.failure)
        self.assertEqual(self.store.get_run(last)["attempt"], 4)
        self.assertEqual(self.store.get_run(last)["settings_snapshot"]["session_limits"]["answered_rounds"], 2)

    async def test_cancel_through_original_id(self):
        with local_gateway("critic_fixed") as (gateway, _):
            gateway.faults = {1:(503,{},{}), 2:(503,{},{})}
            settings = replace(self.settings, base_url=gateway.base_url)
            async with RunManager(settings, store=self.store) as manager:
                first = manager.start("Plan", RunOptions(10, critic_enabled=True), new_id())
                # Observe the atomic predecessor transition on the owner loop.
                async with asyncio.timeout(5):
                    while manager.status(first)["control"]["session_state"] != "recovery_continued":
                        await asyncio.sleep(0)
                manager.cancel(first)
                final = await manager.wait(first)
                self.assertEqual(final.run["state"], "cancelled")
                self.assertEqual(final.run["parent_run_id"], first)
                self.assertEqual(final.result["tasks"], [])
