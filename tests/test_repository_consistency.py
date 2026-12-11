"""Prevent drift in repository-local configuration and document references."""
import ast
import re
from pathlib import PurePosixPath
from urllib.parse import unquote
import unicodedata
import unittest

from planforge.config import ROOT, Settings
from scripts.audit_repository import BUNDLED_DEMO, private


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

    def test_compose_explicit_environment_matches_settings(self):
        # Base Compose maps only documented application settings.
        text = (ROOT / "compose.yml").read_text()
        block = text.split("    environment:\n", 1)[1].split("    volumes:\n", 1)[0]
        env = dict(re.findall(r'^      ([A-Z0-9_]+): "([^"]*)"$', block, re.M))
        example = dict(line.split("=", 1) for line in (ROOT / ".env.example").read_text().splitlines()
                       if line and not line.startswith("#"))
        self.assertEqual(set(env), set(example))
        fixed = {"PLANFORGE_DB_PATH", "PLANFORGE_JOURNAL_DB_PATH", "PLANFORGE_KNOWLEDGE_DIR"}
        for key, value in example.items():
            self.assertEqual(env[key], value if key in fixed else "$" + "{" + key + ":-" + value + "}", key)
        demo = (ROOT / "compose.demo.yml").read_text()
        block = demo.split("    environment:\n", 1)[1].split("    volumes:\n", 1)[0]
        overrides = dict(re.findall(r'^      ([A-Z0-9_]+): "([^"]*)"$', block, re.M))
        self.assertTrue(set(overrides) <= set(example))
        self.assertFalse(any(key.startswith("LEHMUS_") for key in overrides))
        self.assertEqual(overrides["PLANFORGE_DB_PATH"], "data/demo/project.sqlite3")
        self.assertEqual(overrides["PLANFORGE_JOURNAL_DB_PATH"], "data/demo/execution.sqlite3")
        self.assertEqual(overrides["PLANFORGE_AUTO_RETRY_RUN"], "false")
        Settings.from_env({**example, **overrides})
        self.assertIn("**/.env", (ROOT / ".dockerignore").read_text().splitlines())
        self.assertNotIn("env_file:", text)

    def test_private_path_allowlist_is_root_only(self):
        self.assertFalse(private(PurePosixPath(".env.example")))
        for name in BUNDLED_DEMO:
            self.assertFalse(private(PurePosixPath(name)))
            self.assertTrue(private(PurePosixPath("nested") / name))
        self.assertTrue(private(PurePosixPath("data/another.tar.gz")))
        self.assertTrue(private(PurePosixPath("data/project.sqlite3")))
        for value in ("data/.env.example", "frontend/.env.example",
                      "data/demo-auto-seed/manifest.json", "data/demo-release/a.tar.gz"):
            with self.subTest(path=value):
                self.assertTrue(private(PurePosixPath(value)))

    @staticmethod
    def markdown_anchors(text):
        # README headings have explicit stable anchors. Also support ordinary
        # GitHub heading fragments in the technical reference documents.
        anchors = set(re.findall(r'<a\s+(?:name|id)="([^"]+)"\s*>', text))
        counts = {}
        fence = None
        for line in text.splitlines():
            marker = re.match(r'^\s*(`{3,}|~{3,})', line)
            if marker:
                char = marker[1][0]
                if fence is None:
                    fence = char
                elif fence == char:
                    fence = None
                continue
            if fence is not None:
                continue
            heading = re.match(r'^#{1,6}\s+(.+?)\s*#*\s*$', line)
            if not heading:
                continue
            title = heading[1].lower()
            slug = "".join(ch for ch in title if ch in "-_ " or
                           unicodedata.category(ch)[0] not in "PS").replace(" ", "-")
            occurrence = counts.get(slug, 0)
            counts[slug] = occurrence + 1
            anchors.add(slug if occurrence == 0 else f"{slug}-{occurrence}")
        return anchors

    def test_relative_document_links_exist(self):
        files = [ROOT/"README.md", ROOT/"AGENTS.md", ROOT/"CONTRIBUTING.md",
                 ROOT/"examples"/"README.md", ROOT/"frontend"/"README.md",
                 ROOT/"knowledge_base"/"README.md", ROOT/"knowledge_sources"/"README.md"]
        files.extend((ROOT/"docs").rglob("*.md"))
        files.extend(ROOT / name for name in ("planforge/README.md", "planforge/api/README.md",
                                             "prompts/README.md", "scripts/README.md", "tests/README.md"))
        files.extend((ROOT/"prompts").glob("*.md"))
        files.extend((ROOT/".github").rglob("*.md"))
        for path in set(files):
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text()):
                if re.match(r"^[A-Za-z]+:|^/|^<", target):
                    continue
                relative, _, fragment = target.partition("#")
                resolved = (path.parent / unquote(relative)) if relative else path
                with self.subTest(path=path.relative_to(ROOT), target=target):
                    self.assertTrue(resolved.exists())
                    if fragment and resolved.suffix.lower() == ".md":
                        self.assertIn(unquote(fragment), self.markdown_anchors(resolved.read_text()))
