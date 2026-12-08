"""Skills, rules, hooks and the paths the documentation points to."""
import importlib.util
import json
import re
import unittest

from tests.support import ROOT

SKILLS = ("sprint-loop", "log-finding", "audit-docs")
REFERENCE = re.compile(r"`((?:docs|tools|tests|src|knowledge|\.claude|schemas|handoffs)/[\w./-]+)`")


def load_hook():
    spec = importlib.util.spec_from_file_location("after_edit", ROOT / ".claude" / "hooks" / "after_edit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def documents():
    yield ROOT / "CLAUDE.md"
    yield ROOT / "README.md"
    yield from (ROOT / "docs").rglob("*.md")
    yield from (ROOT / ".claude").rglob("*.md")


class WorkflowToolsTest(unittest.TestCase):
    def test_skills_declare_name_and_description(self):
        for name in SKILLS:
            text = (ROOT / ".claude" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=name):
                self.assertIn(f"name: {name}\n", text.replace("\r\n", "\n"))
                self.assertIn("description: ", text)

    def test_hook_reacts_only_to_harness_sources(self):
        hook = load_hook()
        self.assertTrue(hook.relevant(ROOT / "src" / "drawingharness" / "cli.py"))
        self.assertFalse(hook.relevant(ROOT / "docs" / "testing.md"))
        self.assertFalse(hook.relevant(ROOT.parent / "elsewhere.py"))

    def test_hook_is_registered(self):
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        commands = [h["command"] for group in settings["hooks"]["PostToolUse"] for h in group["hooks"]]
        self.assertTrue([c for c in commands if "after_edit.py" in c])

    def test_documented_paths_exist(self):
        for document in documents():
            for reference in REFERENCE.findall(document.read_text(encoding="utf-8")):
                if reference.startswith("tests/golden/files"):
                    continue
                with self.subTest(document=document.name, reference=reference):
                    self.assertTrue((ROOT / reference).exists() or (ROOT / "src" / "drawingharness" / reference).exists())


if __name__ == "__main__":
    unittest.main()
