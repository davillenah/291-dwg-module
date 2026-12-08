"""Strict marker substitution. Templates are only ever read."""
import re

from drawingharness.core.errors import TemplateError

MARKER = re.compile(r"@@(\w+)@@")


def markers_in(text):
    """Names of the markers present in a template."""
    return set(MARKER.findall(text))


def render(template, values):
    """Replace every marker. Fails, listing them, if any marker has no value.

    Line endings of the template are preserved. Values without a marker are allowed, so that
    the owner of a template can remove content without touching any code.
    """
    missing = sorted(markers_in(template) - set(values))
    if missing:
        raise TemplateError("template markers without a value: " + ", ".join(missing))
    newline = "\r\n" if "\r\n" in template else "\n"
    text = MARKER.sub(lambda match: str(values[match.group(1)]), template.replace("\r\n", "\n"))
    return text.replace("\n", newline)
