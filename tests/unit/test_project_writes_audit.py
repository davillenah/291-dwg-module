"""Writes: project data (inputs, project file, translations, pending list, decisions, questionnaire data) is written only by
``Project``. The three modules that used to write it (feedback, questionnaire, scaffold) write nothing by themselves any more.
Every other file that writes is listed with the row of the migration matrix it belongs to; a new writer fails the test until
someone decides what it writes.
"""
import re
import unittest
from pathlib import Path

SOURCE = next(p for p in (Path(__file__).resolve().parents[2] / "src").iterdir() if p.is_dir() and not p.name.endswith("egg-info"))
WRITES = re.compile(r"\bwrite_json\(|\bwrite_text\(|\.write_text\(|\.write_bytes\(|\.unlink\(|\brmtree\(|shutil\.(move|copy\w*)\(|\bcopytree\("
                    r"|os\.replace\(|\.rename\(|\.mkdir\(|\bopen\([^)]*[\"'][wax]")
IMPORT_OR_COMMENT = re.compile(r"^\s*(from|import)\s|^\s*#")

MUST_WRITE_NOTHING = ("core/feedback.py", "core/questionnaire.py", "core/scaffold.py")
WRITERS = {
    "cli.py": "regenerates the input schemas shipped with the harness, not data of a project",
    "core/council.py": "proposals and decisions of the council (H-13)",
    "core/derived_cache.py": "cache of derived values (H-18)",
    "core/exporting.py": "exports of the 3D model (H-17)",
    "core/handover.py": "handoff envelope for another discipline (H-08)",
    "core/job.py": "drawing sheets published in the job folder, PDF and DWG (CHG-033), not data of a project",
    "core/hidden.py": "creates and hides the folder of the harness (H-03)",
    "core/migration.py": "moves an old project into the hidden folder (H-16)",
    "core/pipeline.py": "build folder of each run (H-09, H-07)",
    "core/publishing.py": "delivery folders (H-10)",
    "core/services.py": "cache of web responses (H-18)",
    "core/simulation.py": "numbered simulation folders (H-14)",
    "core/storage.py": "the writer functions themselves",
    "knowledge/library.py": "private library of standards, not a project",
    "knowledge/repository.py": "knowledge base of the harness, not a project",
}


def writers():
    found = {}
    for file in sorted(SOURCE.rglob("*.py")):
        relative = file.relative_to(SOURCE).as_posix()
        if relative == "core/project.py" or relative.startswith(("modules/", "shared/")):
            continue
        count = sum(1 for line in file.read_text(encoding="utf-8").splitlines()
                    if WRITES.search(line) and not IMPORT_OR_COMMENT.match(line))
        if count:
            found[relative] = count
    return found


class OnlyProjectWritesProjectData(unittest.TestCase):
    def test_feedback_questionnaire_and_scaffold_write_nothing_by_themselves(self):
        self.assertEqual([], sorted(set(writers()) & set(MUST_WRITE_NOTHING)))

    def test_every_other_writer_is_known(self):
        self.assertEqual([], sorted(set(writers()) - set(WRITERS)))


if __name__ == "__main__":
    unittest.main()
