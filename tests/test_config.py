import unittest
from pathlib import Path
import tempfile
from unittest.mock import patch
from planforge.config import Settings

class ConfigTests(unittest.TestCase):
    def test_defaults(self):
        s=Settings.from_env({})
        self.assertEqual(s.rag_top_k,3)
        self.assertEqual(s.max_revisions,2)
        self.assertEqual(s.ui_port,8501)
    def test_reject_out_of_range(self):
        for name,value in [("PLANFORGE_RAG_TOP_K","11"),("PLANFORGE_MAX_REVISIONS","-1"),("PLANFORGE_RUN_TIMEOUT_SECONDS","abc"),("PLANFORGE_UI_PORT","80")]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                Settings.from_env({name:value})
    def test_key_required_only_for_live(self):
        with self.assertRaises(ValueError): Settings.from_env({}).require_key()
        self.assertEqual(Settings.from_env({"LEHMUS_API_KEY":"example"}).require_key(),"example")
    def test_invalid_endpoint(self):
        for url in ["http://example.org/v1","https://example.org/v1/responses","https://u:p@example.org/v1","https://example.org:bad/v1","https://example.org:99999/v1","https://exam ple.org/v1"]:
            with self.subTest(url=url), self.assertRaises(ValueError): Settings.from_env({"LEHMUS_BASE_URL":url})
    def test_path_escape(self):
        with self.assertRaises(ValueError): Settings.from_env({"PLANFORGE_DB_PATH":"../outside.db"})
    def test_repr_does_not_leak(self):
        self.assertNotIn("example-secret",repr(Settings.from_env({"LEHMUS_API_KEY":"example-secret"})))

    def test_model_default_and_operator_override(self):
        self.assertEqual(Settings.from_env({}).model, "jwwqblcgkizlhxjjbkcp")
        for value in ("ctraxdkjuwfrlivzrhgt", "Muse-Glimmer-30B-NVFP4"):
            with self.subTest(model=value):
                self.assertEqual(Settings.from_env({"LEHMUS_MODEL":value}).model,value)
        with self.assertRaises(ValueError):
            Settings.from_env({"LEHMUS_MODEL":"invalid model"})

    def test_api_mode(self):
        self.assertEqual(Settings.from_env({}).api_mode, "chat_completions")
        self.assertEqual(Settings.from_env({"LEHMUS_API_MODE":"responses"}).api_mode, "responses")
        self.assertEqual(Settings.from_env({"LEHMUS_API_MODE":"chat_completions"}).api_mode, "chat_completions")
        with self.assertRaises(ValueError):
            Settings.from_env({"LEHMUS_API_MODE":"invalid"})

    def test_journal_settings(self):
        s = Settings.from_env({})
        self.assertEqual(s.journal_db_path.name,"execution.sqlite3")
        self.assertNotEqual(s.journal_db_path,s.db_path)
        self.assertEqual((s.journal_mode,s.journal_retention_days,s.journal_max_runs,
                          s.journal_max_mib,s.journal_run_mib),("detailed",30,100,1024,32))
        self.assertEqual(Settings.from_env({"PLANFORGE_JOURNAL_MODE":"metadata"}).journal_mode,"metadata")
        for name,value in (("PLANFORGE_JOURNAL_DB_PATH","../escape.db"),
                           ("PLANFORGE_JOURNAL_DB_PATH","data/planforge.sqlite3"),
                           ("PLANFORGE_JOURNAL_MODE","invalid"),
                           ("PLANFORGE_JOURNAL_RETENTION_DAYS","0"),
                           ("PLANFORGE_JOURNAL_MAX_RUNS","1001"),
                           ("PLANFORGE_JOURNAL_MAX_MIB","63"),
                           ("PLANFORGE_JOURNAL_RUN_MIB","65")):
            with self.subTest(name=name),self.assertRaises(ValueError):
                Settings.from_env({name:value})

    def test_model_turn_setting(self):
        self.assertEqual(Settings.from_env({}).max_model_turns,40)
        self.assertEqual(Settings.from_env({"PLANFORGE_MAX_MODEL_TURNS":"8"}).max_model_turns,8)
        for value in ("3","129","x"):
            with self.assertRaises(ValueError):
                Settings.from_env({"PLANFORGE_MAX_MODEL_TURNS":value})

    def test_provider_settings(self):
        s = Settings.from_env({})
        self.assertEqual((s.provider_attempt_timeout_seconds,s.max_provider_retries),(45,2))
        s = Settings.from_env({"PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS":"5","PLANFORGE_MAX_PROVIDER_RETRIES":"0"})
        self.assertEqual((s.provider_attempt_timeout_seconds,s.max_provider_retries),(5,0))
        for key,value in (("PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS","4"),
                          ("PLANFORGE_PROVIDER_ATTEMPT_TIMEOUT_SECONDS","181"),
                          ("PLANFORGE_MAX_PROVIDER_RETRIES","-1"),
                          ("PLANFORGE_MAX_PROVIDER_RETRIES","4"),
                          ("PLANFORGE_MAX_PROVIDER_RETRIES","invalid")):
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                Settings.from_env({key:value})

    def test_queue_setting(self):
        self.assertEqual(Settings.from_env({}).max_queued_runs,3)
        self.assertEqual(Settings.from_env({"PLANFORGE_MAX_QUEUED_RUNS":"0"}).max_queued_runs,0)
        for value in ("-1","11","invalid"):
            with self.assertRaises(ValueError):
                Settings.from_env({"PLANFORGE_MAX_QUEUED_RUNS":value})


    def test_workflow_recovery_settings(self):
        s = Settings.from_env({})
        self.assertEqual((s.auto_retry_run, s.max_run_retries), (False, 1))
        s = Settings.from_env({"PLANFORGE_AUTO_RETRY_RUN":"true", "PLANFORGE_MAX_RUN_RETRIES":"0"})
        self.assertEqual((s.auto_retry_run, s.max_run_retries), (True, 0))
        for name,value in (("PLANFORGE_AUTO_RETRY_RUN","yes"),
                           ("PLANFORGE_MAX_RUN_RETRIES","2"),
                           ("PLANFORGE_MAX_RUN_RETRIES","-1")):
            with self.subTest(name=name,value=value), self.assertRaises(ValueError):
                Settings.from_env({name:value})

    def test_knowledge_directory_cannot_be_redirected_by_config(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            corpus = root/"knowledge_base"
            corpus.mkdir()
            (corpus/"actual").mkdir()
            (corpus/"alias").symlink_to(corpus/"actual", target_is_directory=True)
            with patch("planforge.config.ROOT",root):
                self.assertEqual(Settings.from_env({"PLANFORGE_KNOWLEDGE_DIR":"knowledge_base/actual"}).knowledge_dir,corpus/"actual")
                for path in ("knowledge_base/alias","knowledge_base/actual/.."):
                    with self.subTest(path=path),self.assertRaisesRegex(ValueError,"must not use symlinks or redirected paths"):
                        Settings.from_env({"PLANFORGE_KNOWLEDGE_DIR":path})
                self.assertEqual(Settings.from_env({"PLANFORGE_KNOWLEDGE_DIR":"knowledge_base/missing"}).knowledge_dir,corpus/"missing")
            corpus.rename(root/"real")
            corpus.symlink_to(root/"real",target_is_directory=True)
            with patch("planforge.config.ROOT",root),self.assertRaisesRegex(ValueError,"must not use symlinks or redirected paths"):
                Settings.from_env({})

    def test_knowledge_root_alias_cannot_authorize_other_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"real").mkdir()
            (root/"knowledge_base").symlink_to(root/"real",target_is_directory=True)
            with patch("planforge.config.ROOT",root),self.assertRaisesRegex(ValueError,"must not use symlinks or redirected paths"):
                Settings.from_env({"PLANFORGE_KNOWLEDGE_DIR":"real"})

    def test_project_database_redirect_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"data").mkdir()
            (root/"data"/"target.db").touch()
            (root/"data"/"alias.db").symlink_to(root/"data"/"target.db")
            with patch("planforge.config.ROOT",root):
                with self.assertRaisesRegex(ValueError,"must not use symlinks or redirected paths"):
                    Settings.from_env({"PLANFORGE_DB_PATH":"data/alias.db"})
                self.assertEqual(Settings.from_env({}).db_path,root/"data"/"planforge.sqlite3")
