"""Fitness functions: the architecture rules, checked on every run."""
import ast
import unittest

from tests.support import ROOT

SOURCES = ROOT / "src" / "drawingharness"
FORBIDDEN_IN_DOMAIN = {"os", "pathlib", "json", "drawingharness.core.storage", "drawingharness.core.formatting"}
MAX_FUNCTION_LINES = 45


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module


class ArchitectureTest(unittest.TestCase):
    def test_engine_does_not_depend_on_modules(self):
        for package in ("core", "contracts", "knowledge", "shared"):
            for path in (SOURCES / package).glob("*.py"):
                with self.subTest(file=path.name):
                    self.assertFalse([i for i in imports(path) if i.startswith("drawingharness.modules")])

    def test_domain_is_pure(self):
        for path in (SOURCES / "modules").glob("*/domain.py"):
            with self.subTest(module=path.parent.name):
                self.assertFalse(FORBIDDEN_IN_DOMAIN & set(imports(path)))

    def test_modules_do_not_import_each_other(self):
        for directory in (p for p in (SOURCES / "modules").iterdir() if p.is_dir()):
            for path in directory.glob("*.py"):
                foreign = [i for i in imports(path) if i.startswith("drawingharness.modules.")
                           and not i.startswith(f"drawingharness.modules.{directory.name}")]
                with self.subTest(file=f"{directory.name}/{path.name}"):
                    self.assertFalse(foreign)

    def test_every_source_file_is_documented(self):
        for path in SOURCES.rglob("*.py"):
            with self.subTest(file=str(path.relative_to(SOURCES))):
                self.assertTrue(ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))))

    def test_functions_stay_short(self):
        for path in SOURCES.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.FunctionDef):
                    with self.subTest(function=f"{path.parent.name}/{path.name}:{node.name}"):
                        self.assertLessEqual(node.end_lineno - node.lineno + 1, MAX_FUNCTION_LINES)

    def test_templates_hold_markers(self):
        for template in (SOURCES / "modules").glob("*/template*.md"):
            with self.subTest(module=template.parent.name, template=template.name):
                self.assertIn("@@", template.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
