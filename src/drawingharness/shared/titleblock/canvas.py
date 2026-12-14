"""A canvas collects SVG elements into named groups; builders draw on it and never format a whole document."""
from html import escape


class Canvas:
    """Groups of SVG markup. Text height is a capital height (IRAM 4503); the font size follows from the ratio."""

    def __init__(self, cap_height_ratio):
        self.ratio = cap_height_ratio
        self.groups = {}

    def _add(self, group, markup):
        self.groups.setdefault(group, []).append(markup)

    def line(self, group, x1, y1, x2, y2, pen):
        self._add(group, f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke-width="{pen}"/>')

    def rect(self, group, x, y, w, h, pen):
        self._add(group, f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="none" stroke-width="{pen}"/>')

    def circle(self, group, cx, cy, radius, pen):
        self._add(group, f'<circle cx="{cx:g}" cy="{cy:g}" r="{radius:g}" fill="none" stroke-width="{pen}"/>')

    def polygon(self, group, points, pen=None, filled=False):
        text = " ".join(f"{x:g},{y:g}" for x, y in points)
        style = 'fill="#000" stroke="none"' if filled else f'fill="none" stroke-width="{pen}"'
        self._add(group, f'<polygon points="{text}" {style}/>')

    def text(self, group, x, y, content, height, anchor="start", key=None, rotation=0, bold=False):
        """Text with its baseline at (x, y). A ``key`` makes it a placeholder ``{key}`` filled later."""
        shown = f"{{{key}}}" if key else escape(content)
        parts = [f'<text stroke="none" x="{x:g}" y="{y:g}" font-size="{height / self.ratio:.3f}"']
        parts.append(f' text-anchor="{anchor}"' if anchor != "start" else "")
        parts.append(f' data-key="{key}"' if key else "")
        parts.append(f' transform="rotate({rotation} {x:g} {y:g})"' if rotation else "")
        parts.append(' font-weight="bold"' if bold else "")
        self._add(group, "".join(parts) + f">{shown}</text>")

    def take(self, *names):
        """Remove and return the named groups (missing ones are empty)."""
        return {name: self.groups.pop(name, []) for name in names}
