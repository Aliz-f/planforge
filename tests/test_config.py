import unittest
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

    def test_api_mode(self):
        self.assertEqual(Settings.from_env({}).api_mode, "chat_completions")
        self.assertEqual(Settings.from_env({"LEHMUS_API_MODE":"responses"}).api_mode, "responses")
        self.assertEqual(Settings.from_env({"LEHMUS_API_MODE":"chat_completions"}).api_mode, "chat_completions")
        with self.assertRaises(ValueError):
            Settings.from_env({"LEHMUS_API_MODE":"invalid"})
