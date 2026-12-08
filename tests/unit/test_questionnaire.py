"""The questionnaire: questions of the council, the form, and the answers copied into the inputs."""
import json
import tempfile
import unittest
from pathlib import Path

from drawingharness.core import questionnaire as q
from drawingharness.core.errors import QuestionnaireError


def question(**extra):
    base = {"id": "feeder-length", "label": {"es": "Largo", "en": "Length"}, "type": "number", "expert": "ongrid",
            "path": "ac-design.feeder.length_m", "unit": "m", "min": 1, "max": 500}
    return {**base, **extra}


class QuestionnaireTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        (self.project / "inputs").mkdir()
        data = {"feeder": {"length_m": None, "cables": [{"section_mm2": None}]}, "other": 1}
        (self.project / "inputs" / "ac-design.json").write_text(json.dumps(data), encoding="utf-8")

    def answer(self, values):
        (self.project / q.FOLDER / q.ANSWERS).write_text(json.dumps(values), encoding="utf-8")

    def inputs(self):
        return json.loads((self.project / "inputs" / "ac-design.json").read_text(encoding="utf-8"))

    def test_questions_are_recorded_and_the_folder_ignores_itself(self):
        q.add(self.project, [question()])
        self.assertEqual(q.counts(self.project), {"open": 1, "applied": 0})
        self.assertEqual((self.project / q.FOLDER / ".gitignore").read_text(), "*\n")

    def test_a_path_outside_the_inputs_is_refused(self):
        with self.assertRaises(QuestionnaireError):
            q.add(self.project, [question(path="ac-design.feeder.nothing.deeper")])
        with self.assertRaises(QuestionnaireError):
            q.add(self.project, [question(path="missing-module.value")])

    def test_invalid_questions_are_refused(self):
        for bad in (question(type="date"), question(id="Bad Id"), question(path=None), question(type="choice")):
            with self.subTest(bad=bad), self.assertRaises(QuestionnaireError):
                q.add(self.project, [bad])

    def test_the_form_holds_both_questions_and_saved_answers(self):
        q.add(self.project, [question()])
        self.answer({"feeder-length": 25})
        for language in ("es", "en"):
            page = q.build(self.project, language, "demo").read_text(encoding="utf-8")
            self.assertIn('"feeder-length"', page)
            self.assertNotIn("@@", page)
        self.assertIn("Largo", (self.project / q.FOLDER / "cuestionario.html").read_text(encoding="utf-8"))

    def test_answers_reach_the_inputs_once_checked(self):
        q.add(self.project, [question(), question(id="section", path="ac-design.feeder.cables.0.section_mm2",
                                                    min=None, max=None)])
        self.answer({"feeder-length": 25, "section": 35})
        self.assertEqual(q.apply(self.project), ["feeder-length", "section"])
        data = self.inputs()
        self.assertEqual((data["feeder"]["length_m"], data["feeder"]["cables"][0]["section_mm2"]), (25, 35))
        self.assertEqual(q.counts(self.project), {"open": 0, "applied": 2})

    def test_one_wrong_answer_changes_nothing(self):
        q.add(self.project, [question(), question(id="other", path="ac-design.other", min=None, max=None)])
        self.answer({"feeder-length": 9000, "other": 3})
        with self.assertRaises(QuestionnaireError):
            q.apply(self.project)
        self.assertIsNone(self.inputs()["feeder"]["length_m"])

    def test_choices_lists_and_notes(self):
        q.add(self.project, [question(id="system", type="choice", options=["TN-S", "TT"], path="ac-design.other"),
                             question(id="note-one", type="note", path=None)])
        self.answer({"system": "IT"})
        with self.assertRaises(QuestionnaireError):
            q.apply(self.project)
        self.answer({"system": "TT", "note-one": " the tower is 20 m west "})
        q.apply(self.project)
        self.assertEqual(self.inputs()["other"], "TT")
        notes = json.loads((self.project / q.FOLDER / q.NOTES).read_text(encoding="utf-8"))
        self.assertEqual(notes, {"note-one": "the tower is 20 m west"})

    def test_an_answer_without_a_question_is_refused(self):
        q.add(self.project, [question()])
        self.answer({"ghost": 1})
        with self.assertRaises(QuestionnaireError):
            q.apply(self.project)

    def test_a_replaced_question_opens_again(self):
        q.add(self.project, [question()])
        self.answer({"feeder-length": 25})
        q.apply(self.project)
        q.add(self.project, [question()])
        self.assertEqual(q.counts(self.project)["open"], 1)


if __name__ == "__main__":
    unittest.main()
