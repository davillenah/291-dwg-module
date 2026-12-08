"""Rewrites the golden files from the current output. Run on purpose, then review the diff."""
import shutil
import tempfile

import tests  # noqa: F401  (adds the sources to the path)
from drawingharness.core.pipeline import Pipeline
from drawingharness.core.project import Project
from drawingharness.core.registry import Registry
from drawingharness.core.services import OfflineTransport
from tests.support import GOLDEN, GOLDEN_EN, MODULES, copy_project


def main():
    with tempfile.TemporaryDirectory() as directory:
        project = Project.load(copy_project(directory))
        Pipeline(project, Registry.discover(), draw_figures=False, transport=OfflineTransport()).run()
        for module in MODULES:
            (GOLDEN / module).mkdir(parents=True, exist_ok=True)
            for name in ("report.md", "results.json", "outputs.json"):
                shutil.copy(project.build_path / module / name, GOLDEN / module / name)
        Pipeline(project, Registry.discover(), draw_figures=False, transport=OfflineTransport(),
                 report_language="en").run()
        for module in MODULES:
            (GOLDEN_EN / module).mkdir(parents=True, exist_ok=True)
            shutil.copy(project.build_path / "en" / module / "report.md", GOLDEN_EN / module / "report.md")
    print("golden files updated")


if __name__ == "__main__":
    main()
