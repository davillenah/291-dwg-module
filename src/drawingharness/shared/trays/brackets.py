"""Wall brackets: the supports of a horizontal tray that sit on the wall beside it.

A bracket is a backplate against the wall and an arm from the wall under the whole width of the tray. Where it goes is
found, not given: at each support place of a stretch (one every `spacing_m` at most, evenly, half a step in from each
end), the nearest wall on either side that is at the height of the tray and no further than `reach_m` from its edge.
The spacing and the reach are design values of the engineer (no default). A tray wider than `heavy_over_m` (optional,
no default) gets the heavy bracket. A place with no wall within reach gets no bracket: the caller reports it.

    brackets(runs, walls, spec, sizes=None) -> [support]
    runs:  [{"id", "width_m", "height_m", "path": [[x, y, z], ...], "level"?}], z at the axis of the tray
    walls: [((x0, y0, z0), (x1, y1, z1))], the boxes of the walls in the frame of the runs
    spec:  {"spacing_m", "reach_m", "heavy_over_m"?}
"""
import math

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import catalogue
from drawingharness.shared.trays.hardware import heavy_bracket
from drawingharness.shared.trays.solid import box

EPS = 1e-9
LAYER = "plan.mechanical-support"


def _hit(origin, d, z, wall):
    """The distance along `d` from `origin` to the wall in plan, or None (not hit, or not at the height z)."""
    lo, hi = wall
    if not lo[2] - EPS <= z <= hi[2] + EPS:
        return None
    t0, t1 = -math.inf, math.inf
    for k in (0, 1):
        if abs(d[k]) < EPS:
            if not lo[k] <= origin[k] <= hi[k]:
                return None
            continue
        a, b = (lo[k] - origin[k]) / d[k], (hi[k] - origin[k]) / d[k]
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    return t0 if t0 <= t1 and t0 > EPS else None


def _nearest(at, d, walls):
    found = [t for t in (_hit((at[0], at[1]), d, at[2], w) for w in walls) if t is not None]
    return min(found) if found else None


def _places(a, b, spacing):
    """As many supports as keep them no further apart than `spacing`, evenly, half a step in from each end."""
    n = max(1, math.ceil(math.dist(a, b) / spacing - EPS))
    return [tuple(a[k] + (b[k] - a[k]) * (i + 0.5) / n for k in range(3)) for i in range(n)]


def _sides(a, b):
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    return [(-u[1], u[0]), (u[1], -u[0])]


def _light_mesh(at, d, reach, run, sizes):
    """The backplate and the arm of one bracket whose wall is `reach` away from the axis of the tray."""
    dx, dy = d
    axes = ((dx, dy, 0.0), (-dy, dx, 0.0), (0.0, 0.0, 1.0))
    arm, length = sizes["arm_m"], reach + run["width_m"] / 2
    z = at[2] - run["height_m"] / 2 - arm / 2
    vertices, faces = [], []

    def centre(t, h):
        return (at[0] + dx * t, at[1] + dy * t, h)

    box(vertices, faces, centre(reach - length / 2, z), axes, (length, arm, arm))
    box(vertices, faces, centre(reach - sizes["plate_thick_m"] / 2, z + arm / 2 - sizes["plate_height_m"] / 2), axes,
        (sizes["plate_thick_m"], sizes["plate_m"], sizes["plate_height_m"]))
    return {"vertices": vertices, "faces": faces}


def _heavy_mesh(at, d, reach, run, library):
    """The heavy bracket of the library placed at `at`, pointing along `d` to a wall `reach` away."""
    local = heavy_bracket(library, run["width_m"], reach)
    dx, dy = d
    z0 = at[2] - run["height_m"] / 2
    return {"vertices": [[round(at[0] + dx * x - dy * y, 4), round(at[1] + dy * x + dx * y, 4), round(z0 + z, 4)]
                         for x, y, z in local["vertices"]], "faces": local["faces"]}


def _number(spec, key):
    value = spec.get(key)
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def _check(spec):
    if not isinstance(spec, dict):
        raise ParameterError("supports: an object with spacing_m and reach_m")
    bad = [f"supports/{k}: required, a positive number of metres (no default: it comes from the standard and the "
           f"manufacturer)" for k in ("spacing_m", "reach_m") if not _number(spec, k)]
    if "heavy_over_m" in spec and not _number(spec, "heavy_over_m"):
        bad.append("supports/heavy_over_m: a positive width in metres above which the heavy bracket is used")
    if bad:
        raise ParameterError("; ".join(bad))


def _level_stretches(run):
    path = [tuple(p) for p in run["path"]]
    return [(a, b) for a, b in zip(path, path[1:]) if abs(a[2] - b[2]) <= 1e-6 and math.dist(a, b) >= 1e-6]


def _bracket(run, at, walls, spec, sizes, n):
    """The bracket of `run` at `at`, on the nearer side that has a wall within reach of the edge, or None."""
    a, b = at["stretch"]
    seen = [(t, d) for d in _sides(a, b) for t in [_nearest(at["point"], d, walls)]
            if t is not None and t - run["width_m"] / 2 <= spec["reach_m"]]
    if not seen:
        return None
    t, d = min(seen)
    heavy = run["width_m"] > spec.get("heavy_over_m", math.inf)
    mesh = _heavy_mesh(at["point"], d, t, run, sizes["library"]) if heavy else _light_mesh(at["point"], d, t, run, sizes["bracket"])
    return {"id": f"{run['id']}:support{n}", "tag": f"SP-{n:03d}", "kind": "support", "level": run.get("level", ""),
            "layer": LAYER, "support": "wall_bracket_heavy" if heavy else "wall_bracket", "run": run["id"],
            "size": f"{round(run['width_m'] * 1000)}x{round(run['height_m'] * 1000)}",
            "at": [round(c, 4) for c in at["point"]], "mesh": mesh}


def brackets(runs, walls, spec, sizes=None):
    """The wall brackets of the horizontal stretches of the runs that have a wall within reach."""
    _check(spec)
    sizes = sizes or catalogue.reference_sizes()
    out = []
    for run in runs:
        for a, b in _level_stretches(run):
            for point in _places(a, b, spec["spacing_m"]):
                made = _bracket(run, {"point": point, "stretch": (a, b)}, walls, spec, sizes, len(out) + 1)
                if made:
                    out.append(made)
    return out
