"""Prevent drift in repository-local configuration and document references."""
import ast
import re
import unittest

from planforge.config import ROOT, Settings


class RepositoryConsistencyTests(unittest.TestCase):
    def test_environment_example_and_documented_defaults_match_settings(self):
        pattern = re.compile(r"(?:LEHMUS|PLANFORGE)_[A-Z0-9_]+")
        tree = ast.parse((ROOT/"planforge"/"config.py").read_text())
        config_keys = {node.value for node in ast.walk(tree)
                       if isinstance(node, ast.Constant)
                       and isinstance(node.value, str) and pattern.fullmatch(node.value)}
        example = {}
        for line in (ROOT/".env.example").read_text().splitlines():
            if line and not line.startswith("#"):
                key, value = line.split("=", 1)
                self.assertNotIn(key, example)
                example[key] = value
        self.assertEqual(config_keys, set(example))
        self.assertEqual(Settings.from_env({}), Settings.from_env(example))
        documented = {}
        for line in (ROOT/"docs"/"CONFIGURATION.md").read_text().splitlines():
            if line.startswith("| "):
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if pattern.fullmatch(cells[0]):
                    self.assertNotIn(cells[0], documented)
                    documented[cells[0]] = cells[2] if len(cells) == 5 else cells[1]
        self.assertEqual(set(example), set(documented))
        for key, value in example.items():
            if key != "LEHMUS_API_KEY":
                self.assertEqual(documented[key], value, key)

    def test_relative_document_links_exist(self):
        files = [ROOT/"README.md",ROOT/"AGENTS.md",ROOT/"CONTRIBUTING.md",
                 ROOT/"examples"/"README.md",ROOT/"frontend"/"README.md",ROOT/"knowledge_base"/"README.md",
                 ROOT/"knowledge_sources"/"README.md"]
        files.extend((ROOT/"docs").glob("*.md"))
        files.extend((ROOT/"prompts").glob("*.md"))
        files.extend((ROOT/".github").rglob("*.md"))
        for path in files:
            for target in re.findall(r"\]\(([^)\s]+)\)",path.read_text()):
                target = target.split("#",1)[0]
                if not target or re.match(r"^[A-Za-z]+:|^/|^<",target):
                    continue
                with self.subTest(path=path.relative_to(ROOT),target=target):
                    self.assertTrue((path.parent/target).exists())
