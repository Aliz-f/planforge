"""Lifecycle tests: durable transitions, bounded control, native SDK traffic."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from planforge.config import Settings
from planforge.journal import JournalError, new_id
from planforge.journal_store import JournalStore
from planforge.orchestration import _result
from planforge.run_manager import ManagerError, RunManager, RunOptions
from test_orchestration import local_gateway
from test_schemas import sample


def failure():
    return _result("incomplete",10,"Cannot finish","Review scope")


def success():
    return _result("complete",10,"Passed","Review",candidate=sample(),
                   validation={"valid":True,"total_hours":8,"capacity_hours":10,"errors":[]})


class RunManagerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-key"}),
                                journal_db_path=Path(folder.name)/"execution.db")
        self.store = JournalStore.from_settings(self.settings)
        self.options = RunOptions(10)

    async def test_fifo_duplicate_queue_cap_and_queued_cancellation(self):
        settings = replace(self.settings,max_queued_runs=1)
        entered,release = asyncio.Event(),asyncio.Event()
        calls = []
        active = 0
        async def runner(request,*args,**kwargs):
            nonlocal active
            active += 1
            self.assertEqual(active,1)
            calls.append(request)
            try:
                if request=="first":
                    entered.set()
                    await release.wait()
                return failure()
            finally:
                active -= 1
        async with RunManager(settings,store=self.store,runner=runner) as manager:
            key = new_id()
            a = manager.start("first",self.options,key)
            self.assertEqual(manager.start("first",self.options,key),a)
            b = manager.start("private queued input",self.options,new_id())
            self.assertEqual(manager.status(b)["run"]["state"],"queued")
            self.assertIsNone(manager.status(b)["run"]["started_at"])
            self.assertNotIn("private queued input",json.dumps(self.store.export_run(b)))
            with self.assertRaises(ManagerError):
                manager.start("overflow",self.options,new_id())
            await asyncio.wait_for(entered.wait(),2)
            self.assertEqual(manager.status(a)["run"]["state"],"running")
            manager.cancel(b)
            self.assertEqual((await manager.wait(b)).run["state"],"cancelled")
            self.assertIsNone(self.store.get_run(b)["started_at"])
            c = manager.start("third",self.options,new_id())
            release.set()
            await manager.wait(a)
            await manager.wait(c)
            self.assertEqual(calls,["first","third"])
            self.assertEqual([e["payload"]["state"] for e in self.store.events(a)
                              if e["kind"]=="lifecycle"],["queued","running"])

    async def test_zero_queue_rejects_second_run(self):
        settings = replace(self.settings,max_queued_runs=0)
        async def runner(*args,**kwargs):
            await asyncio.sleep(10)
        async with RunManager(settings,store=self.store,runner=runner) as manager:
            a = manager.start("first",self.options,new_id())
            with self.assertRaises(ManagerError):
                manager.start("second",self.options,new_id())
            manager.cancel(a)
            self.assertEqual((await manager.wait(a)).run["state"],"cancelled")

    async def test_running_cancel_cannot_accept_late_result(self):
        entered = asyncio.Event()
        async def runner(*args,**kwargs):
            entered.set()
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                # A non-cooperative runner must not bypass the sticky cancel gate.
                return success()
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            rid = manager.start("Plan",self.options,new_id())
            await asyncio.wait_for(entered.wait(),2)
            waiter = asyncio.create_task(manager.wait(rid))
            await asyncio.sleep(0)
            waiter.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await waiter
            self.assertEqual(manager.status(rid)["run"]["state"],"running")
            self.assertEqual(manager.cancel(rid)["run"]["state"],"cancelling")
            self.assertEqual(manager.cancel(rid)["run"]["state"],"cancelling")
            observed = await manager.wait(rid)
            self.assertEqual(observed.run["state"],"cancelled")
            self.assertEqual(observed.result["status"],"error")
            self.assertEqual(observed.result["tasks"],[])
            data = self.store.export_run(rid)
            self.assertEqual(data["control"]["session_state"],"cancelled")
            self.assertEqual([e["payload"]["state"] for e in data["events"] if e["kind"]=="lifecycle"],
                             ["queued","running","cancelling"])
            self.assertFalse(any(a["validation_status"]=="accepted" for a in data["artifacts"]))

    async def test_explicit_retry_new_session_and_retained_idempotency(self):
        calls = []
        async def runner(request,*args,**kwargs):
            calls.append(request)
            return failure()
        key = new_id()
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            a = manager.start("first request",self.options,key)
            await manager.wait(a)
            retry_key = new_id()
            b = manager.retry(a,"fresh explicit request",self.options,retry_key)
            self.assertEqual(manager.retry(a,"same submission",self.options,retry_key),b)
            await manager.wait(b)
            old,new = self.store.get_run(a),self.store.get_run(b)
            self.assertNotEqual(new["session_id"],old["session_id"])
            self.assertEqual(new["parent_run_id"],a)
            self.assertEqual(new["attempt"],1)
            self.assertEqual(calls,["first request","fresh explicit request"])
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            self.assertEqual(manager.start("duplicate after restart",self.options,key),a)
            with self.assertRaises(ManagerError):
                await manager.wait(a)
            self.assertEqual(manager.recovered,[])
        self.assertEqual(len(calls),2)

    async def test_recovery_only_owned_managed_records_no_replay(self):
        unmanaged = self.store.create_run()
        waiting = self.store.create_run(submission_id=new_id(),settings_snapshot={"managed":True})
        self.store.transition_managed(waiting["run_id"],"running")
        self.store.finalize(waiting["run_id"],state="incomplete",outcome="incomplete",
                            session_state="waiting_for_input")
        running = self.store.create_run(submission_id=new_id())
        self.store.transition_managed(running["run_id"],"running")
        self.store.append_event(running["run_id"],kind="agent_start",span_id="observed-agent")
        self.store.transition_managed(running["run_id"],"cancelling")
        queued = self.store.create_run(submission_id=new_id())
        async def runner(*args,**kwargs):
            self.fail("Recovery must never call a model")
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            self.assertEqual(set(manager.recovered),{waiting["run_id"],running["run_id"],queued["run_id"]})
            for run in (running,queued):
                data = self.store.export_run(run["run_id"])
                self.assertEqual(data["run"]["state"],"interrupted")
                self.assertEqual(data["run"]["journal_status"],"partial")
                self.assertEqual(data["control"]["session_state"],"interrupted")
                self.assertIsNone(data["run"]["outcome"])
                self.assertFalse(any(e["kind"]=="agent_end" for e in data["events"]))
                self.assertEqual(data["events"][-1]["kind"],"run_end")
            old = self.store.managed_status(waiting["run_id"])
            self.assertEqual(old["run"]["state"],"incomplete")
            self.assertEqual(old["control"]["session_state"],"interrupted")
            self.assertEqual(self.store.get_run(unmanaged["run_id"])["state"],"running")

    async def test_workspace_lock_refuses_second_owner_without_recovery(self):
        entered = asyncio.Event()
        async def runner(*args,**kwargs):
            entered.set()
            await asyncio.sleep(10)
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            rid = manager.start("Plan",self.options,new_id())
            await asyncio.wait_for(entered.wait(),2)
            with self.assertRaises(ManagerError):
                async with RunManager(self.settings,store=self.store,runner=runner):
                    self.fail("second manager must not enter")
            proc = await asyncio.to_thread(subprocess.run,[sys.executable,"-c",
                "import sys; from planforge.run_manager import WorkspaceLease, ManagerError\n"
                "try: WorkspaceLease(sys.argv[1]).acquire()\n"
                "except ManagerError: sys.exit(0)\n"
                "sys.exit(1)",str(self.store.path)],capture_output=True,timeout=5)
            self.assertEqual(proc.returncode,0)
            self.assertEqual(self.store.get_run(rid)["state"],"running")
            manager.cancel(rid)
            await manager.wait(rid)

    async def test_journal_failure_prevents_provider_dispatch(self):
        async def runner(*args,**kwargs):
            self.fail("No unjournaled provider execution")
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            with patch.object(self.store,"transition_managed",side_effect=JournalError("fixed")):
                rid = manager.start("Plan",self.options,new_id())
                result = await manager.wait(rid)
            self.assertEqual(result.run["state"],"failed")
            self.assertEqual(result.run["journal_status"],"failed")
            self.assertEqual(result.result["status"],"error")
            with self.assertRaises(ManagerError):
                manager.start("another",self.options,new_id())

    async def test_managed_timeout_even_if_runner_suppresses_cancellation(self):
        settings = replace(self.settings,run_timeout_seconds=1)
        async def runner(*args,**kwargs):
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                return success()
        async with RunManager(settings,store=self.store,runner=runner) as manager:
            rid = manager.start("Plan",self.options,new_id())
            observed = await asyncio.wait_for(manager.wait(rid),3)
            self.assertEqual(observed.run["state"],"timed_out")
            self.assertEqual(observed.result["status"],"error")
            self.assertEqual(observed.result["tasks"],[])

    async def test_native_managed_complete_and_actual_transport_counts(self):
        with local_gateway("critic_fixed") as (gateway,_):
            settings = replace(self.settings,base_url=gateway.base_url)
            async with RunManager(settings,store=self.store) as manager:
                rid = manager.start("Plan",RunOptions(10,critic_enabled=True),new_id())
                observed = await manager.wait(rid)
            self.assertIsNone(gateway.failure)
            self.assertEqual(observed.result["status"],"complete",observed.result)
            data = self.store.export_run(rid)
            self.assertEqual(data["control"]["session_state"],"completed")
            metrics = data["run"]["summary"]["metrics"]
            self.assertEqual(metrics["transport_attempts"],gateway.wire_requests)
            self.assertEqual(metrics["session_usage"]["transport_attempts"],8)
            self.assertEqual(metrics["session_usage"]["charged_model_turns"],8)
            self.assertEqual(metrics["session_usage"]["charged_tool_calls"],4)
            self.assertEqual(data["run"]["settings_snapshot"]["session_limits"]["runs"],1)

    async def test_native_clarification_session_caps_and_answer_idempotency(self):
        with local_gateway("questions_always") as (gateway,_):
            settings = replace(self.settings,base_url=gateway.base_url)
            async with RunManager(settings,store=self.store) as manager:
                a = manager.start("Plan",RunOptions(10,interactive=True),new_id())
                first = await manager.wait(a)
                self.assertEqual(first.run["state"],"incomplete")
                self.assertEqual(manager.status(a)["control"]["session_state"],"waiting_for_input")
                with self.assertRaises(ManagerError):
                    manager.answer(a,["synthetic-key"],new_id())
                self.assertFalse(self.store.delete_run(a,confirm=True))
                key = new_id()
                b = manager.answer(a,["SQLite"],key)
                self.assertEqual(manager.answer(a,["duplicate"],key),b)
                self.assertEqual(manager.status(a)["control"]["session_state"],"continued")
                second = await manager.wait(b)
                self.assertEqual(second.run["state"],"incomplete")
                self.assertEqual(manager.status(b)["control"]["session_state"],"waiting_for_input")
                c = manager.answer(b,["Local only"],new_id())
                third = await manager.wait(c)
                self.assertEqual(third.run["state"],"incomplete")
                self.assertEqual(manager.status(c)["control"]["session_state"],"incomplete")
                with self.assertRaises(ManagerError):
                    manager.answer(c,["Extra"],new_id())
            self.assertIsNone(gateway.failure)
            self.assertEqual(gateway.wire_requests,3)
            rows = [self.store.get_run(rid) for rid in (a,b,c)]
            self.assertEqual(len({row["session_id"] for row in rows}),1)
            self.assertEqual(self.store.events(a,limit=2000)[-1]["payload"]["session_state"],"waiting_for_input")
            self.assertEqual(self.store.events(b,limit=2000)[-1]["payload"]["session_state"],"waiting_for_input")
            self.assertEqual([row["attempt"] for row in rows],[1,2,3])
            self.assertEqual([row["parent_run_id"] for row in rows],[None,a,b])
            caps = rows[-1]["settings_snapshot"]["session_limits"]
            self.assertEqual((caps["runs"],caps["tool_calls"],caps["model_turns"],caps["transport_attempts"],
                              caps["provider_retries"],caps["active_timeout_seconds"]),(3,48,120,126,6,540))
            self.assertEqual(rows[-1]["summary"]["metrics"]["session_usage"]["transport_attempts"],3)
            self.assertEqual(rows[-1]["summary"]["metrics"]["session_usage"]["charged_tool_calls"],0)
            self.assertEqual(rows[-1]["settings_snapshot"]["session_reserved"]["runs"],3)

    async def test_native_cancel_during_nested_architect_provider_attempt(self):
        entered,release = threading.Event(),threading.Event()
        with local_gateway("critic_fixed") as (gateway,_):
            gateway.expected_disconnect = True
            original = gateway.reply
            def hold(body):
                if gateway.wire_requests==2:
                    entered.set()
                    release.wait(5)
                return original(body)
            settings = replace(self.settings,base_url=gateway.base_url)
            with patch.object(gateway,"reply",side_effect=hold):
                try:
                    async with RunManager(settings,store=self.store) as manager:
                        rid = manager.start("Plan",RunOptions(10,critic_enabled=True),new_id())
                        self.assertTrue(await asyncio.to_thread(entered.wait,3))
                        self.assertEqual(manager.status(rid)["run"]["state"],"running")
                        manager.cancel(rid)
                        observed = await asyncio.wait_for(manager.wait(rid),3)
                        self.assertEqual(observed.run["state"],"cancelled")
                        self.assertEqual(observed.result["tasks"],[])
                finally:
                    release.set()
            # The remote loopback server can still be finishing the cancelled
            # request; no additional provider attempt may be dispatched.
            self.assertEqual(gateway.wire_requests,2)
            data = self.store.export_run(rid)
            self.assertFalse(any(a["kind"]=="plan_result" and a["validation_status"]=="accepted"
                                 for a in data["artifacts"]))
            starts = [e for e in data["events"] if e["kind"]=="provider_attempt"]
            ends = [e for e in data["events"] if e["kind"]=="provider_attempt_end"]
            self.assertEqual(len(starts),2)
            self.assertEqual({e["span_id"] for e in starts},{e["span_id"] for e in ends})
            self.assertTrue(any(e["actor"]=="SoftwareArchitect" and e["status"]=="cancelled" for e in ends))

    async def test_metadata_wait_closure_and_no_raw_request_in_controls(self):
        with local_gateway("questions_always") as (gateway,_):
            settings = replace(self.settings,base_url=gateway.base_url,journal_mode="metadata")
            async with RunManager(settings,store=self.store) as manager:
                with self.assertRaises(ManagerError):
                    manager.start("Plan",RunOptions(10,capture_mode="detailed"),new_id())
                rid = manager.start("private test request",RunOptions(10,interactive=True),new_id())
                await manager.wait(rid)
                self.assertEqual(manager.status(rid)["control"]["session_state"],"waiting_for_input")
            data = self.store.export_run(rid)
            self.assertEqual(data["control"]["session_state"],"incomplete")
            self.assertEqual(data["run"]["journal_status"],"metadata")
            self.assertNotIn("private test request",json.dumps(data))
            self.assertEqual(gateway.wire_requests,1)

    async def test_managed_store_illegal_transitions(self):
        a = self.store.create_run(submission_id=new_id())
        b = self.store.create_run(submission_id=new_id())
        with self.assertRaises(JournalError):
            self.store.finalize(a["run_id"],state="completed",outcome="complete")
        self.store.transition_managed(a["run_id"],"running")
        with self.assertRaises(JournalError):
            self.store.transition_managed(b["run_id"],"running")
        self.store.transition_managed(a["run_id"],"cancelling")
        row = self.store.finalize(a["run_id"],state="completed",outcome="complete")
        self.assertEqual(row["state"],"cancelled")
        self.assertIsNone(row["outcome"])
        with self.assertRaises(JournalError):
            self.store.transition_managed(a["run_id"],"running")

    async def test_cancel_capture_failure_still_finalizes_truthfully(self):
        entered = asyncio.Event()
        async def runner(*args,**kwargs):
            kwargs["run_context"].begin_agent("RequirementsEngineer",[])
            entered.set()
            await asyncio.sleep(10)
        async with RunManager(self.settings,store=self.store,runner=runner) as manager:
            rid = manager.start("Plan",self.options,new_id())
            await asyncio.wait_for(entered.wait(),2)
            original = self.store.append_event
            def fail_close(run_id,**kwargs):
                if kwargs["kind"]=="agent_end":
                    raise JournalError("fixed capture failure")
                return original(run_id,**kwargs)
            with patch.object(self.store,"append_event",side_effect=fail_close):
                manager.cancel(rid)
                observed = await manager.wait(rid)
            self.assertEqual(observed.run["state"],"cancelled")
            self.assertEqual(observed.run["journal_status"],"failed")
            self.assertTrue(self.store.events(rid,limit=2000)[-1]["payload"]["journal_failed"])
            with self.assertRaises(ManagerError):
                manager.start("Not safe",self.options,new_id())

    async def test_actual_process_exit_releases_lock_and_recovers_partial(self):
        code = ("import os,sys\nfrom planforge.run_manager import WorkspaceLease\n"
                "from planforge.journal_store import JournalStore\n"
                "from planforge.journal import new_id\n"
                "lease=WorkspaceLease(sys.argv[1]); lease.acquire()\n"
                "store=JournalStore(sys.argv[1]); row=store.create_run(submission_id=new_id())\n"
                "store.transition_managed(row['run_id'],'running')\n"
                "print(row['run_id'],flush=True)\nos._exit(0)\n")
        proc = await asyncio.to_thread(subprocess.run,[sys.executable,"-c",code,str(self.store.path)],
                                      capture_output=True,text=True,timeout=5)
        self.assertEqual(proc.returncode,0,proc.stderr)
        rid = proc.stdout.strip()
        async with RunManager(self.settings,store=self.store) as manager:
            self.assertEqual(manager.recovered,[rid])
            self.assertEqual(manager.status(rid)["run"]["state"],"interrupted")
            self.assertEqual(manager.status(rid)["run"]["journal_status"],"partial")
