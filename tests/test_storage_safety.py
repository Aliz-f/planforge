"""Pre-UI regression tests for shared lifecycle, storage and native boundaries."""
import asyncio
from contextlib import redirect_stdout, redirect_stderr
from dataclasses import replace
import io
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from planforge.cli import main
from planforge.config import Settings
from planforge.journal import JournalError, JournalLimitError, JournalPolicy, MIB
from planforge.journal_store import JournalStore
from planforge.mcp_contract import checked_response
from planforge.memory import ProjectRepository, ProjectError
from planforge.observed import run_observed_plan
from planforge.orchestration import _result
from test_schemas import sample


class StorageSafetyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.settings = replace(Settings.from_env({"LEHMUS_API_KEY":"synthetic-private-key"}),
            db_path=self.root/"project.db",journal_db_path=self.root/"journal.db")

    def cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with patch("planforge.cli.load_settings",return_value=self.settings), \
                redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def test_journal_configuration_rejects_redirects(self):
        data = self.root/"data"
        data.mkdir()
        (data/"actual.db").touch()
        (data/"alias.db").symlink_to(data/"actual.db")
        with patch("planforge.config.ROOT",self.root):
            with self.assertRaises(ValueError):
                Settings.from_env({"PLANFORGE_JOURNAL_DB_PATH":"data/alias.db"})

    def test_open_store_rejects_disappeared_or_replaced_file(self):
        store = JournalStore(self.settings.journal_db_path)
        path = store.path
        path.rename(self.root/"original.db")
        with self.assertRaises(JournalError):
            store.list_runs()
        self.assertFalse(path.exists())
        replacement = JournalStore(path)
        with self.assertRaises(JournalError):
            store.list_runs()
        self.assertEqual(replacement.list_runs(),[])

    def test_direct_journal_rejects_redirected_parent(self):
        real = self.root/"real"
        real.mkdir()
        alias = self.root/"alias"
        alias.symlink_to(real,target_is_directory=True)
        with self.assertRaises(JournalError):
            JournalStore(alias/"journal.db")
        self.assertFalse((real/"journal.db").exists())

    def test_linked_parent_not_purged_to_reserve_child(self):
        store = JournalStore(self.settings.journal_db_path,
            policy=JournalPolicy(max_bytes=MIB,run_bytes=MIB,max_payload_bytes=1024))
        parent = store.create_run()["run_id"]
        store.finalize(parent,state="completed",outcome="complete")
        with self.assertRaises(JournalLimitError):
            store.create_run(parent_run_id=parent)
        self.assertIsNotNone(store.get_run(parent))
        self.assertEqual(len(store.list_runs()),1)

    def test_active_child_protects_parent_from_purge_and_delete(self):
        store = JournalStore(self.settings.journal_db_path)
        parent = store.create_run()["run_id"]
        store.finalize(parent,state="completed",outcome="complete")
        child = store.create_run(parent_run_id=parent)["run_id"]
        with sqlite3.connect(store.path) as db:
            db.execute("UPDATE runs SET ended_at='2000-01-01T00:00:00+00:00' WHERE run_id=?",(parent,))
        self.assertFalse(store.delete_run(parent,confirm=True))
        self.assertEqual(store.purge_terminal(),0)
        self.assertIsNotNone(store.get_run(parent))
        store.finalize(child,state="completed",outcome="complete")
        self.assertIsNone(store.get_run(parent))

    def test_sensitive_identifiers_never_bypass_journal_redaction(self):
        store = JournalStore(self.settings.journal_db_path,secret=self.settings.api_key)
        for field in ("project_id","session_id","parent_run_id"):
            with self.subTest(field=field), self.assertRaises(JournalError):
                store.create_run(**{field:self.settings.api_key})
        self.assertEqual(store.list_runs(),[])
        rid = store.create_run()["run_id"]
        with self.assertRaises(JournalError):
            store.append_event(rid,kind="feedback",span_id=self.settings.api_key)
        self.assertEqual(store.events(rid),[])

    def test_project_read_commands_do_not_initialize_or_acquire_journal(self):
        with patch("planforge.cli.RunManager",side_effect=AssertionError("read must not acquire lease")):
            code, rows, err = self.cli(["--project-list"])
            self.assertEqual((code,rows),(0,[]),err)
            self.assertFalse(self.settings.db_path.exists())
            self.assertFalse(self.settings.journal_db_path.exists())
            record = ProjectRepository.from_settings(self.settings).create("p1","Selected")
            code, data, err = self.cli(["--project-show","p1","--revision","0"])
            self.assertEqual((code,data),(0,record),err)
            self.assertFalse(self.settings.journal_db_path.exists())

    def test_read_only_project_repository_denies_mutation(self):
        record = ProjectRepository.from_settings(self.settings).create("p1","Selected")
        reader = ProjectRepository.from_settings(self.settings,read_only=True)
        self.assertEqual(reader.get("p1"),record)
        with self.assertRaises(ProjectError):
            reader.create("p2","Not authorized")

    def test_project_create_honors_metadata_capture_option(self):
        code, result, err = self.cli(["--project-create","p1","--project-name",
            "Synthetic private project name","--journal-mode","metadata"])
        self.assertEqual(code,0,err)
        data = JournalStore.from_settings(self.settings).export_run(result["journal_run_id"])
        self.assertEqual(data["run"]["capture_mode"],"metadata")
        self.assertEqual(data["run"]["journal_status"],"metadata")
        self.assertNotIn("Synthetic private project name",json.dumps(data))

    def test_model_incomplete_notice_is_not_timeout(self):
        store = JournalStore.from_settings(self.settings)
        notice = _result("incomplete",10,"Execution deadline exceeded in the proposed deployment",
                         "Clarify the scope.")
        observed = asyncio.run(run_observed_plan("Plan",None,False,self.settings,
            capacity_hours=10,store=store,runner=AsyncMock(return_value=notice)))
        self.assertEqual(observed.run["state"],"incomplete")
        self.assertEqual(observed.run["outcome"],"incomplete")

    def test_mcp_rejects_invalid_record_values_and_wrong_revision(self):
        repo = ProjectRepository.from_settings(self.settings)
        repo.create("p1","Selected")
        candidate = sample()
        record = repo.save("p1",0,candidate,capacity_hours=10,run_id="1"*32)
        def response(data):
            return SimpleNamespace(structured_content={"ok":True,"data":data,"error_code":None},
                                   is_error=False)
        self.assertTrue(checked_response("get_project",response(record),"p1","")["ok"])
        for update in ({"revision":True},{"capacity_hours":-1},{"run_id":"invalid"},
                       {"requirements":[]},{"updated_at":"not-a-time"}):
            with self.subTest(update=update):
                bad = checked_response("get_project",response({**record,**update}),"p1","")
                self.assertEqual(bad["error_code"],"invalid_response")
        bad = checked_response("save_project_plan",response(record),"p1","",
            arguments={"project_id":"p1","expected_revision":1,"plan":candidate})
        self.assertEqual(bad["error_code"],"invalid_response")
