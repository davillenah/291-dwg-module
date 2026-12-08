"""Every report template follows the same structure."""
import re
import tomllib
import unittest

from tests.support import ROOT

MODULES_DIRECTORY = ROOT / "src" / "drawingharness" / "modules"
SECTIONS = {
    "template.es.md": ("Introducción", "Datos de diseño", "Metodología general de cálculo", "Desarrollo del cálculo",
                    "Resultados", "Conclusiones", "Referencias", "Anexos"),
    "template.en.md": ("Introduction", "Design data", "General calculation methodology", "Calculation",
                       "Results", "Conclusions", "References", "Annexes"),
}
SYNTHESIS = "consolidated_report"
# a tender specification is not a calculation report: it has its own structure
SPECIFICATION = "technical_specification"
SPECIFICATION_SECTIONS = {
    "template.es.md": ("Objeto", "Alcance", "Normas aplicables", "Condiciones del sitio y de diseño",
                    "Especificaciones de los equipos", "Ejecución de la obra", "Ensayos y puesta en marcha",
                    "Documentación a entregar", "Plazos y garantías", "Recepción", "Anexos"),
    "template.en.md": ("Purpose", "Scope", "Applicable standards", "Site and design conditions",
                       "Equipment specifications", "Execution of the works", "Tests and commissioning",
                       "Documents to be delivered", "Schedule and warranties", "Acceptance", "Annexes"),
}


def visible(path):
    return re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)


def templates():
    for name in SECTIONS:
        for path in sorted(MODULES_DIRECTORY.glob(f"*/{name}")):
            yield path.parent.name, name, visible(path)


class TemplateFormatTest(unittest.TestCase):
    def test_main_sections_exist_in_order(self):
        for module, name, text in templates():
            expected = SECTIONS[name]
            if module == SYNTHESIS:
                expected = (expected[0], *expected[-3:])
            if module == SPECIFICATION:
                expected = SPECIFICATION_SECTIONS[name]
            found = [title for title in re.findall(r"^# (.+?)\s*$", text, re.M) if title in expected]
            with self.subTest(module=module, template=name):
                self.assertEqual(tuple(found), expected)

    def test_captions_use_one_style_and_count_up(self):
        for module, name, text in templates():
            with self.subTest(module=module, template=name):
                self.assertLessEqual(set(re.findall(r'custom-style="([^"]+)"', text)), {"Anexo"})
                numbers = [int(n) for n in re.findall(r"^(?:Figura|Figure) (\d+)\.", text, re.M)]
                self.assertEqual(numbers, sorted(set(numbers)))

    def test_both_languages_are_packaged(self):
        settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn("template*.md", settings["tool"]["setuptools"]["package-data"]["*"])


if __name__ == "__main__":
    unittest.main()
