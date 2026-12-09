"""Configured-credential checks across encoded and decoded JSON boundaries."""
import json
import unittest

from planforge.safety import contains_configured_secret
from planforge.planning_tools import safe_payload
from planforge.critic import review_errors
from test_schemas import sample


class SafetyTests(unittest.TestCase):
    def test_literal_and_json_escaped_credential(self):
        for secret in ('fixture"secret', r"fixture\secret", "fixture-é"):
            with self.subTest(secret=secret):
                self.assertTrue(contains_configured_secret(secret, secret))
                self.assertTrue(contains_configured_secret({"outer":[{"value":secret}]},secret))
                self.assertTrue(contains_configured_secret({secret:"field"},secret))
                for ascii_only in (True,False):
                    self.assertTrue(contains_configured_secret(json.dumps({"value":secret},
                        ensure_ascii=ascii_only),secret))
                self.assertFalse(contains_configured_secret({"value":"ordinary draft"},secret))
                self.assertFalse(safe_payload({"value":secret},secret))
        self.assertFalse(contains_configured_secret("ordinary draft",""))

    def test_escaped_credential_rejected_in_critic_output(self):
        secret = 'fixture"secret'
        value = {"verdict":"approve","summary":secret,"findings":[]}
        self.assertEqual(review_errors(value,sample(),secret),
                         ["critic: unsafe credential content"])
