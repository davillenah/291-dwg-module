"""The ported symbol library: catalogues are consistent with their drawings and carry no project identity."""
import re
import unittest
from xml.etree import ElementTree

from drawingharness.core.errors import SymbolError
from drawingharness.shared.symbols import SymbolLibrary, default_library
from drawingharness.shared.symbols.library import LIBRARY_ROOT


class SymbolLibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = default_library()

    def test_library_holds_every_ported_symbol(self):
        self.assertEqual(len(self.library.records), 536)
        self.assertEqual(len(set(self.library.ids())), 536)
        self.assertEqual(len(self.library.ids(domain="fire-protection", view="plan")), 284)
        self.assertEqual(len(self.library.ids(domain="architecture", view="plan")), 25)

    def test_domain_and_view_come_from_the_catalogue(self):
        self.assertEqual(self.library.resolve("lv_acb_basic").id, "electrical-lv.lv_acb_basic")
        self.assertEqual(self.library.resolve("lv_acb_basic").view, "sld")
        self.assertTrue(self.library.ids(domain="electrical-mv", view="sld"))

    def test_a_catalogue_may_declare_its_domain(self):
        record = self.library.resolve("arch_swing_door")
        self.assertEqual((record.id, record.view), ("architecture.arch_swing_door", "plan"))
        self.assertEqual(record.size_mm, (900, 1000))
        self.assertEqual(self.library.svg_fragment("arch_swing_door").get("id"), "arch_swing_door")

    def test_every_symbol_has_its_drawing_and_a_valid_one(self):
        for record in self.library.records:
            with self.subTest(symbol=record.id):
                self.assertTrue(record.svg.is_file())
                ElementTree.parse(record.svg)

    def test_every_symbol_has_both_titles(self):
        for record in self.library.records:
            with self.subTest(symbol=record.id):
                self.assertTrue(record.title["en"] and record.title["es"])

    def test_file_name_resolves_with_and_without_extension(self):
        record = self.library.resolve("lv_acb_basic")
        self.assertIs(self.library.resolve(record.svg.name), record)
        self.assertIs(self.library.resolve(record.svg.stem), record)

    def test_unknown_symbol_is_an_error_not_a_stand_in(self):
        with self.assertRaises(SymbolError):
            self.library.resolve("does_not_exist")

    def test_ambiguous_id_needs_a_view(self):
        shared = [i for i, r in self.library._aliases.items() if len({x.view for x in r}) > 1]
        for alias in shared:
            with self.subTest(alias=alias), self.assertRaises(SymbolError):
                self.library.resolve(alias)
            self.assertTrue(self.library.resolve(alias, view="sld"))

    def test_svg_fragment_is_the_symbol_group(self):
        fragment = self.library.svg_fragment("lv_acb_basic")
        self.assertEqual(fragment.get("id"), "lv_acb_basic")

    def test_ports_are_copied_as_data(self):
        self.assertEqual({p["id"] for p in self.library.ports("lv_acb_basic")}, {"top", "bottom"})

    def test_library_carries_no_project_identity(self):
        leak = re.compile(r"108-2026|SOXXXX|EPC-291")
        for path in LIBRARY_ROOT.rglob("*"):
            if path.is_file():
                with self.subTest(file=path.name):
                    encoding = "cp1252" if path.suffix.lower() == ".dxf" else "utf-8"  # DXF R2000 uses its code page
                    self.assertIsNone(leak.search(path.read_text(encoding=encoding)))

    def test_every_electrical_symbol_has_its_dxf_block(self):
        for svg in LIBRARY_ROOT.rglob("291_E_*.svg"):  # plan symbols are exported to DXF by the harness
            with self.subTest(file=svg.name):
                self.assertTrue(svg.with_suffix(".dxf").is_file())

    def test_library_built_on_another_root(self):
        self.assertEqual(SymbolLibrary(LIBRARY_ROOT).ids(), self.library.ids())


if __name__ == "__main__":
    unittest.main()
