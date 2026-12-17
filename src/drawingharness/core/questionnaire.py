"""The questionnaire of a project: what the council needs from the user, answered in a form inside the project.

The experts of the council name the facts they cannot invent (a cable length, an earthing system) as questions.
The engine records them in ``<project>/questionnaire/questions.json``, writes a self-contained HTML form next to
it, and later copies the saved answers into the inputs of the project, checking each one. The folder belongs to the
end user: it is never versioned, and it holds no template, only data generated for that project.
"""
import json
import re
from datetime import date
from pathlib import Path

from drawingharness.core.project import QUESTIONNAIRE_FOLDER, Project
from drawingharness.core.errors import QuestionnaireError
from drawingharness.core.storage import read_json
from drawingharness.core.templating import render

FOLDER = QUESTIONNAIRE_FOLDER  # kept for those who import it; Project owns the name
QUESTIONS, ANSWERS, APPLIED, NOTES = "questions.json", "answers.json", "applied.json", "notes.json"
FORM_NAMES = {"es": "cuestionario.html", "en": "questionnaire.html"}
TYPES = ("number", "text", "choice", "list", "note")
OPEN, APPLIED_STATUS = "open", "applied"
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
FORMS = Path(__file__).parent / "forms"
KEEP_OUT = "*\n"  # the folder ignores itself, wherever the project lives


def _text(value, language):
    """A wording that is a text or one text per language."""
    if isinstance(value, dict):
        return value.get(language) or value.get("en") or next(iter(value.values()), "")
    return value or ""


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_options(raw):
    options = raw.get("options")
    if raw["type"] != "choice":
        return None
    if not isinstance(options, list) or len(options) < 2:
        raise QuestionnaireError(f"{raw['id']}: a choice needs at least two options")
    return [{"value": o, "label": o} if isinstance(o, str) else {"value": o["value"], "label": o.get("label", o["value"])}
            for o in options]


def _clean(raw):
    """One validated question, with the fields of the form."""
    if not isinstance(raw, dict):
        raise QuestionnaireError("each question is an object")
    for key in ("id", "label", "type", "expert"):
        if not raw.get(key):
            raise QuestionnaireError(f"{raw.get('id', '?')}: {key} is required")
    if not SLUG.match(raw["id"]):
        raise QuestionnaireError(f"{raw['id']}: the id is lower case letters, digits and hyphens")
    if raw["type"] not in TYPES:
        raise QuestionnaireError(f"{raw['id']}: type must be one of {', '.join(TYPES)}")
    if raw["type"] != "note" and not raw.get("path"):
        raise QuestionnaireError(f"{raw['id']}: an answer that is not a note needs the path of the input it fills")
    clean = {key: raw[key] for key in ("id", "label", "type", "expert", "path", "unit", "help", "why", "proposed",
                                       "source", "min", "max") if key in raw}
    clean["options"] = _check_options(raw)
    clean["status"] = OPEN
    return clean


def _directory(project_directory):
    return Project.questionnaire_directory(project_directory)


def recorded(project_directory):
    """The questions recorded for a project (None when it has none) and its saved answers: what ``show`` reports."""
    path = _directory(project_directory) / QUESTIONS
    return (read_json(path) if path.is_file() else None), _saved_answers(project_directory)


def _load_questions(project_directory):
    path = _directory(project_directory) / QUESTIONS
    return read_json(path) if path.is_file() else []


def _walk(node, keys, path):
    for key in keys:
        index = int(key) if isinstance(node, list) and key.isdigit() else key
        try:
            node = node[index]
        except (KeyError, IndexError, TypeError) as error:
            raise QuestionnaireError(f"{path}: this value is not in the inputs of the project") from error
    return node


def _locate(project_directory, path):
    """Input file, its content, the container of the value and its key, for ``module.section.name``."""
    module, *keys = path.split(".")
    file = Project.inputs_file(project_directory, module)
    if not keys or not file.is_file():
        raise QuestionnaireError(f"{path}: use <module>.<value path> of an input file of the project")
    data = read_json(file)
    container = _walk(data, keys[:-1], path)
    _walk(container, keys[-1:], path)
    last = int(keys[-1]) if isinstance(container, list) else keys[-1]
    return file, data, container, last


def add(project_directory, raw_questions):
    """Record the questions of the council. A known id is replaced and its status goes back to open."""
    if not isinstance(raw_questions, list) or not raw_questions:
        raise QuestionnaireError("give a list with at least one question")
    cleaned = [_clean(raw) for raw in raw_questions]
    for question in cleaned:
        if question.get("path"):
            _locate(project_directory, question["path"])
    known = {q["id"]: q for q in _load_questions(project_directory)}
    for question in cleaned:
        known[question["id"]] = question
    Project.write_questionnaire(project_directory, QUESTIONS, list(known.values()))
    Project.write_questionnaire_text(project_directory, ".gitignore", KEEP_OUT)
    return [q["id"] for q in cleaned]


def _localized(question, language):
    shown = {key: question[key] for key in ("id", "type", "expert", "path", "unit", "min", "max", "status")
             if key in question}
    for key in ("label", "help", "why", "proposed", "source"):
        if key in question:
            shown[key] = _text(question[key], language) if key != "proposed" else question[key]
    if question.get("options"):
        shown["options"] = [{"value": o["value"], "label": _text(o["label"], language)} for o in question["options"]]
    return shown


def _saved_answers(project_directory):
    path = _directory(project_directory) / ANSWERS
    return read_json(path) if path.is_file() else {}


def build(project_directory, language, project_name):
    """Write the HTML form with the questions and the answers already saved. Returns its path."""
    if language not in FORM_NAMES:
        raise QuestionnaireError(f"unsupported language {language!r}; available: {sorted(FORM_NAMES)}")
    questions = _load_questions(project_directory)
    if not questions:
        raise QuestionnaireError("there are no questions: the council records them first")
    data = {"project": project_name, "language": language, "answers": _saved_answers(project_directory),
            "questions": [_localized(q, language) for q in questions]}
    template = (FORMS / f"questionnaire.{language}.html").read_text(encoding="utf-8")
    script = (FORMS / "form.js").read_text(encoding="utf-8")
    page = render(template, {"DATA": json.dumps(data, ensure_ascii=False).replace("</", "<\\/"), "SCRIPT": script})
    return Project.write_questionnaire_text(project_directory, FORM_NAMES[language], page)


def _value(question, answer):
    """The answer checked against its question, or an error that names it."""
    name, kind = question["id"], question["type"]
    low, high = question.get("min"), question.get("max")
    if kind in ("text", "note"):
        if not isinstance(answer, str) or not answer.strip():
            raise QuestionnaireError(f"{name}: write a text")
        return answer.strip()
    if kind == "choice":
        if answer not in [o["value"] for o in question["options"]]:
            raise QuestionnaireError(f"{name}: choose one of the options")
        return answer
    numbers = answer if kind == "list" else [answer]
    if kind == "list" and (not isinstance(answer, list) or not answer):
        raise QuestionnaireError(f"{name}: give a list of numbers")
    for item in numbers:
        if not _number(item) or (low is not None and item < low) or (high is not None and item > high):
            raise QuestionnaireError(f"{name}: a number between {low} and {high} is needed")
    return answer


def _unanswered(answer):
    return answer is None or answer == "" or answer == []


def _assign(data, path, value):
    keys = path.split(".")[1:]
    container = _walk(data, keys[:-1], path)
    container[int(keys[-1]) if isinstance(container, list) else keys[-1]] = value


def apply(project_directory, given_answers=None):
    """Copy the saved answers into the inputs, after checking all of them. Returns the ids applied.

    ``given_answers`` are the answers of whoever collected them: they are saved first as this project's answers, so the
    collector never writes inside the hidden folder."""
    if given_answers is not None:
        if not isinstance(given_answers, dict):
            raise QuestionnaireError("the answers must be an object of question id and answer")
        Project.write_questionnaire(project_directory, ANSWERS, given_answers)
    answers = _saved_answers(project_directory)
    questions = {q["id"]: q for q in _load_questions(project_directory)}
    unknown = sorted(set(answers) - set(questions))
    if unknown:
        raise QuestionnaireError("answers without a question: " + ", ".join(unknown))
    given = {i: _value(questions[i], a) for i, a in answers.items() if not _unanswered(a)}
    files, notes = {}, {}
    for identifier, value in given.items():
        path = questions[identifier].get("path")
        if not path:
            notes[identifier] = value
            continue
        file = _locate(project_directory, path)[0]
        _assign(files.setdefault(path.split(".")[0], read_json(file)), path, value)
    return _store(project_directory, questions, given, files, notes)


def _store(project_directory, questions, given, files, notes):
    for module_id, data in files.items():
        Project.write_inputs(project_directory, module_id, data)
    folder = _directory(project_directory)
    if notes:
        kept = read_json(folder / NOTES) if (folder / NOTES).is_file() else {}
        Project.write_questionnaire(project_directory, NOTES, {**kept, **notes})
    for identifier in given:
        questions[identifier]["status"] = APPLIED_STATUS
    Project.write_questionnaire(project_directory, QUESTIONS, list(questions.values()))
    history = read_json(folder / APPLIED) if (folder / APPLIED).is_file() else []
    Project.write_questionnaire(project_directory, APPLIED, history + [{"date": date.today().isoformat(), "answers": given}])
    return list(given)


def counts(project_directory):
    """How many questions are open and how many already applied."""
    found = {OPEN: 0, APPLIED_STATUS: 0}
    for question in _load_questions(project_directory):
        found[question["status"]] += 1
    return found
