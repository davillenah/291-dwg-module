"""Filling the placeholders of a sheet: a field nobody gives stays blank, and values are escaped."""
import re
from html import escape

PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)\}")


def fill_fields(svg, values):
    """Replace every ``{key}`` of the sheet by its escaped value, or by nothing."""
    return PLACEHOLDER.sub(lambda m: escape(str(values.get(m.group(1), ""))), svg)
