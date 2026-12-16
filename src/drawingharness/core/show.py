"""What this harness tells about a project of its own, read-only.

Whoever coordinates asks through the command line (``show``) and never opens the project's files: where this harness keeps
them is its own business.
"""
from pathlib import Path

from drawingharness.core import questionnaire
from drawingharness.core.errors import ProjectError
from drawingharness.core.project import PROJECT_FILE, Project
from drawingharness.core.storage import read_json

SUBJECTS = ("project", "questions", "answers", "requests")


def read(subject, directory):
    """The JSON-able answer about ``subject``; ``None`` means this harness has nothing of that kind for the project."""
    directory = Path(directory)
    return {"project": _project, "questions": _questions, "answers": _answers, "requests": _requests}[subject](directory)


def _project(directory):
    file = directory / PROJECT_FILE
    if not file.is_file():
        raise ProjectError(f"{directory.resolve()} is not a project: {file} does not exist")
    data = read_json(file)
    if not isinstance(data, dict):
        raise ProjectError(f"{file}: the project file must be a JSON object")
    return {"id": data.get("id"), "discipline": data.get("discipline")}


def _questions(directory):
    path = directory / questionnaire.FOLDER / questionnaire.QUESTIONS
    return read_json(path) if path.is_file() else None


def _answers(directory):
    path = directory / questionnaire.FOLDER / questionnaire.ANSWERS
    return read_json(path) if path.is_file() else None


def _requests(directory):
    """Every distinct request of the last run, as ``{"discipline": ..., "requests": [...]}``."""
    _project(directory)
    path = Project.load(directory).build_path / "exchange.json"
    if not path.is_file():
        return None
    data = read_json(path)
    envelopes = data["modules"] if isinstance(data.get("modules"), list) else [data]
    seen, found = set(), []
    for item in envelopes:
        for request in item.get("requests") or []:
            key = (request.get("name"), request.get("from_discipline"))
            if key not in seen:
                seen.add(key)
                found.append(request)
    return {"discipline": data.get("discipline", ""), "requests": found}
