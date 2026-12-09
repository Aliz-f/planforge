"""Malformed native retrieval values fail with controlled diagnostics."""
import unittest

from planforge.rag_native import argument_error, checked_rows


class RetrievalBoundaryTests(unittest.TestCase):
    def test_malformed_error_code_is_controlled(self):
        for code in ([],{},True,None,42,"not_a_known_error"):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError,"^invalid_knowledge_result$"):
                checked_rows({"ok":False,"chunks":[],"error_code":code},3,"")

    def test_out_of_range_scores_do_not_overflow(self):
        for score in (10**1000,float("nan"),float("inf"),False,0,-1,1.01):
            row={"id":"alpha","text":"evidence","source":"https://example.org/guide","score":score}
            with self.subTest(score=str(score)[:40]),self.assertRaisesRegex(ValueError,"^invalid_knowledge_result$"):
                checked_rows({"ok":True,"chunks":[row],"error_code":None},3,"")
        row={"id":"alpha","text":"evidence","source":"https://example.org/guide","score":1}
        self.assertEqual(checked_rows({"ok":True,"chunks":[row],"error_code":None},3,"")[0].record(),row)

    def test_non_json_values_are_controlled_with_credential_guard(self):
        self.assertEqual(argument_error({"query":object()},"synthetic-key"),"invalid_knowledge_arguments")
        with self.assertRaisesRegex(ValueError,"^invalid_knowledge_result$"):
            checked_rows({"ok":False,"chunks":[],"error_code":object()},3,"synthetic-key")
