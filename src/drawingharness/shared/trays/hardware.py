"""Supports and fasteners of a tray as 3D meshes: bolt, nut, washer, threaded rod, coupler, strut channel, rod clamp,
ceiling plate, trapeze hanger, wall bracket and heavy bracket. Pure geometry in metres; the sizes `q` are the
`library` block of the drawing sizes. Every part lies along +x from the origin (a round part on the x axis).
"""
import math

from drawingharness.shared.trays.solid import box, join, sheet

AXES = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def moved(mesh, dx=0.0, dy=0.0, dz=0.0):
    return {"vertices": [[v[0] + dx, v[1] + dy, v[2] + dz] for v in mesh["vertices"]], "faces": mesh["faces"]}


def block(centre, size):
    """A box along the main axes as a mesh."""
    vertices, faces = [], []
    box(vertices, faces, centre, AXES, size)
    return {"vertices": vertices, "faces": faces}


def _rings(radius, length, sides, x0, inner, turn):
    """The rings of a prism along x: outer start, outer end and, for a tube, inner end and inner start."""
    spec = [(radius, x0), (radius, x0 + length)] + ([(inner, x0 + length), (inner, x0)] if inner else [])
    return [[[x, r * math.cos(turn + 2 * math.pi * k / sides), r * math.sin(turn + 2 * math.pi * k / sides)]
             for k in range(sides)] for r, x in spec]


def prism(radius, length, sides, x0=0.0, inner=0.0, turn=0.0):
    """A round or hexagonal prism along x (6 sides is a hex nut, 16 a cylinder); with `inner` it is a tube."""
    rings = _rings(radius, length, sides, x0, inner, turn)
    vertices = [v for ring in rings for v in ring]
    faces = []
    for ring in range(len(rings) if inner else 1):
        nxt = (ring + 1) % len(rings) if inner else 1
        faces.extend([[ring * sides + k, ring * sides + (k + 1) % sides, nxt * sides + (k + 1) % sides, nxt * sides + k]
                      for k in range(sides)])
    if not inner:  # the two ends as fans of triangles
        faces.extend([[0, k, k + 1] for k in range(1, sides - 1)])
        faces.extend([[sides, sides + k + 1, sides + k] for k in range(1, sides - 1)])
    return {"vertices": vertices, "faces": faces}


def _across_corners(flats):
    return flats / math.sqrt(3)


def threaded(radius, length, pitch, sides, x0=0.0):
    """A threaded shank along +x: the core and one ridge (half a pitch thick) per turn of `pitch`."""
    turns = int(length / pitch + 1e-9)
    root = radius - 0.6 * pitch * 0.5
    ridges = [prism(radius, pitch / 2, sides, x0=x0 + k * pitch + pitch / 4) for k in range(turns)]
    return join(prism(root, length, sides, x0=x0), *ridges)


def shank(q, radius, x0, pitch):
    sides = int(q["sides"])
    if pitch:
        return threaded(radius, q["bolt_len_m"], pitch, sides, x0)
    return prism(radius, q["bolt_len_m"], sides, x0=x0)


def bolt(q, pitch=0.0):
    """A hex-head bolt: the head at x = 0 and the shank after it, threaded when the `pitch` is given."""
    head = prism(_across_corners(q["head_flats_m"]), q["head_h_m"], 6)
    return join(head, shank(q, q["bolt_m"] / 2, q["head_h_m"], pitch))


def nut(q):
    return prism(_across_corners(q["head_flats_m"]), q["nut_h_m"], 6, inner=q["bolt_m"] / 2)


def washer(q):
    return prism(q["washer_d_m"] / 2, q["washer_t_m"], int(q["sides"]), inner=q["bolt_m"] / 2 + 0.0005)


def rod(q):
    return prism(q["rod_m"] / 2, q["rod_len_m"], int(q["sides"]))


def coupler(q):
    return prism(q["coupler_d_m"] / 2, q["coupler_len_m"], int(q["sides"]), inner=q["rod_m"] / 2)


def clamp(q):
    """A rod clamp: a block around the rod hole."""
    return block((q["clamp_m"] / 2, 0.0, 0.0), (q["clamp_m"], q["clamp_m"], q["strut_t_m"] * 2))


def ceiling_plate(q):
    plate = block((q["plate_thick_m"] / 2, 0.0, 0.0), (q["plate_thick_m"], q["plate_m"], q["plate_m"]))
    return join(plate, moved(prism(q["rod_m"] / 2, q["plate_m"] / 2, int(q["sides"])), q["plate_thick_m"]))


def strut(q, length=0.0):
    """A strut channel: a C section (`strut_m` square, `strut_t_m` thick, lips turned in) along x."""
    w, t, n = q["strut_m"], q["strut_t_m"], length or q["strut_len_m"]
    walls = ((0.0, -w / 2 + t / 2, w, t), (-w / 2 + t / 2, 0.0, t, w), (w / 2 - t / 2, 0.0, t, w),
             (-w / 4, w / 2 - t / 2, w / 2, t), (w / 4, w / 2 - t / 2, w / 2, t))
    return join(*[block((n / 2, y, z), (n, sy, sz)) for y, z, sy, sz in walls])


def trapeze(q, width, drop):
    """A trapeze hanger for a tray `width` wide: the strut under it and the two rods that go up `drop`."""
    span = width + 2 * q["overhang_m"]
    bar = strut(q, span)
    turned = {"vertices": [[v[2], v[0] - span / 2, v[1]] for v in bar["vertices"]], "faces": bar["faces"]}
    up = prism(q["rod_m"] / 2, drop, int(q["sides"]))
    standing = {"vertices": [[v[2], v[1], v[0]] for v in up["vertices"]], "faces": up["faces"]}
    reach = width / 2 + q["overhang_m"] / 2
    return join(turned, *[moved(standing, 0.0, y, q["strut_m"] / 2) for y in (-reach, reach)])


def wall_bracket(q, width, reach, arm, plate, plate_height, gusset=True):
    """A bracket for the wall at x = reach: the arm under the tray, the backplate on the wall and, under the arm, the
    triangular gusset (`splice_thick_m` thick, as deep as half the arm, never below the plate). z = 0 is the underside
    of the tray."""
    vertices, faces = [], []
    length = reach + width / 2
    if gusset:
        t, drop = q["splice_thick_m"], min(length / 2, plate_height - arm)
        corners = [(reach - length, -t / 2, -arm), (reach, -t / 2, -arm), (reach, -t / 2, -arm - drop), (reach, -t / 2, -arm - drop)]
        sheet(vertices, faces, corners, (0.0, 1.0, 0.0), t)
    box(vertices, faces, (reach - length / 2, 0.0, -arm / 2), AXES, (length, arm, arm))
    box(vertices, faces, (reach - q["plate_thick_m"] / 2, 0.0, -plate_height / 2), AXES,
        (q["plate_thick_m"], plate, plate_height))
    return {"vertices": vertices, "faces": faces}


def heavy_bracket(q, width, reach=0.0):
    """A heavy bracket: a long arm, a taller backplate and a diagonal brace from the plate up to the arm."""
    reach = reach or q["heavy_reach_m"]
    arm = q["heavy_arm_m"] / 2
    base = wall_bracket(q, width, reach, arm, q["plate_m"], q["heavy_plate_height_m"], False)
    angle = math.radians(q["heavy_brace_deg"])
    run = reach / 2
    x_end = reach - arm  # the brace meets the plate a little in from the wall face
    mid_x, mid_z = x_end - run / 2, -arm - run * math.tan(angle) / 2
    axes = ((math.cos(angle), 0.0, -math.sin(angle)), (0.0, 1.0, 0.0), (math.sin(angle), 0.0, math.cos(angle)))
    vertices, faces = [], []
    box(vertices, faces, (mid_x, 0.0, mid_z), axes, (run / math.cos(angle), arm / 2, arm / 2))
    return join(base, {"vertices": vertices, "faces": faces})
