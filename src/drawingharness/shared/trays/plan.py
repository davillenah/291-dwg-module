"""How a cable tray looks from above (plan view), as lines.

A tray is a path (its axis) with a width. Five kinds: `ladder` (two side rails with their return lip, and rungs),
`perforated` (a floor with slots between the rails), `solid` (a plain floor), `wire-mesh` and `channel` (a U channel, no
return lip). Every kind shows a joint at each section length, and bends with the inside radius of the catalogue.
"""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays.path import across, along, fillet_path, stations

KINDS = ("ladder", "perforated", "solid", "wire-mesh", "channel")


@dataclass(frozen=True)
class TraySizes:
    """Drawing sizes of a tray line, in drawing units. They come from the project or its catalogue, never from here."""
    lip: float  # return lip of a rail
    rung_pitch: float
    rung_width: float
    slot_pitch: float
    slot_length: float
    wire_pitch: float
    radius: float  # inside bend radius
    joint_pitch: float  # length of one section
    support_spacing: float = 0.0
    support_channel: float = 0.0  # depth of the bar of a trapeze hanger
    support_overhang: float = 0.0  # bar beyond each side of the tray
    support_rod: float = 0.0  # diameter of a threaded rod


def _rails(path, half, lip, with_lip=True):
    """The two side rails: each is its outer edge and, when the kind has one, the edge of its return lip."""
    lines = []
    for d in (half, -half):
        lines += along(path, d)
        if with_lip:
            lines += along(path, d - lip * (1 if d > 0 else -1))
    return lines


def _ladder(path, half, sizes):
    lines = _rails(path, half, sizes.lip)
    reach = half - sizes.lip
    for point, u in stations(path, sizes.rung_pitch):
        for off in (-sizes.rung_width / 2, sizes.rung_width / 2):
            shifted = (point[0] + u[0] * off, point[1] + u[1] * off)
            lines.append(across(shifted, u, -reach, reach))
    return lines


def _slots(path, half, sizes):
    lines = []
    for point, u in stations(path, sizes.slot_pitch):
        h = sizes.slot_length / 2
        for d in (-half / 2, half / 2):
            lines.append(((point[0] - u[0] * h - u[1] * d, point[1] - u[1] * h + u[0] * d),
                          (point[0] + u[0] * h - u[1] * d, point[1] + u[1] * h + u[0] * d)))
    return lines


def _mesh(path, half, sizes):
    lines = [ln for d in (half, -half, -half / 2, 0.0, half / 2) for ln in along(path, d)]
    return lines + [across(point, u, -half, half) for point, u in stations(path, sizes.wire_pitch)]


def _body(kind, path, half, sizes):
    if kind == "ladder":
        return _ladder(path, half, sizes)
    if kind == "perforated":
        return _rails(path, half, sizes.lip) + _slots(path, half, sizes)
    if kind == "solid":
        return _rails(path, half, sizes.lip)
    if kind == "channel":
        return _rails(path, half, sizes.lip, with_lip=False)
    return _mesh(path, half, sizes)


def check_kind(kind):
    if kind not in KINDS:
        raise ParameterError(f"tray kind {kind!r} is unknown; use one of: {', '.join(KINDS)}")


def tray_lines(points, kind, width, sizes):
    """The lines of one tray: `points` is its axis, `width` its clear width.

    The radius of the catalogue is the inside one, so the axis bends with the radius plus half the width.
    """
    check_kind(kind)
    path = fillet_path(points, sizes.radius + width / 2)
    half = width / 2
    joints = [across(point, u, -half, half) for point, u in stations(path, sizes.joint_pitch)]
    return _body(kind, path, half, sizes) + joints


def support_shapes(points, width, sizes):
    """The trapeze hangers seen from above, one every `support_spacing`.

    Each is a bar (`support_channel` deep, the tray width plus `support_overhang` on each side) with a threaded rod at
    each end. Returns {"lines": [(a, b)], "circles": [(centre, radius)]}.
    """
    if sizes.support_spacing <= 0:
        raise ParameterError("tray support_spacing must be greater than 0 to draw the supports")
    path = fillet_path(points, sizes.radius + width / 2)
    half = width / 2 + sizes.support_overhang
    lines, circles = [], []
    for point, u in stations(path, sizes.support_spacing):
        a, b = across(point, u, -half, half)
        d = sizes.support_channel / 2
        corners = [(a[0] - u[0] * d, a[1] - u[1] * d), (b[0] - u[0] * d, b[1] - u[1] * d),
                   (b[0] + u[0] * d, b[1] + u[1] * d), (a[0] + u[0] * d, a[1] + u[1] * d)]
        lines += [(corners[i], corners[(i + 1) % 4]) for i in range(4)]
        circles += [(a, sizes.support_rod / 2), (b, sizes.support_rod / 2)]
    return {"lines": lines, "circles": circles}
