"""One module, one question: who publishes what, and who may share a name or a family of names."""
import unittest

from drawingharness.core.registry import Registry

MOUNTING = "mounting"


def methods(manifest):
    """The mountings a module covers, or None when it covers every one."""
    return (manifest.installation.get("method", {}) if isinstance(manifest.installation, dict) else {}).get(MOUNTING)


def alternatives(a, b):
    """Two modules are alternative methods when they never cover the same mounting."""
    first, second = methods(a), methods(b)
    return first is not None and second is not None and not set(first) & set(second)


class OwnershipTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry = Registry.discover()
        cls.manifests = [registry.get(i) for i in registry.ids()]

    def test_every_module_states_the_question_it_answers(self):
        for manifest in self.manifests:
            question = getattr(manifest, "question", "")
            self.assertTrue(question.endswith("?"), manifest.id)

    def test_a_name_is_published_by_one_module_unless_they_are_alternative_methods(self):
        owners = {}
        for manifest in self.manifests:
            for name in manifest.publishes:
                owners.setdefault(name, []).append(manifest)
        for name, found in owners.items():
            for index, first in enumerate(found):
                for second in found[index + 1:]:
                    self.assertTrue(alternatives(first, second), f"{name}: {first.id} and {second.id}")

    def test_a_family_of_names_belongs_to_one_module_unless_they_are_alternative_methods(self):
        families = {}
        for manifest in self.manifests:
            for family in {name.split(".")[0] for name in manifest.publishes}:
                families.setdefault(family, []).append(manifest)
        for family, found in families.items():
            for index, first in enumerate(found):
                for second in found[index + 1:]:
                    self.assertTrue(alternatives(first, second), f"{family}.*: {first.id} and {second.id}")


if __name__ == "__main__":
    unittest.main()
