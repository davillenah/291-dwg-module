"""The repository rules that can be checked mechanically."""
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.support import ROOT

AGILE = ("PRODUCT_BACKLOG.md", "SPRINT_BACKLOG.md", "FINDINGS.md", "DEFINITION_OF_DONE.md")


def load_privacy_tool():
    spec = importlib.util.spec_from_file_location("check_privacy", ROOT / "tools" / "check_privacy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PrivateFoldersTest(unittest.TestCase):
    def test_private_folders_are_ignored_and_there_is_no_workspace(self):
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
        self.assertLessEqual({"projects/", "simulations/", "CLAUDE.local.md"}, set(ignored))
        self.assertFalse((ROOT / "workspace").exists())
        for path in (ROOT / "src").rglob("*.py"):
            with self.subTest(path=path.name):
                self.assertNotIn("workspace", path.read_text(encoding="utf-8"))


class PrivacyTest(unittest.TestCase):
    def setUp(self):
        self.tool = load_privacy_tool()

    def test_project_files_and_documents_are_refused(self):
        found = self.tool.violations({"projects/x/inputs/a.json": "", "docs/plan.PDF": "",
                                      "src/a.py": ""}, [])
        self.assertEqual([line.split(":")[0] for line in found], ["docs/plan.PDF", "projects/x/inputs/a.json"])

    def test_private_terms_are_found_as_whole_words(self):
        found = self.tool.violations({"a.md": "the Acme plant", "b.md": "acmeology"}, ["Acme"])
        self.assertEqual([line.split(":")[0] for line in found], ["a.md"])

    def test_terms_come_from_the_unversioned_projects(self):
        with tempfile.TemporaryDirectory() as directory:
            inputs = Path(directory) / "projects" / "p" / "inputs"
            inputs.mkdir(parents=True)
            (inputs / "design-basis.json").write_text(
                json.dumps({"project": {"client": "Acme"}, "location": {"latitude": -1.25}}), encoding="utf-8")
            (inputs.parent / "private-terms.json").write_text('["North Yard"]', encoding="utf-8")
            self.assertEqual(self.tool.private_terms(Path(directory)), ["-1,25", "-1.25", "Acme", "North Yard"])


class SettingsTest(unittest.TestCase):
    def test_forced_pushes_are_denied_and_publishing_asks(self):
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        permissions = settings["permissions"]
        self.assertIn("Bash(git push --force:*)", permissions["deny"])
        self.assertIn("Bash(git push:*)", permissions["ask"])
        self.assertNotIn("allow", permissions)


class AgileDocumentsTest(unittest.TestCase):
    def test_documents_exist(self):
        for name in AGILE:
            self.assertTrue((ROOT / "docs" / "agile" / name).is_file(), name)

    def test_identifiers_are_unique_and_sprint_items_exist(self):
        backlog = (ROOT / "docs" / "agile" / "PRODUCT_BACKLOG.md").read_text(encoding="utf-8")
        findings = (ROOT / "docs" / "agile" / "FINDINGS.md").read_text(encoding="utf-8")
        for text, pattern in ((backlog, r"^\| ((?:EP|US|CHG)-(?:\d{3}|#\d+)) "), (findings, r"^## (FND-(?:\d{3}|#\d+)) ")):
            identifiers = re.findall(pattern, text, re.M)
            self.assertTrue(identifiers or text is findings)  # no finding is logged yet
            self.assertEqual(len(identifiers), len(set(identifiers)))
        sprint = (ROOT / "docs" / "agile" / "SPRINT_BACKLOG.md").read_text(encoding="utf-8")
        for identifier in re.findall(r"\b(?:EP|US|CHG)-(?:\d{3}|#\d+)\b", sprint):
            self.assertIn(f"| {identifier} ", backlog)


class SprintLogFragmentsTest(unittest.TestCase):
    """Each sprint log entry is its own file, so sessions on several computers never edit the same one."""

    def test_every_entry_is_a_dated_file_with_a_heading(self):
        folder = ROOT / "docs" / "agile" / "sprint-log"
        for path in folder.glob("*"):
            self.assertRegex(path.name, r"^\d{4}-\d{2}-\d{2}-\d{4}-[a-z0-9-]+\.md$")
            self.assertRegex(path.read_text(encoding="utf-8"), r"^## \d{4}-\d{2}-\d{2}: ")

    def test_no_two_decision_records_share_a_number(self):
        numbers = [p.name[:4] for p in (ROOT / "docs" / "adr").glob("[0-9][0-9][0-9][0-9]-*.md")]
        self.assertEqual(len(numbers), len(set(numbers)))


if __name__ == "__main__":
    unittest.main()
