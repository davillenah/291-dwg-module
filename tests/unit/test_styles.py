"""The ported layer catalogue and discipline grouping."""
import re
import unittest

from drawingharness.core.errors import StyleError
from drawingharness.shared.styles import default_catalog


class StyleCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = default_catalog()

    def test_every_layer_name_follows_the_convention_or_is_outside_it(self):
        convention = re.compile(r"^(291(-[A-Z0-9]+)+|0-[A-Za-z]+)$")
        for layer in self.catalog.layers.values():
            with self.subTest(role=layer.role):
                self.assertRegex(layer.name, convention)

    def test_role_ids_are_english_lowercase(self):
        for role in self.catalog.layers:
            with self.subTest(role=role):
                self.assertRegex(role, r"^[a-z0-9]+\.[a-z0-9-]+$")

    def test_photovoltaic_roles_are_drawn_from_the_contract(self):
        # the photovoltaic harness hands its design over (profile cad-bim) and this harness draws it (CHG-020)
        self.assertIn("pv.module", self.catalog.roles("pv"))

    def test_every_role_belongs_to_a_discipline(self):
        for role in self.catalog.layers:
            with self.subTest(role=role):
                self.assertTrue(self.catalog.discipline_of(role))

    def test_known_roles(self):
        self.assertEqual(self.catalog.layer("sld.diagram").name, "291-E-DIAG")
        self.assertEqual(self.catalog.discipline_of("plan.electrical-cable"), "electrical")
        self.assertEqual(self.catalog.discipline_of("sld.text"), "diagrams")

    def test_unknown_role_is_an_error(self):
        with self.assertRaises(StyleError):
            self.catalog.layer("plan.nothing")

    def test_titles_are_translated(self):
        for layer in self.catalog.layers.values():
            with self.subTest(role=layer.role):
                self.assertTrue(layer.description["en"] and layer.description["es"])

    def test_shared_names_are_the_title_block_ones(self):
        shared = self.catalog.shared_names()
        self.assertIn("0-Titleblock", shared)

    def test_values_wait_for_a_person(self):
        self.assertEqual(self.catalog.text_style["status"], "pending review")


if __name__ == "__main__":
    unittest.main()
