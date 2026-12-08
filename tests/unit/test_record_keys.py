import ast
import unittest

from tests.support import ROOT

SPANISH = {"mensual", "anual", "entrada", "adoptada", "puntajes", "calculos", "perdidas", "seccion", "strings_es",
           "acimut", "reacciones", "suma_tabla", "contraste", "optimo", "por_grupo", "perd_pct"}


class RecordKeysTest(unittest.TestCase):
    def test_calculation_records_use_english_keys(self):
        for path in (ROOT / "src" / "drawingharness" / "modules").glob("*/record.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            keys = {n.arg for n in ast.walk(tree) if isinstance(n, ast.keyword)}
            keys |= {k.value for n in ast.walk(tree) if isinstance(n, ast.Dict) for k in n.keys
                     if isinstance(k, ast.Constant)}
            self.assertEqual(keys & SPANISH, set(), path.parent.name)


if __name__ == "__main__":
    unittest.main()
