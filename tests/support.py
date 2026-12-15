"""Shared fixtures."""
import copy
import json
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PROJECT = ROOT / "projects" / "reference-project"
GOLDEN = ROOT / "tests" / "golden" / "files"
GOLDEN_EN = ROOT / "tests" / "golden" / "files-en"
MODULES = ("design-basis", "architecture-recognition", "single-line-diagram", "multi-line-diagram", "room-plan", "cable-routing", "clash-detection", "sheet-list", "transmittal")  # the modules of the examples, in pipeline order; filled as modules are ported
EXAMPLES = ROOT / "examples"


def require_reference_project():
    """Project data is private and not versioned: tests that need it are skipped without it."""
    if not (REFERENCE_PROJECT / "project.json").is_file():
        raise unittest.SkipTest("reference project not available")


def raw_inputs(module_id):
    """A private copy of the reference inputs, safe to modify in a test."""
    require_reference_project()
    path = REFERENCE_PROJECT / "inputs" / f"{module_id}.json"
    return copy.deepcopy(json.loads(path.read_text(encoding="utf-8")))


def copy_project(destination):
    require_reference_project()
    target = Path(destination) / "project"
    shutil.copytree(REFERENCE_PROJECT, target, ignore=shutil.ignore_patterns("build", "simulaciones", "simulations"))
    edit_json(target / "project.json", lambda d: d.update(publish={}))
    return target


def edit_json(path, change):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    change(data)
    Path(path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
