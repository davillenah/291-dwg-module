"""Wording that depends on a project.

A template keeps the structure and the common text; any sentence that encodes a choice of one installation is a
``@@CLAUSE_<NAME>@@`` marker. The wording lives in ``output_text.clauses`` of the module inputs and may quote the
other markers of the report as ``{NAME}``.
"""
from drawingharness.core.errors import ParameterError

PREFIX = "CLAUSE_"


def _fill(text, markers, label):
    try:
        return text.format_map(markers)
    except (KeyError, IndexError, ValueError) as error:
        raise ParameterError(f"clause {label}: unknown or malformed field {error}") from error


def render(clauses, markers):
    """Markers of every clause; a list becomes a bulleted list."""
    rendered = {}
    for name, wording in clauses.items():
        if isinstance(wording, str):
            rendered[PREFIX + name.upper()] = _fill(wording, markers, name)
        else:
            rendered[PREFIX + name.upper()] = "\n".join(f"- {_fill(item, markers, name)}" for item in wording)
    return rendered


def with_clauses(raw_inputs, markers):
    """The markers of a module plus those of the clauses declared in its inputs."""
    clauses = raw_inputs.get("output_text", {}).get("clauses", {})
    return {**markers, **render(clauses, markers)}
