"""Tray parts as their measured drawings give them (`data/solids.json`): pure geometry, millimetres in, metres out.

    pieces_mesh(pieces, profiles, depth_mm, profile, axes) -> mesh of one model, its lowest corner at the origin
    cut(pieces, length_mm)                            -> the pieces of a straight cut to `length_mm` along x
    VIEW_AXES                                         the six ways a view can stand: (across, up, through) as x 0, y 1, z 2

A piece cut in stretches along a straight (its punched floor and webs) carries `x`, the stretch it covers, and `b`,
the band across (plan y of a floor, height of a web) the whole stretch covers.

A piece is one of:
    prism    rings `r` of the plan (flat x0, y0, x1, y1 ... lists, the outline first, then its holes) and their
             triangles `t`, from z[0] up to z[1]
    extrude  the rings and triangles of a section (across, up) carried along x for `len`: a straight
    sweep    a profile of `profiles` (across from the outer face inwards, up) carried from `a` to `b` in plan, its
             inside to the left: the side rail or wall of a fitting, as the straight's own
    side     the rings and triangles of the web of a side wall as its front view draws it (along x, up), from y[0] to
             y[1]: a wall with its holes
    view     the rings and triangles of a front or side view (across, up), carried through the part for depth_mm, its
             across, up and through along `axes`
"""
MM = 1000.0
VIEW_AXES = ((0, 2, 1), (1, 2, 0), (2, 0, 1), (2, 1, 0), (0, 1, 2), (1, 0, 2))


def _points(rings):
    return [(r[i], r[i + 1]) for r in rings for i in range(0, len(r), 2)]


def _solid(rings, tris, length, place):
    """A flat shape (rings and triangles) carried `length` along its third axis; `place(u, v, w)` gives x, y, z."""
    pts = _points(rings)
    n = len(pts)
    vertices = [list(place(u, v, 0.0)) for u, v in pts] + [list(place(u, v, length)) for u, v in pts]
    faces = [[tris[k + 2], tris[k + 1], tris[k]] for k in range(0, len(tris), 3)]
    faces += [[tris[k] + n, tris[k + 1] + n, tris[k + 2] + n] for k in range(0, len(tris), 3)]
    start = 0
    for ring in rings:
        m = len(ring) // 2
        faces += [[start + i, start + (i + 1) % m, start + (i + 1) % m + n, start + i + n] for i in range(m)]
        start += m
    return {"vertices": vertices, "faces": faces}


def _flipped(mesh):
    return {"vertices": mesh["vertices"], "faces": [list(reversed(f)) for f in mesh["faces"]]}


def _sweep(piece, profile):
    (ax, ay), (bx, by) = piece["a"], piece["b"]
    length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    dx, dy = (bx - ax) / length, (by - ay) / length
    nx, ny = -dy, dx  # the inside, to the left of a -> b

    def place(u, v, w):
        return ax + dx * w + nx * u, ay + dy * w + ny * u, v
    return _solid(profile["r"], profile["t"], length, place)


def _view(piece, depth_mm, axes):
    """A view carried through the part; an odd order of the axes turns the hand, so its faces turn back."""
    def place(u, v, w):
        out = [0.0, 0.0, 0.0]
        out[axes[0]], out[axes[1]], out[axes[2]] = u, v, w
        return out
    mesh = _solid(piece["r"], piece["t"], depth_mm, place)
    odd = sum(1 for i in range(3) for j in range(i + 1, 3) if axes[i] > axes[j]) % 2
    return mesh if odd == 0 else _flipped(mesh)


def _one(piece, profiles, depth_mm, profile, axes):
    kind = piece["k"]
    if kind == "prism":
        z0, z1 = piece["z"]
        return _solid(piece["r"], piece["t"], z1 - z0, lambda u, v, w: (u, v, z0 + w))
    if kind == "extrude":
        return _solid(piece["r"], piece["t"], piece["len"], lambda u, v, w: (w, u, v))
    if kind == "sweep":
        return _sweep(piece, profiles[piece.get("profile", profile)])
    if kind == "side":  # along x, up z, through y: the hand turns, so its faces turn back
        y0, y1 = piece["y"]
        return _flipped(_solid(piece["r"], piece["t"], y1 - y0, lambda u, v, w: (u, y0 + w, v)))
    if kind == "view":
        return _view(piece, depth_mm, axes)
    raise ValueError(f"unknown piece kind {kind!r}")


def pieces_mesh(pieces, profiles, depth_mm=0.0, profile="", axes=VIEW_AXES[0]):
    """Every piece of one model as one mesh in metres, moved so its lowest corner is at the origin; a sweep takes
    `profile` unless it names its own."""
    vertices, faces = [], []
    for piece in pieces:
        mesh = _one(piece, profiles, depth_mm, profile, axes)
        shift = len(vertices)
        vertices.extend(mesh["vertices"])
        faces.extend([[i + shift for i in f] for f in mesh["faces"]])
    if not vertices:
        return None
    low = [min(v[k] for v in vertices) for k in range(3)]
    return {"vertices": [[(v[k] - low[k]) / MM for k in range(3)] for v in vertices], "faces": faces}


def _plain(piece, x0, x1):
    """A stretch of a punched piece as a plain plate from x0 to x1 over its band `b` (the stretch a cut falls in)."""
    lo, hi = piece["b"]
    return dict(piece, r=[[x0, lo, x1, lo, x1, hi, x0, hi]], t=[0, 1, 2, 0, 2, 3], x=[x0, x1], plain=True)


def cut(pieces, length_mm):
    """The pieces of a straight cut to `length_mm`: sections as long, stretches past the cut left out, the stretch the
    cut falls in a plain plate up to it, and plan pieces (rungs) only where they lie inside."""
    out = []
    for p in pieces:
        if p["k"] == "extrude":
            out.append(dict(p, len=length_mm))
        elif "x" in p:
            x0, x1 = p["x"]
            if x1 <= length_mm + 1e-6:
                out.append(p)
            elif x0 < length_mm:
                out.append(_plain(p, x0, length_mm))
        elif p["k"] != "prism" or max(p["r"][0][0::2]) <= length_mm + 1e-6:
            out.append(p)
    return _unique(out)


def _unique(pieces):
    """One plain plate per stretch and height: the holes of a cut stretch were separate rings of one plate."""
    seen, out = set(), []
    for p in pieces:
        key = (p["k"], tuple(p.get("x", ())), tuple(p.get("z", ())), tuple(p.get("y", ())), tuple(p.get("b", ())), p.get("plain", False))
        if key[-1] and key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out
