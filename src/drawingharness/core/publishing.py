"""Copies generated results to the documents the project owner reads. Templates are never targets."""
import json
import shutil
from pathlib import Path

from drawingharness.core.errors import HarnessError
from drawingharness.core.hidden import INTERNAL
from drawingharness.core.language import DEFAULT

MANIFEST_FOLDER = "published"  # inside the hidden folder: what the harness itself copied to each assets folder


def _target(project, relative, language):
    """Translated documents go to a ``<language>`` folder beside the original ones."""
    path = (project.directory / relative).resolve()
    return path if language == DEFAULT else path.parent / language / path.name


def published_targets(project, module_id, language=DEFAULT):
    """The documents and records a module publishes outside the project build."""
    targets = project.publish.get(module_id) or {}
    return [_target(project, targets[key], language) for key in ("report", "record")
            if key in targets and (key == "report" or language == DEFAULT)]


def _manifest_path(project, module_id, language):
    return project.directory / INTERNAL / MANIFEST_FOLDER / f"{module_id}.{language}.json"


def _remove_stale(destination, manifest_path, current):
    """Delete files a previous publish wrote that the new build no longer has; user files are never touched."""
    if manifest_path.is_file():
        for name in json.loads(manifest_path.read_text(encoding="utf-8")):
            old = destination / name
            if name not in current and old.is_file():
                old.unlink()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(sorted(current)), encoding="utf-8")


def publish(project, module_id, build_directory, template, language=DEFAULT):
    """Copy report, record and figures to the paths listed under ``publish`` in project.json."""
    targets = project.publish.get(module_id)
    if not targets:
        return []
    written = []
    for source_name, key in (("report.md", "report"), ("results.json", "record")):
        if key in targets and (key == "report" or language == DEFAULT):
            target = _target(project, targets[key], language)
            if target == Path(template).resolve() or target.name.startswith("Plantilla-"):
                raise HarnessError(f"refusing to publish over a template: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(build_directory / source_name, target)
            written.append(target)
    if "assets" in targets:
        destination = _target(project, targets["assets"], language)
        source = build_directory / "assets"
        current = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
        _remove_stale(destination, _manifest_path(project, module_id, language), current)
        shutil.copytree(source, destination, dirs_exist_ok=True)
        written.append(destination)
    return written
