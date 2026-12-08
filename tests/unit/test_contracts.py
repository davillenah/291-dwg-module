import unittest

from drawingharness.contracts.envelope import Envelope, Output, Request, changed_outputs, load_envelope
from drawingharness.core.errors import ContractError


def envelope(*outputs, requests=()):
    return Envelope.create("photovoltaic", "p", "m", "1.0.0", outputs, requests)


class OutputTest(unittest.TestCase):
    def test_rejects_invalid_fields(self):
        valid = dict(name="array.tilt", value=10, unit="deg")
        for field, bad in (("name", "Tilt"), ("value", None), ("unit", ""), ("origin", "guessed"),
                           ("status", "final")):
            with self.subTest(field=field), self.assertRaises(ContractError):
                Output(**dict(valid, **{field: bad}))

    def test_defaults_to_preliminary(self):
        self.assertEqual(Output("a.b", 1, "-").status, "preliminary")


class EnvelopeTest(unittest.TestCase):
    def test_round_trip(self):
        original = envelope(Output("a.b", 1, "m"), requests=(Request("x.y", "fire-protection", "needed"),))
        self.assertEqual(load_envelope(original.to_dict()), original)

    def test_duplicated_names_are_rejected(self):
        with self.assertRaises(ContractError):
            envelope(Output("a.b", 1, "m"), Output("a.b", 2, "m"))

    def test_revision_is_independent_of_order(self):
        first, second = Output("a.b", 1, "m"), Output("c.d", 2, "m")
        self.assertEqual(envelope(first, second).revision, envelope(second, first).revision)

    def test_hand_edited_value_is_detected(self):
        data = envelope(Output("a.b", 1, "m")).to_dict()
        data["outputs"][0]["value"] = 2
        with self.assertRaisesRegex(ContractError, "revision"):
            load_envelope(data)

    def test_other_major_version_is_rejected(self):
        data = envelope(Output("a.b", 1, "m")).to_dict()
        data["contract_version"] = "2.0"
        with self.assertRaisesRegex(ContractError, "version"):
            load_envelope(data)

    def test_malformed_data_is_rejected(self):
        with self.assertRaises(ContractError):
            load_envelope({"contract_version": "1.0"})

    def test_changes_are_listed(self):
        before = envelope(Output("a.b", 1, "m"), Output("c.d", 2, "m"))
        after = envelope(Output("a.b", 9, "m"), Output("c.d", 2, "m"), Output("e.f", 3, "m"))
        self.assertEqual(changed_outputs(before, after), ("a.b", "e.f"))
        self.assertEqual(changed_outputs(None, after), ())


if __name__ == "__main__":
    unittest.main()
