"""P03-01: independent SQLite project memory, no model or network."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import copy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

from planforge.config import Settings
from planforge.journal_store import JournalStore
from planforge.journal import JournalError
from planforge.memory import ProjectRepository, ProjectError, APPLICATION_ID, VERSION
from test_schemas import sample

RUN1 = "1"*32
RUN2 = "2"*32
RUN3 = "3"*32
SOURCE = {"id":"database-sqlite-usage","text":"SQLite local storage",
          "source":"https://www.sqlite.org/whentouse.html","score":0.4}


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root/"project.db"
        self.repo = ProjectRepository(self.path)

    def error(self, code, operation, *args, **kwargs):
        with self.assertRaises(ProjectError) as caught:
            operation(*args, **kwargs)
        self.assertEqual(caught.exception.code,code)
        self.assertEqual(str(caught.exception),code)

    def save(self, project="p1", revision=0, candidate=None, **kwargs):
        opts = {"capacity_hours":10,"run_id":RUN1}
        opts.update(kwargs)
        return self.repo.save(project,revision,sample() if candidate is None else candidate,**opts)

    def test_create_and_empty_record(self):
        result = self.repo.create("p1","Task manager")
        self.assertEqual(result["id"],"p1")
        self.assertEqual(result["revision"],0)
        self.assertIsNone(result["architecture"])
        self.assertIsNone(result["capacity_hours"])
        self.assertIsNone(result["run_id"])
        for key in ("requirements","assumptions","tasks","deferred_requirements","decisions","knowledge_sources"):
            self.assertEqual(result[key],[])
        self.assertEqual(result,self.repo.get("p1"))
        self.assertEqual(result,self.repo.get_revision("p1",0))

    def test_save_restart_and_immutable_history(self):
        empty = self.repo.create("p1","Task manager")
        candidate = sample()
        first = self.save(candidate=candidate,capacity_hours=10.25)
        candidate["decisions"].append("Changed later")
        second = self.save(revision=1,candidate=candidate,capacity_hours=12,run_id=RUN2)
        reopened = ProjectRepository(self.path)
        self.assertEqual(reopened.get("p1"),second)
        self.assertEqual(reopened.get_revision("p1",0),empty)
        self.assertEqual(reopened.get_revision("p1",1),first)
        self.assertEqual(first["capacity_hours"],10.25)
        self.assertEqual(first["run_id"],RUN1)
        self.assertEqual(second["revision"],2)
        self.assertEqual(second["run_id"],RUN2)
        self.assertNotIn("Changed later",first["decisions"])
        self.assertEqual(reopened.list()[0]["revision"],2)
        self.assertEqual(set(second),{"id","name","revision","requirements","assumptions","architecture",
            "tasks","deferred_requirements","decisions","capacity_hours","updated_at","knowledge_sources","run_id"})

    def test_pagination_case_sensitive_and_isolation(self):
        for ident in ("b","a","A","c"):
            self.repo.create(ident,ident)
        self.save(project="a")
        self.assertEqual([x["id"] for x in self.repo.list(limit=2)],["A","a"])
        self.assertEqual([x["id"] for x in self.repo.list(limit=2,after_id="a")],["b","c"])
        self.assertEqual(self.repo.list(after_id="z"),[])
        self.assertEqual(self.repo.get("A")["revision"],0)
        self.assertEqual(self.repo.get("a")["revision"],1)
        self.error("not_found",self.repo.get_revision,"b",1)

    def test_duplicate_missing_invalid(self):
        self.repo.create("p1","Name")
        self.error("project_exists",self.repo.create,"p1","Different")
        self.error("not_found",self.repo.get,"absent")
        self.error("not_found",self.save,project="absent")
        for ident in ("","../p","' OR 1=1 --","x"*65,True,None):
            self.error("invalid_project_id",self.repo.get,ident)
        for name in (""," ","x"*201,"newline\nname",None):
            self.error("invalid_project_name",self.repo.create,"p2",name)
        for rev in (-1,True,2**63,"0"):
            self.error("invalid_revision",self.save,revision=rev)
        for limit in (0,101,True):
            self.error("invalid_limit",self.repo.list,limit=limit)
        self.assertEqual(self.repo.get("p1")["name"],"Name")

    def test_sql_literals_in_names_and_plan(self):
        name = "Robert'); DROP TABLE projects;--"
        self.repo.create("p1",name)
        c = sample()
        c["decisions"] = ["SELECT * FROM projects;"]
        self.assertEqual(self.save(candidate=c)["decisions"],c["decisions"])
        self.assertEqual(self.repo.get("p1")["name"],name)

    def test_stale_and_replayed_runs(self):
        self.repo.create("p1","One")
        self.repo.create("p2","Two")
        first = self.save()
        self.error("revision_conflict",self.save,revision=0,run_id=RUN2)
        self.error("run_conflict",self.save,revision=1)
        self.error("run_conflict",self.save,project="p2")
        self.assertEqual(self.repo.get("p1"),first)
        self.assertEqual(self.repo.get("p2")["revision"],0)

    def test_concurrent_writers_only_one_wins(self):
        self.repo.create("p1","One")
        repositories = [ProjectRepository(self.path) for _ in range(2)]
        barrier = Barrier(2)
        def write(i):
            barrier.wait(timeout=5)
            try:
                return repositories[i].save("p1",0,sample(),capacity_hours=10,
                                             run_id=(RUN1,RUN2)[i])["revision"]
            except ProjectError as exc:
                return exc.code
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(write,range(2)))
        self.assertCountEqual(outcomes,[1,"revision_conflict"])
        self.assertEqual(self.repo.get("p1")["revision"],1)
        self.error("not_found",self.repo.get_revision,"p1",2)

    def test_invalid_candidate_capacity_and_extra_fields(self):
        self.repo.create("p1","One")
        for cap in (None,True,0,7,float("nan"),float("inf"),10**1000):
            self.error("invalid_plan",self.save,capacity_hours=cap)
        for key in ("status","trace","markdown","project_id","validation"):
            c = sample()
            c[key] = "forged"
            self.error("invalid_plan",self.save,candidate=c)
        c = sample()
        c["tasks"][0]["depends_on"] = ["T1"]
        self.error("invalid_plan",self.save,candidate=c)
        c = sample()
        c["requirements"][1]["priority"] = "must"
        self.error("invalid_plan",self.save,candidate=c)
        self.assertEqual(self.repo.get("p1")["revision"],0)

    def test_payload_bounds_and_invalid_unicode(self):
        self.repo.create("p1","One")
        c = sample()
        c["decisions"] = ["x"*4000]*30
        self.error("invalid_plan",self.save,candidate=c)
        c = sample()
        c["decisions"] = ["\ud800"]
        self.error("invalid_plan",self.save,candidate=c)
        self.assertEqual(self.repo.get("p1")["revision"],0)

    def test_exact_observed_citations_round_trip(self):
        self.repo.create("p1","One")
        c = sample()
        c["architecture"]["source_ids"] = [SOURCE["id"]]
        source = copy.deepcopy(SOURCE)
        result = self.save(candidate=c,known_source_ids=frozenset({SOURCE["id"]}),
                           knowledge_sources=[source])
        source["text"] = "Changed later"
        self.assertEqual(result["knowledge_sources"],[SOURCE])
        self.assertEqual(ProjectRepository(self.path).get("p1")["knowledge_sources"],[SOURCE])
        # Stored evidence is historical and cannot automatically authorize a new save.
        self.error("invalid_plan",self.save,revision=1,candidate=c,run_id=RUN2,
                   knowledge_sources=[SOURCE])

    def test_reject_missing_extra_duplicate_or_malformed_citations(self):
        self.repo.create("p1","One")
        c = sample()
        c["architecture"]["source_ids"] = [SOURCE["id"]]
        observed = frozenset({SOURCE["id"]})
        for sources in ([],[SOURCE,SOURCE],[{**SOURCE,"id":"other"}],
                        [{**SOURCE,"score":float("inf")}],[{**SOURCE,"source":"http://example.org"}]):
            self.error("invalid_plan",self.save,candidate=c,known_source_ids=observed,knowledge_sources=sources)
        self.error("invalid_plan",self.save,known_source_ids=observed,knowledge_sources=[SOURCE])
        self.error("invalid_plan",self.save,candidate=c,known_source_ids=[SOURCE["id"]],knowledge_sources=[SOURCE])
        self.assertEqual(self.repo.get("p1")["revision"],0)

    def test_run_id_is_trusted_bounded_and_required(self):
        self.repo.create("p1","One")
        for ident in (None,"x","A"*32,"1"*33,True):
            self.error("invalid_run_id",self.save,run_id=ident)
        with self.assertRaises(TypeError):
            self.repo.save("p1",0,sample(),capacity_hours=10)

    def test_credentials_rejected_without_mutating_plan(self):
        secret = 'synthetic"secret'
        repo = ProjectRepository(self.path,secret=secret)
        self.error("unsafe_project_data",repo.create,"p1",secret)
        self.error("unsafe_project_data",repo.create,"p1",json.dumps(secret)[1:-1])
        repo.create("p1","One")
        c = sample()
        c["decisions"] = [secret]
        self.error("unsafe_project_data",repo.save,"p1",0,c,capacity_hours=10,run_id=RUN1)
        self.assertEqual(repo.get("p1")["revision"],0)

    def test_rollback_after_insert_before_pointer_update(self):
        self.repo.create("p1","One")
        with patch("planforge.memory._advance",side_effect=sqlite3.OperationalError("private diagnostic")):
            self.error("database_error",self.save)
        self.assertEqual(self.repo.get("p1")["revision"],0)
        self.error("not_found",self.repo.get_revision,"p1",1)
        self.assertEqual(self.save()["revision"],1)

    def test_foreign_db_and_schema_mismatch(self):
        foreign = self.root/"foreign.db"
        with sqlite3.connect(foreign) as db:
            db.execute("CREATE TABLE unrelated (id INTEGER)")
        self.error("incompatible_schema",ProjectRepository,foreign)
        with sqlite3.connect(foreign) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),[("unrelated",)])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("PRAGMA application_id").fetchone()[0],APPLICATION_ID)
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],VERSION)
            db.execute("PRAGMA user_version=999")
        self.error("incompatible_schema",ProjectRepository,self.path)
        self.error("incompatible_schema",self.repo.list)

    def test_changed_schema_and_missing_current_revision_fail_closed(self):
        self.repo.create("p1","One")
        with sqlite3.connect(self.path) as db:
            db.execute("PRAGMA foreign_keys=OFF")
            db.execute("UPDATE projects SET current_revision=1 WHERE id='p1'")
        self.error("corrupt_project_data",self.repo.get,"p1")
        self.error("corrupt_project_data",self.repo.list)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE unexpected (x TEXT)")
        self.error("incompatible_schema",self.repo.get,"p1")

    def test_corrupt_payload_not_returned(self):
        self.repo.create("p1","One")
        self.save()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE project_revisions SET payload=? WHERE project_id=? AND revision=1",
                       ('{"private":"invalid"}',"p1"))
        self.error("corrupt_project_data",self.repo.get,"p1")
        self.error("corrupt_project_data",self.repo.get_revision,"p1",1)
        self.error("corrupt_project_data",self.save,revision=1,run_id=RUN2)

    def test_separate_journal_and_settings(self):
        settings = replace(Settings.from_env({}),db_path=self.path,journal_db_path=self.root/"execution.db")
        journal = JournalStore.from_settings(settings)
        before = journal.list_runs()
        repo = ProjectRepository.from_settings(settings)
        repo.create("p1","One")
        repo.save("p1",0,sample(),capacity_hours=10,run_id=RUN1)
        self.assertEqual(journal.list_runs(),before)
        self.error("incompatible_schema",ProjectRepository,settings.journal_db_path)
        self.error("invalid_database_path",ProjectRepository.from_settings,replace(settings,db_path=settings.journal_db_path))
        with self.assertRaises(JournalError):
            JournalStore(self.path)
        self.assertEqual(repo.get("p1")["run_id"],RUN1)

    def test_no_link_or_nonregular_path_and_owner_mode(self):
        alias = self.root/"link.db"
        alias.symlink_to(self.path)
        self.error("invalid_database_path",ProjectRepository,alias)
        directory = self.root/"directory.db"
        directory.mkdir()
        self.error("invalid_database_path",ProjectRepository,directory)
        hard = self.root/"hard.db"
        os.link(self.path,hard)
        self.error("invalid_database_path",ProjectRepository,hard)
        hard.unlink()
        self.assertEqual(self.path.stat().st_mode & 0o777,0o600)
        target = self.root/"real"
        target.mkdir()
        parent = self.root/"redirected"
        parent.symlink_to(target,target_is_directory=True)
        self.error("invalid_database_path",ProjectRepository,parent/"another.db")

    def test_list_does_not_expose_payload(self):
        self.repo.create("p1","One")
        self.save()
        self.assertEqual(set(self.repo.list()[0]),{"id","name","revision","updated_at","run_id"})

    def test_exact_large_integer_capacity_preserved(self):
        self.repo.create("p1","One")
        value = 2**53+1
        self.save(capacity_hours=value)
        actual = ProjectRepository(self.path).get("p1")["capacity_hours"]
        self.assertEqual(actual,value)
        self.assertIs(type(actual),int)

    def test_busy_write_returns_fixed_error_and_can_retry_explicitly(self):
        self.repo.create("p1","One")
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            self.error("database_busy",self.save)
        self.assertEqual(self.repo.get("p1")["revision"],0)
        self.assertEqual(self.save()["revision"],1)

    def test_disappeared_database_is_not_recreated_by_access(self):
        self.path.unlink()
        self.error("database_error",self.repo.list)
        self.assertFalse(self.path.exists())

    def test_persistence_across_separate_python_process(self):
        self.repo.create("p1","One")
        original = self.save()
        child = """import json, sys
from pathlib import Path
from planforge.memory import ProjectRepository
repo = ProjectRepository(Path(sys.argv[1]))
old = repo.get("p1")
candidate = {k:old[k] for k in ("requirements","assumptions","architecture","tasks","deferred_requirements","decisions")}
candidate["decisions"] = [*old["decisions"], "Updated in separate process"]
new = repo.save("p1",old["revision"],candidate,capacity_hours=12,run_id="2"*32)
print(json.dumps({"old":old,"new":new}))
"""
        completed = subprocess.run([sys.executable,"-c",child,str(self.path)],
                                   check=True,capture_output=True,text=True,timeout=10)
        values = json.loads(completed.stdout)
        self.assertEqual(values["old"],original)
        self.assertEqual(values["new"]["revision"],2)
        self.assertEqual(values["new"],self.repo.get("p1"))
        self.assertEqual(self.repo.get_revision("p1",1),original)

    def test_schema_prefix_is_not_a_wildcard(self):
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE sqliteX_extra (id INTEGER)")
        self.error("incompatible_schema",self.repo.list)

    def test_escaped_nested_credentials_rejected(self):
        secret = 'nonascii-ä\\\"secret'
        repo = ProjectRepository(self.path,secret=secret)
        repo.create("p1","One")
        for spelling in (secret,json.dumps(secret,ensure_ascii=False)[1:-1],
                         json.dumps(secret,ensure_ascii=True)[1:-1]):
            with self.subTest(spelling=spelling):
                c = sample()
                c["tasks"][0]["acceptance_criteria"] = [spelling]
                self.error("unsafe_project_data",repo.save,"p1",0,c,capacity_hours=10,run_id=RUN1)
                c = sample()
                c["architecture"]["source_ids"] = [SOURCE["id"]]
                self.error("unsafe_project_data",repo.save,"p1",0,c,capacity_hours=10,run_id=RUN1,
                           known_source_ids=frozenset({SOURCE["id"]}),
                           knowledge_sources=[{**SOURCE,"text":spelling}])
        self.assertEqual(repo.get("p1")["revision"],0)
