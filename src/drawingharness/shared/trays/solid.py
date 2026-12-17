"""Trays as 3D meshes swept along the 3D path of a run. Pure geometry in any one unit (metres in the library).

`path3d` turns a run (points x, y, z) into the path of its axis: corners in plan rounded by `radius` and changes of
height by `vertical_radius`, so a tray that climbs, crosses over another and comes down is one smooth path.
`tray_mesh` builds a tray of any kind along it (ladder, perforated, solid, wire-mesh, channel), `reducer_mesh` a
reducer and `cover_mesh` a cover. A mesh is {"vertices": [[x, y, z]], "faces": [[i, j, k, l]]} (a triangle has three).

The sizes `p` of a tray, all optional except those its kind uses: `rail` (sheet), `rung`, `rung_thick`, `rung_pitch`
(ladder); `foot`, `curl`, `lip`, `jog` (section of a cold-formed rail); `slot_pitch`, `slot`, `slot_height` (side slots
and floor slots); `floor_margin`, `hole_pitch`, `hole` (perforated floor); `wire`, `wire_pitch`; `cover`, `cover_wide`,
`cover_wide_from`; `joint` and `bolt` (bolts of the joints).
"""
import math

from drawingharness.shared.trays.path import fillet_path
from drawingharness.shared.trays.plan import check_kind

TOLERANCE = 1e-9


def _dedupe3(points):
    return [p for i, p in enumerate(points) if i == 0 or math.dist(p, points[i - 1]) > TOLERANCE]


def _z_at(profile, s):
    for (s0, z0), (s1, z1) in zip(profile, profile[1:]):
        if s <= s1 + TOLERANCE:
            return z0 if s1 - s0 < 1e-12 else z0 + (z1 - z0) * min(max((s - s0) / (s1 - s0), 0.0), 1.0)
    return profile[-1][1]


def _profile(run, vertical_radius, links=8):
    """(distance walked in plan, height) of the run, with the changes of height rounded by `vertical_radius`."""
    walked, profile = 0.0, []
    for i, p in enumerate(run):
        if i:
            walked += math.dist(run[i - 1][:2], p[:2])
        profile.append((walked, p[2]))
    return fillet_path(profile, vertical_radius, links) if vertical_radius > 0 else profile


def _point_at(plan, marks, s):
    """The point of the plan path at distance `s` (`marks` holds the distance of every vertex)."""
    for i in range(len(plan) - 1):
        if s <= marks[i + 1] + TOLERANCE:
            span = marks[i + 1] - marks[i]
            t = 0.0 if span < 1e-12 else (s - marks[i]) / span
            return (plan[i][0] + (plan[i + 1][0] - plan[i][0]) * t, plan[i][1] + (plan[i + 1][1] - plan[i][1]) * t)
    return plan[-1]


def path3d(run, radius, vertical_radius, links=8):
    """The axis of a run as 3D points: plan corners rounded by `radius`, height changes by `vertical_radius` in
    `links` straight stretches (an articulated bend of a catalogue has 5)."""
    plan = fillet_path([p[:2] for p in run], radius)
    profile = _profile(run, vertical_radius, links)
    marks = [0.0]
    for a, b in zip(plan, plan[1:]):
        marks.append(marks[-1] + math.dist(a, b))
    scale = profile[-1][0] / (marks[-1] or 1.0)
    marks = [m * scale for m in marks]
    stops = sorted(set(marks) | {s for s, _ in profile})  # every vertex of the plan and every bend of the profile
    return _dedupe3([(*_point_at(plan, marks, s), _z_at(profile, s)) for s in stops])


def frame(a, b):
    """Unit vectors along the stretch, to its left (horizontal) and up (across both)."""
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d, (b[2] - a[2]) / d)
    h = math.hypot(u[0], u[1])
    n = (-u[1] / h, u[0] / h, 0.0) if h > TOLERANCE else (0.0, 1.0, 0.0)
    v = (u[1] * n[2] - u[2] * n[1], u[2] * n[0] - u[0] * n[2], u[0] * n[1] - u[1] * n[0])
    return u, n, v


def _miters(path):
    """The lateral vector at each vertex, scaled so the rails of two neighbouring stretches meet at a mitre."""
    sides = [frame(a, b)[1] for a, b in zip(path, path[1:]) if math.dist(a, b) > TOLERANCE]
    if len(sides) != len(path) - 1:
        return [sides[0] if sides else (0.0, 1.0, 0.0)] * len(path)  # a path with a repeated point: no mitre
    out = [sides[0]]
    for n1, n2 in zip(sides, sides[1:]):
        k = 1 + sum(x * y for x, y in zip(n1, n2))
        out.append(tuple((x + y) / k for x, y in zip(n1, n2)) if k > 1e-6 else n1)
    return out + [sides[-1]]


def box(vertices, faces, centre, axes, size):
    """A box with the given centre, the three unit axes and the full size along each."""
    base = len(vertices)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                vertices.append([centre[k] + axes[0][k] * sx * size[0] / 2 + axes[1][k] * sy * size[1] / 2
                                 + axes[2][k] * sz * size[2] / 2 for k in range(3)])
    for quad_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        faces.append([base + i for i in quad_])


def sheet(vertices, faces, corners, direction, thick):
    """A plate: the four `corners` and the same moved `thick` along the unit vector `direction`, with six faces."""
    base = len(vertices)
    vertices.extend([list(c) for c in corners])
    vertices.extend([[c[k] + direction[k] * thick for k in range(3)] for c in corners])
    faces.append([base, base + 1, base + 2, base + 3])
    faces.append([base + 7, base + 6, base + 5, base + 4])
    for i in range(4):
        j = (i + 1) % 4
        faces.append([base + i, base + j, base + 4 + j, base + 4 + i])


def quad(vertices, faces, corners):
    base = len(vertices)
    vertices.extend([list(c) for c in corners])
    faces.append([base, base + 1, base + 2, base + 3])


def rail_section(depth, foot, curl, lip=0.0, jog=0.0):
    """The centre line of a cold-formed rail as (inward, height above the bottom) pairs.

    The bottom foot turned in (with its return `lip` up when given), the web, and over the top `curl` of the height the
    S fold (`jog` deep) and the rolled hook. With no `lip` and no `jog` it is the plain C: foot, web and a small roll.
    """
    if not jog:
        return [(foot, 0.0), (0.0, 0.0), (0.0, depth - curl), (curl / 3, depth - curl / 3), (curl, depth),
                (curl * 1.4, depth - curl / 3)]
    z = depth - curl
    hook = [(0.0, z), (jog, z + 0.27 * curl), (0.25 * jog, z + 0.5 * curl), (0.5 * jog, z + 0.78 * curl),
            (2.0 * jog, depth), (3.2 * jog, depth - 0.1 * curl), (3.6 * jog, depth - 0.3 * curl),
            (2.9 * jog, depth - 0.38 * curl)]
    return ([(foot, lip)] if lip else []) + [(foot, 0.0), (0.0, 0.0)] + hook


def _miter_offsets(section, half):
    """For each point of an open polyline, the vector that moves it `half` to its left (mitred, capped at folds)."""
    count = len(section)
    normals = []
    for (x0, y0), (x1, y1) in zip(section, section[1:]):
        length = math.hypot(x1 - x0, y1 - y0) or 1.0
        normals.append((-(y1 - y0) / length, (x1 - x0) / length))
    offsets = []
    for i in range(count):
        a, b = normals[max(i - 1, 0)], normals[min(i, count - 2)]
        k = half / max(1.0 + a[0] * b[0] + a[1] * b[1], 0.4)
        offsets.append(((a[0] + b[0]) * k, (a[1] + b[1]) * k))
    return offsets


def rail_outline(section, thick):
    """The closed outline of a rail `thick` thick whose centre line is `section`."""
    off = _miter_offsets(section, thick / 2)
    left = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(section, off)]
    right = [(x - dx, y - dy) for (x, y), (dx, dy) in zip(section, off)]
    return left + right[::-1]


def _web_pieces(length, pitch, slot, mid, slot_height, top):
    pieces, at = [], 0.0
    while at < length - TOLERANCE:
        end = min(at + pitch - slot, length)
        pieces.append((at, end, 0.0, top))
        if end < length - TOLERANCE:
            stop = min(end + slot, length)
            pieces += [(end, stop, 0.0, mid), (end, stop, mid + slot_height, top)]
        at = end + slot
    return pieces


def _web(vertices, faces, a, length, axes, lateral, depth, p):
    """The web of a rail from `a` along its length, with the side slots left open."""
    u, n, v = axes
    top = depth - p["curl"]
    mid = (top - p["slot_height"]) / 2
    for s0, s1, h0, h1 in _web_pieces(length, p["slot_pitch"], p["slot"], mid, p["slot_height"], top):
        centre = tuple(a[k] + u[k] * (s0 + s1) / 2 + n[k] * lateral + v[k] * ((h0 + h1) / 2 - depth / 2) for k in range(3))
        box(vertices, faces, centre, axes, (s1 - s0, p["rail"], h1 - h0))


def _rail_points(ends, leans, v, side, section, depth):
    return [[end[k] + lean[k] * (side * wide / 2 - side * inward) + v[k] * (height - depth / 2) for k in range(3)]
            for (end, wide), lean in zip(ends, leans) for inward, height in section]


def rail(vertices, faces, a, b, axes, side, width, depth, p, width_b=None, ns=None):
    """A rail as a sheet swept along a..b, with its side slots; with `width_b` it leans from `width` to `width_b`."""
    n, v = axes[1], axes[2]
    section = rail_section(depth, p["foot"], p["curl"], p.get("lip", 0.0), p.get("jog", 0.0))
    outline = rail_outline(section, p["rail"])
    base = len(vertices)
    slotted = "slot" in p and width_b is None
    ends = ((a, width), (b, width if width_b is None else width_b))
    vertices.extend(_rail_points(ends, ns or (n, n), v, side, outline, depth))
    count = len(outline)
    web = section.index((0.0, 0.0))
    skipped = {web, count - 2 - web} if slotted else set()
    for i in range(count):
        if i not in skipped:
            j = (i + 1) % count
            faces.append([base + i, base + j, base + count + j, base + count + i])
    if slotted:
        _web(vertices, faces, a, math.dist(a, b), axes, side * width / 2, depth, p)


def _side_rails(vertices, faces, a, b, axes, width, depth, p, ns=None, sides=(-1, 1)):
    """Both rails of a stretch: the cold-formed C when `p` has its sizes, a plain strip otherwise."""
    n = axes[1]
    mid = tuple((a[k] + b[k]) / 2 for k in range(3))
    for side in sides:
        if "foot" in p:
            rail(vertices, faces, a, b, axes, side, width, depth, p, ns=ns)
            continue
        off = side * (width / 2 + p["rail"] / 2)
        box(vertices, faces, tuple(mid[k] + n[k] * off for k in range(3)), axes, (math.dist(a, b), p["rail"], depth))


def cover_thickness(p, width):
    """`p["cover"]`, or `p["cover_wide"]` from the width `p["cover_wide_from"]` up."""
    if "cover_wide" in p and width >= p.get("cover_wide_from", math.inf) - TOLERANCE:
        return p["cover_wide"]
    return p["cover"]


def _lid(vertices, faces, a, b, axes, width, depth, p, ns=None):
    """The cover of a stretch: a flat sheet over the top of the rails."""
    n, v = axes[1], axes[2]
    leans = ns or (n, n)
    t = cover_thickness(p, width)
    ends = ((a, -1, leans[0]), (b, -1, leans[1]), (b, 1, leans[1]), (a, 1, leans[0]))
    corners = [tuple(e[k] + lean[k] * sy * (width / 2 + p["rail"]) + v[k] * (depth / 2 + t) for k in range(3))
               for e, sy, lean in ends]
    sheet(vertices, faces, corners, tuple(-x for x in v), t)


def cover_mesh(path, width, depth, p):
    """The cover alone along `path`, for the covers of straights and fittings; `p` needs `rail` and `cover`."""
    vertices, faces = [], []
    turns = _miters(path)
    for i, (a, b) in enumerate(zip(path, path[1:])):
        if math.dist(a, b) > TOLERANCE:
            _lid(vertices, faces, a, b, frame(a, b), width, depth, p, (turns[i], turns[i + 1]))
    return {"vertices": vertices, "faces": faces}


def _joint_bolts(vertices, faces, at, axes, width, depth, bolt):
    u, n, v = axes
    for side in (-1, 1):
        for height in (-depth / 4, depth / 4):
            centre = tuple(at[k] + n[k] * side * (width / 2 + bolt / 2) + v[k] * height for k in range(3))
            box(vertices, faces, centre, axes, (bolt, bolt, bolt))


def _joints(vertices, faces, path, width, depth, p):
    """The bolts of the joints: every `joint` of length, two bolt heads on the outer face of each rail."""
    if "joint" not in p:
        return
    due, walked = p["joint"], 0.0
    for a, b in zip(path, path[1:]):
        length = math.dist(a, b)
        if length < TOLERANCE:
            continue
        axes = frame(a, b)
        while due < walked + length - 1e-6:
            at = tuple(a[k] + axes[0][k] * (due - walked) for k in range(3))
            _joint_bolts(vertices, faces, at, axes, width, depth, p["bolt"])
            due += p["joint"]
        walked += length


def _rungs(vertices, faces, a, b, axes, width, depth, p, due, walked):
    """The rungs of one stretch; returns the distance at which the next rung is due."""
    u, v = axes[0], axes[2]
    length = math.dist(a, b)
    while due < walked + length - TOLERANCE:
        at = tuple(a[k] + u[k] * (due - walked) for k in range(3))
        centre = tuple(at[k] - v[k] * (depth / 2 - p["rung_thick"] / 2) for k in range(3))
        box(vertices, faces, centre, axes, (p["rung"], width, p["rung_thick"]))
        due += p["rung_pitch"]
    return due


def ladder_mesh(path, width, depth, p, sides=(-1, 1)):
    """A ladder tray along `path`: `width` clear width, `depth` rail height; `sides` are the rails made."""
    vertices, faces = [], []
    due, walked = p["rung_pitch"] / 2, 0.0
    turns = _miters(path)
    for i, (a, b) in enumerate(zip(path, path[1:])):
        length = math.dist(a, b)
        if length < TOLERANCE:
            continue
        axes = frame(a, b)
        _side_rails(vertices, faces, a, b, axes, width, depth, p, (turns[i], turns[i + 1]), sides)
        if p.get("cover"):
            _lid(vertices, faces, a, b, axes, width, depth, p)
        due = _rungs(vertices, faces, a, b, axes, width, depth, p, due, walked)
        walked += length
    _joints(vertices, faces, path, width, depth, p)
    return {"vertices": vertices, "faces": faces}


def _floor_cells(length, width, edge, pitch, slot, slotted):
    cells, at = [], 0.0
    while at < length - TOLERANCE:
        solid_end = min(at + (pitch - slot if slotted else length), length)
        cells.append((at, solid_end, -width / 2, width / 2))
        if slotted and solid_end < length - TOLERANCE:
            stop = min(solid_end + slot, length)
            cells += [(solid_end, stop, -width / 2, -width / 2 + edge), (solid_end, stop, width / 2 - edge, width / 2)]
            at = stop
        else:
            at = length
    return cells


def _floor(vertices, faces, a, b, axes, width, depth, p, slotted):
    """The floor between the rails; with `slotted`, a band of slots across it every `slot_pitch`."""
    u, n, v = axes
    cells = _floor_cells(math.dist(a, b), width, p["floor_margin"], p.get("slot_pitch", 0.0), p.get("slot", 0.0), slotted)
    down = tuple(-x for x in v)
    for s0, s1, y0, y1 in cells:
        corners = [tuple(a[k] + u[k] * x + n[k] * y - v[k] * depth / 2 for k in range(3))
                   for x, y in ((s0, y0), (s1, y0), (s1, y1), (s0, y1))]
        sheet(vertices, faces, corners, down, p["rail"])


def hole_cell(vertices, faces, at, axes, size, diameter, thick=0.0):
    """One square cell of a perforated sheet: the sheet around a round hole (a hexagon), `thick` deep."""
    u, n, v = axes
    half_u, half_n, r = size[0] / 2, size[1] / 2, diameter / 2
    outer = [(-half_u, -half_n), (0.0, -half_n), (half_u, -half_n), (half_u, half_n), (0.0, half_n), (-half_u, half_n)]
    ring = [(r * math.cos(math.pi / 3 * k + math.pi / 6), r * math.sin(math.pi / 3 * k + math.pi / 6)) for k in range(6)]
    inner = [min(ring, key=lambda q, o=o: (q[0] - o[0] / 2) ** 2 + (q[1] - o[1] / 2) ** 2) for o in outer]
    drop = tuple(-x * thick for x in v)

    def point(x, y, low):
        return tuple(at[j] + u[j] * x + n[j] * y + (drop[j] if low else 0.0) for j in range(3))

    for k in range(6):
        k2 = (k + 1) % 6
        quad(vertices, faces, [point(*outer[k], False), point(*outer[k2], False), point(*inner[k2], False),
                               point(*inner[k], False)])
        if thick:
            quad(vertices, faces, [point(*inner[k], True), point(*inner[k2], True), point(*outer[k2], True),
                                   point(*outer[k], True)])
            quad(vertices, faces, [point(*inner[k], False), point(*inner[k2], False), point(*inner[k2], True),
                                   point(*inner[k], True)])


def _perforated(vertices, faces, a, b, axes, width, depth, p):
    """A perforated floor: round holes in a grid, a solid margin along each rail and a solid strip at the end."""
    u, n, v = axes
    length, pitch = math.dist(a, b), p["hole_pitch"]
    cols, rows = int((width - 2 * p["floor_margin"]) / pitch + TOLERANCE), int(length / pitch + TOLERANCE)
    side = (width - cols * pitch) / 2
    floor = tuple(a[k] - v[k] * depth / 2 for k in range(3))
    down = tuple(-x for x in v)

    def plate(x0, x1, y0, y1):
        corners = [tuple(floor[k] + u[k] * x + n[k] * y for k in range(3)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        sheet(vertices, faces, corners, down, p["rail"])

    plate(0, length, -width / 2, -width / 2 + side)
    plate(0, length, width / 2 - side, width / 2)
    if rows * pitch < length - TOLERANCE:
        plate(rows * pitch, length, -width / 2 + side, width / 2 - side)
    for i in range(rows):
        for j in range(cols):
            centre = tuple(floor[k] + u[k] * (i + 0.5) * pitch + n[k] * (-width / 2 + side + (j + 0.5) * pitch)
                           for k in range(3))
            hole_cell(vertices, faces, centre, axes, (pitch, pitch), p["hole"], p["rail"])


def _wire(vertices, faces, a, b, axes, width, depth, p):
    """A wire-mesh tray: wires along each top edge and across the floor every `wire_pitch`, and transverse wires."""
    u, n, v = axes
    length, w, pitch = math.dist(a, b), p["wire"], p["wire_pitch"]
    mid = tuple((a[k] + b[k]) / 2 for k in range(3))
    longitudinal = [(-width / 2, depth / 2), (width / 2, depth / 2)]
    longitudinal += [(-width / 2 + i * pitch, -depth / 2) for i in range(1, int(width / pitch))]
    for y, z in longitudinal:
        box(vertices, faces, tuple(mid[k] + n[k] * y + v[k] * z for k in range(3)), axes, (length, w, w))
    x = pitch / 2
    while x < length:
        at = tuple(a[k] + u[k] * x for k in range(3))
        box(vertices, faces, tuple(at[k] - v[k] * depth / 2 for k in range(3)), axes, (w, width, w))
        for side in (-1, 1):
            box(vertices, faces, tuple(at[k] + n[k] * side * width / 2 for k in range(3)), axes, (w, w, depth))
        x += pitch


def _channel(vertices, faces, a, b, axes, width, depth, thick):
    """A U channel: the floor and the two walls, each a plate `thick` deep towards the outside, no return lip."""
    n, v = axes[1], axes[2]
    walls = (((-width / 2, depth / 2), (-width / 2, -depth / 2), tuple(-x for x in n)),
             ((-width / 2, -depth / 2), (width / 2, -depth / 2), tuple(-x for x in v)),
             ((width / 2, -depth / 2), (width / 2, depth / 2), n))
    for (y0, z0), (y1, z1), out in walls:
        corners = [tuple(e[k] + n[k] * y + v[k] * z for k in range(3)) for e, y, z in ((a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1))]
        sheet(vertices, faces, corners, out, thick)


def _stretch(vertices, faces, a, b, axes, width, depth, p, kind, ns, sides):
    """One stretch of a tray that is not a ladder."""
    if kind == "wire-mesh":
        _wire(vertices, faces, a, b, axes, width, depth, p)
        return
    if kind == "channel":
        _channel(vertices, faces, a, b, axes, width, depth, p["rail"])
        return
    _side_rails(vertices, faces, a, b, axes, width, depth, p, ns, sides)
    if kind == "perforated" and "hole" in p:
        _perforated(vertices, faces, a, b, axes, width, depth, p)
    else:
        _floor(vertices, faces, a, b, axes, width, depth, p, kind == "perforated")
    if p.get("cover"):
        _lid(vertices, faces, a, b, axes, width, depth, p)


def tray_mesh(path, width, depth, p, kind="ladder", sides=(-1, 1)):
    """A tray of the given kind along `path`."""
    check_kind(kind)
    if kind == "ladder":
        return ladder_mesh(path, width, depth, p, sides)
    vertices, faces = [], []
    turns = _miters(path)
    for i, (a, b) in enumerate(zip(path, path[1:])):
        if math.dist(a, b) >= TOLERANCE:
            _stretch(vertices, faces, a, b, frame(a, b), width, depth, p, kind, (turns[i], turns[i + 1]), sides)
    if kind != "wire-mesh":
        _joints(vertices, faces, path, width, depth, p)
    return {"vertices": vertices, "faces": faces}


def _taper_rungs(vertices, faces, a, b, axes, widths, depth, p):
    """The rungs of a reducer: one every `rung_pitch`, each as wide as the taper is there."""
    u, v = axes[0], axes[2]
    length = math.dist(a, b)
    x = p["rung_pitch"] / 2
    while x < length:
        at = tuple(a[k] + u[k] * x for k in range(3))
        wide = widths[0] + (widths[1] - widths[0]) * x / length
        centre = tuple(at[k] - v[k] * (depth / 2 - p["rung_thick"] / 2) for k in range(3))
        box(vertices, faces, centre, axes, (p["rung"], wide, p["rung_thick"]))
        x += p["rung_pitch"]


def join(*meshes):
    """Several meshes as one."""
    vertices, faces = [], []
    for m in meshes:
        shift = len(vertices)
        vertices.extend(m["vertices"])
        faces.extend([[i + shift for i in f] for f in m["faces"]])
    return {"vertices": vertices, "faces": faces}


def reducer_mesh(a, b, widths, depth, p, kind="ladder"):
    """A central reducer from a (`widths[0]`) to b (`widths[1]`): the rails lean in, with the rungs or the floor as
    wide as the taper (the floor for perforated, solid and channel); a wire-mesh tray steps down."""
    check_kind(kind)
    if kind == "wire-mesh":
        mid = tuple((a[k] + b[k]) / 2 for k in range(3))
        return join(tray_mesh([a, mid], widths[0], depth, p, kind), tray_mesh([mid, b], widths[1], depth, p, kind))
    vertices, faces = [], []
    axes = frame(a, b)
    for side in (-1, 1):
        rail(vertices, faces, a, b, axes, side, widths[0], depth, p, widths[1])
    if kind == "ladder":
        _taper_rungs(vertices, faces, a, b, axes, widths, depth, p)
    else:
        u, n, v = axes
        length = math.dist(a, b)
        corners = [tuple(a[k] + u[k] * x + n[k] * y - v[k] * depth / 2 for k in range(3))
                   for x, y in ((0, -widths[0] / 2), (length, -widths[1] / 2), (length, widths[1] / 2), (0, widths[0] / 2))]
        sheet(vertices, faces, corners, tuple(-x for x in v), p["rail"])
    return {"vertices": vertices, "faces": faces}


def side_reducer(mesh, length, widths):
    """A central reducer turned into a side one: one rail stays straight, the other leans in."""
    shift = (widths[0] - widths[1]) / 2
    return {"vertices": [[v[0], v[1] + shift * v[0] / length, v[2]] for v in mesh["vertices"]], "faces": mesh["faces"]}


def solid(ident, tag, run, layer, width, depth, p, radius, vertical_radius, kind="ladder", level=""):
    """One tray run as a solid of a 3D scene: id, tag, kind, level, layer role and mesh, in the units of its arguments."""
    return {"id": ident, "tag": tag, "kind": "tray", "tray_kind": kind, "level": level, "layer": layer,
            "mesh": tray_mesh(path3d(run, radius, vertical_radius), width, depth, p, kind)}
