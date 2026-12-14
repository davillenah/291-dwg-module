"""Design parameters of the drawing basis. Every value is declared by the project: nothing has a default."""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader

UNITS = ("mm", "m")
TITLE_BLOCK_FIELDS = ("company", "drawn_by", "checked_by", "approved_by", "revision", "status", "issue_date")


@dataclass(frozen=True)
class Parameters:
    identity: dict
    sheet_format: str
    modifications_list: bool
    scale_denominator: float
    units: str
    disciplines: tuple
    title_block: dict


def _choice(reader, key, options):
    value = reader.text(key)
    if value not in options:
        raise ParameterError(f"{reader._where(key)}: use one of {', '.join(options)}")
    return value


def _flag(reader, key):
    value = reader.raw(key)
    if not isinstance(value, bool):
        raise ParameterError(f"{reader._where(key)}: use true or false")
    return value


def identity(root):
    """Client, site and locality are optional text: the reports show a dash when they are not given."""
    if root.raw("project", None) is None:
        return {}
    reader = root.section("project")
    return {key: reader.text(key) for key in ("client", "site", "locality") if reader.raw(key, None) is not None}


def disciplines(root, known):
    """Disciplines in scope, each one of the catalogue and listed once."""
    found = root.raw("disciplines")
    if not isinstance(found, list) or not found or not all(isinstance(d, str) for d in found):
        raise ParameterError("design-basis.disciplines: expected a non-empty list of names")
    unknown = sorted(set(found) - set(known))
    if unknown or len(set(found)) != len(found):
        raise ParameterError(f"design-basis.disciplines: unknown or repeated ({', '.join(unknown) or 'repeated'}); use {', '.join(known)}")
    return tuple(found)


def title_block(root):
    reader = root.section("title_block")
    return {key: reader.text(key) for key in TITLE_BLOCK_FIELDS}


def parse(raw, formats, known_disciplines):
    """``formats`` and ``known_disciplines`` come from the standards data and the style catalogue."""
    root = ParameterReader(raw, "design-basis")
    sheet = root.section("sheet")
    return Parameters(identity(root), _choice(sheet, "format", formats), _flag(sheet, "modifications_list"),
                      root.number("scale_denominator", minimum=1), _choice(root, "units", UNITS),
                      disciplines(root, known_disciplines), title_block(root))
