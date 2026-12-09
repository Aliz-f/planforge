"""Durable journal and ingestion-safety tests; no model, VPN or credentials."""
import json
import sqlite3
import stat
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from planforge.journal import JournalError, JournalLimitError, JournalPolicy, MIB, Redactor
from planforge.journal_store import JournalStore


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "execution.sqlite3"
        self.secret = "synthetic/private+key"
        self.store = JournalStore(self.path, secret=self.secret)

    def test_roundtrip_reopen_and_ordered_cursor(self):
        run = self.store.create_run(session_id="session-1", project_id="project-A",
                                    settings_snapshot={"model":"demo","api_key":self.secret})
        rid = run["run_id"]
        self.store.append_event(rid, kind="agent_start", actor="SoftwareArchitect", span_id="a1")
        self.store.append_event(rid, kind="model_request", actor="SoftwareArchitect",
                                span_id="m1", parent_span_id="a1", payload={"text":"design"})
        artifact = self.store.put_artifact(rid, kind="architecture", validation_status="rejected",
                                           payload={"pattern":"draft"}, parent_span_id="a1")
        final = self.store.finalize(rid, state="incomplete", outcome="incomplete", summary={"calls":1})
        reopened = JournalStore(self.path, secret=self.secret)
        self.assertEqual(reopened.get_run(rid),final)
        self.assertEqual([e["seq"] for e in reopened.events(rid,after_seq=1,limit=2)],[2,3])
        self.assertEqual(reopened.get_artifact(rid,artifact["artifact_id"]),artifact)
        self.assertEqual([e["seq"] for e in reopened.export_run(rid)["events"]],[1,2,3,4])
        self.assertEqual(reopened.list_runs(project_id="other"),[])
        self.assertEqual(reopened.list_runs(session_id="session-1")[0]["run_id"],rid)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode),0o600)
        self.assertNotIn(self.secret,json.dumps(reopened.export_run(rid)))

    def test_redact_at_ingestion_including_json_strings_and_references(self):
        rid = self.store.create_run()["run_id"]
        ref = "CAND-" + "a"*24
        payload = {"visible":f"key {self.secret}; Bearer token-123; {ref}",
                   "message":json.dumps({"password":"other-secret","candidate_ref":ref,
                                         "reasoning_content":"private-thought","text":"safe"}),
                   "headers":{"Authorization":"header-secret"},
                   "text":"<think>private-hidden</think>answer",
                   "unknown":object()}
        event = self.store.append_event(rid,kind="tool_result",payload=payload)
        result = json.dumps(self.store.export_run(rid))
        for bad in (self.secret,"other-secret","private-thought","header-secret","private-hidden",
                    "token-123",ref):
            self.assertNotIn(bad,result)
            self.assertNotIn(bad.encode(),self.path.read_bytes())
        self.assertRegex(result,r"candidate-[0-9a-f]{24}")
        self.assertIn("answer",result)
        self.assertGreater(event["redactions"],0)
        self.assertGreater(event["omissions"],0)

    def test_escaped_secret_and_payload_bound(self):
        secret = "a\"b/c"
        redactor = Redactor(secret)
        out = redactor.clean({"message":"a%22b%2Fc and a\\\"b/c","huge":"X"*3000},max_bytes=512)
        self.assertNotIn("a%22b%2Fc",json.dumps(out.value))
        self.assertNotIn(secret,json.dumps(out.value))
        self.assertGreater(out.omissions,0)
        self.assertLessEqual(len(json.dumps(out.value)),512)

    def test_metadata_mode_omits_artifacts_and_messages(self):
        rid = self.store.create_run(capture_mode="metadata")["run_id"]
        self.store.append_event(rid,kind="request",payload={"text":"private-request"})
        self.store.put_artifact(rid,kind="candidate",validation_status="draft",
                                payload={"task":"private-task"})
        result = self.store.finalize(rid,state="incomplete",outcome="incomplete",
                                     summary={"reason":"private-reason"})
        data = json.dumps(self.store.export_run(rid))
        self.assertNotIn("private-",data)
        self.assertEqual(result["journal_status"],"metadata")
        self.assertIn("metadata_only",data)

    def test_terminal_idempotence_and_no_post_terminal_append(self):
        rid = self.store.create_run()["run_id"]
        final = self.store.finalize(rid,state="completed",outcome="complete")
        self.assertEqual(self.store.finalize(rid,state="failed",outcome="error"),final)
        with self.assertRaises(JournalError):
            self.store.append_event(rid,kind="request")
        self.assertEqual(len(self.store.events(rid)),1)

    def test_concurrent_writers_and_reader(self):
        rid = self.store.create_run()["run_id"]
        other = JournalStore(self.path,secret=self.secret)
        def write(i):
            target = self.store if i%2 else other
            return target.append_event(rid,kind="model_response",payload={"index":i})["seq"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            seqs = list(pool.map(write,range(40)))
        self.assertEqual(sorted(seqs),list(range(1,41)))
        self.assertEqual([e["seq"] for e in other.events(rid)],list(range(1,41)))

    def test_limits_reserve_terminal_and_reject_new_run(self):
        policy = JournalPolicy(max_bytes=MIB,run_bytes=MIB,max_events=3,max_payload_bytes=1024)
        store = JournalStore(Path(self.tmp.name)/"small.db",policy=policy)
        rid = store.create_run()["run_id"]
        with self.assertRaises(JournalLimitError):
            store.create_run()
        store.append_event(rid,kind="request")
        store.append_event(rid,kind="feedback")
        with self.assertRaises(JournalLimitError):
            store.append_event(rid,kind="feedback")
        final = store.finalize(rid,state="failed",outcome="error",journal_failed=True)
        self.assertEqual(final["journal_status"],"failed")
        self.assertEqual(store.events(rid)[-1]["kind"],"run_end")
        self.assertLessEqual(store.health()["charged_bytes"],MIB)

    def test_retention_and_delete_protect_active(self):
        policy = JournalPolicy(max_runs=1)
        store = JournalStore(Path(self.tmp.name)/"retention.db",policy=policy)
        active = store.create_run()["run_id"]
        first = store.create_run()["run_id"]
        store.finalize(first,state="incomplete")
        second = store.create_run()["run_id"]
        store.finalize(second,state="completed")
        self.assertIsNone(store.get_run(first))
        self.assertIsNotNone(store.get_run(active))
        with self.assertRaises(JournalError):
            store.delete_run(second)
        self.assertFalse(store.delete_run(active,confirm=True))
        self.assertTrue(store.delete_run(second,confirm=True))
        with self.assertRaises(JournalError):
            store.compact(confirm=True)

    def test_age_retention_and_cascade(self):
        rid = self.store.create_run()["run_id"]
        artifact = self.store.put_artifact(rid,kind="review",validation_status="rejected",
                                           payload={"verdict":"revise"})
        self.store.finalize(rid,state="incomplete")
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE runs SET ended_at='2000-01-01T00:00:00+00:00' WHERE run_id=?",(rid,))
        self.assertEqual(self.store.purge_terminal(),1)
        self.assertEqual(self.store.events(rid),[])
        self.assertIsNone(self.store.get_artifact(rid,artifact["artifact_id"]))

    def test_invalid_metadata_duplicate_artifact_and_db_schema(self):
        rid = self.store.create_run()["run_id"]
        for kwargs in ({"kind":"untrusted"},{"kind":"request","actor":"fake"},
                       {"kind":"request","span_id":"../path"},{"kind":"request","elapsed_ms":-1}):
            with self.subTest(kwargs=kwargs),self.assertRaises(JournalError):
                self.store.append_event(rid,**kwargs)
        self.store.put_artifact(rid,kind="candidate",validation_status="draft",payload={},artifact_id="a1")
        with self.assertRaises(JournalError):
            self.store.put_artifact(rid,kind="candidate",validation_status="draft",payload={},artifact_id="a1")
        self.assertEqual(len(self.store.events(rid)),1)
        other = Path(self.tmp.name)/"other.db"
        with sqlite3.connect(other) as db:
            db.execute("CREATE TABLE projects(id TEXT)")
        with self.assertRaises(JournalError):
            JournalStore(other)
        with sqlite3.connect(other) as db:
            self.assertIsNotNone(db.execute("SELECT name FROM sqlite_master WHERE name='projects'").fetchone())

    def test_candidate_alias_stable_across_connections(self):
        rid = self.store.create_run()["run_id"]
        other = JournalStore(self.path,secret=self.secret)
        ref = "CAND-" + "b"*24
        a = self.store.append_event(rid,kind="tool_result",payload={"candidate_ref":ref})
        b = other.append_event(rid,kind="tool_result",payload={"candidate_ref":ref})
        self.assertEqual(a["payload"],b["payload"])
        self.assertNotIn(ref,json.dumps(a))
