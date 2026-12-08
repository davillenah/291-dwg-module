"""Reusable wording: a project picks options instead of writing every clause.

A module may ship ``clauses.<language>.json``: a ``base`` set plus groups of alternative options. The inputs choose
one option per group in ``clause_options``; wording given in ``output_text.clauses`` replaces the composed clause.
"""
from drawingharness.core.errors import ParameterError
from drawingharness.core.storage import read_json

BASE = "base"
CHOICES = "clause_options"


def compose(library, choices, label):
    """Fragments are appended in the order of the groups: texts are joined, lists are extended."""
    groups = [name for name in library if name != BASE]
    unknown = sorted(set(choices) - set(groups))
    if unknown or set(groups) - set(choices):
        raise ParameterError(f"{label}.{CHOICES}: choose exactly one option for each of {', '.join(groups)}")
    clauses = {name: list(v) if isinstance(v, list) else v for name, v in library[BASE].items()}
    for group in groups:
        options = library[group]
        if choices[group] not in options:
            raise ParameterError(f"{label}.{CHOICES}.{group}: use one of {', '.join(options)}")
        for name, fragment in options[choices[group]].items():
            clauses[name] = clauses[name] + fragment if name in clauses else fragment
    return clauses


def apply(raw, directory, language, label):
    """The inputs with ``output_text.clauses`` completed from the library of the module."""
    if CHOICES not in raw:
        return raw
    path = directory / f"clauses.{language}.json"
    if not path.is_file():
        raise ParameterError(f"{label}: there is no clause library for {language!r}")
    text = dict(raw.get("output_text", {}))
    text["clauses"] = {**compose(read_json(path), raw[CHOICES], label), **text.get("clauses", {})}
    return {**raw, "output_text": text}
