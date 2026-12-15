"""Pure geometry of the structure sheets: lists of primitives in millimetres, model space, y up.

A primitive is ``("line", layer, a, b)``, ``("poly", layer, points, closed)`` or ``("text", layer, at, size, text,
anchor)``. Every view stands apart from the others along x or y. Counts and spacings are derived; every other
dimension comes from the inputs.
"""
import math
from dataclasses import dataclass

GAP = 3000.0  # between two views, in model millimetres


@dataclass(frozen=True)
class Sheet:
    items: tuple
    facts: dict  # derived values stated in the report


def _box(layer, x0, y0, x1, y1):
    return ("poly", layer, ((x0, y0), (x1, y0), (x1, y1), (x0, y1)), True)


def joints(placements, min_gap_m):
    """Positions along the row (m) where the gap between neighbour modules of the first row is a joint."""
    first = sorted((p for p in placements if p.get("row", 1) == min(q.get("row", 1) for q in placements)),
                   key=lambda p: p["along_m"])
    found = []
    for a, b in zip(first, first[1:]):
        gap = (b["along_m"] - b["size_along_m"] / 2) - (a["along_m"] + a["size_along_m"] / 2)
        if gap >= min_gap_m:
            found.append(((a["along_m"] + a["size_along_m"] / 2) + gap / 2, gap))
    return tuple(found)


def posts(length_m, spacing_m, first_m):
    """At most ``spacing_m`` apart from the first, and always one at the end of the structure."""
    count = int(math.floor((length_m - first_m) / spacing_m + 1e-9)) + 1
    found = [first_m + i * spacing_m for i in range(count)]
    return tuple(found if length_m - found[-1] < 1e-6 else found + [length_m])


def general_plan(g, placements, length_m, inverter_along_m, text, words):
    """Plan of the modules with joints, posts and inverters, and the front elevation with the levels."""
    mm, items = 1000.0, []
    top = g.levels[-1].height_mm
    # plan, above the elevation: its lowest edge sits one gap over the top of the elevation
    lows = [-(p["across_m"] + p["size_across_m"] / 2) * mm for p in placements]
    highs = [-(p["across_m"] - p["size_across_m"] / 2) * mm for p in placements]
    base_y = top + 400 + 2 * GAP - min(lows)
    plan_top, plan_bottom = base_y + max(highs), base_y + min(lows)
    for p in placements:
        x0, x1 = (p["along_m"] - p["size_along_m"] / 2) * mm, (p["along_m"] + p["size_along_m"] / 2) * mm
        y0 = base_y - p["across_m"] * mm - p["size_across_m"] / 2 * mm
        items.append(_box("pv.module", x0, y0, x1, y0 + p["size_across_m"] * mm))
    found_joints = joints(placements, g.joint_gap_m)
    for n, (x, _) in enumerate(found_joints, start=1):
        items += [("line", "pv.dim", (x * mm, plan_bottom - text), (x * mm, plan_top + text)),
                  ("text", "pv.text", (x * mm, plan_top + 2 * text), text, f"JD{n}", "middle")]
    found_posts = posts(length_m, g.post_spacing_m, g.first_post_m)
    for x in found_posts:
        items.append(("line", "pv.structure", (x * mm, plan_bottom - 3 * text), (x * mm, plan_bottom - text)))
    ordered = sorted(placements, key=lambda p: (p.get("row", 1), p["along_m"]))
    for p, said in ((ordered[0], words["first"]), (ordered[-1], words["last"])):
        items.append(("text", "pv.text", (p["along_m"] * mm, plan_bottom - 5 * text), text,
                      said.format(module=p["module"]), "middle"))
    if inverter_along_m is not None:
        x = inverter_along_m * mm
        items += [_box("pv.inverter", x - 300, plan_bottom - 7 * text - 600, x + 300, plan_bottom - 7 * text),
                  ("text", "pv.text", (x, plan_bottom - 10 * text - 600), text, g.inverter_label, "middle")]
    items.append(("text", "pv.text", (0, plan_top + 5 * text), 1.5 * text, words["plan"], "start"))
    # front elevation: ground at y = 0
    for level in g.levels:
        items += [("line", "pv.dim", (-1000, level.height_mm), (length_m * mm + 1000, level.height_mm)),
                  ("text", "pv.dim", (length_m * mm + 1500, level.height_mm), text,
                   f"{level.name} {level.height_mm:g}", "start")]
    for x in found_posts:
        items.append(("line", "pv.structure", (x * mm, 0), (x * mm, top)))
    items.append(_box("pv.module", 0, top, length_m * mm, top + 400))
    items.append(("text", "pv.text", (0, -4 * text), 1.5 * text, words["elevation"], "start"))
    facts = dict(modules=len(placements), joints=len(found_joints), posts=len(found_posts), length_m=length_m,
                 joint_gaps_mm=", ".join(str(v) for v in sorted({round(gap * 1000) for _, gap in found_joints})))
    return Sheet(tuple(items), facts)


def supports(s, tilt_deg, module_length_mm, length_m, text):
    """Cross-section of an arm with the module, chords, walkway and tray, and the plan of a typical span."""
    items = []
    arm_y = 0.0
    x_chord_a = s.overhang_mm
    x_chord_b = x_chord_a + s.chord_spacing_mm
    items.append(_box("pv.structure", 0, arm_y, s.arm_length_mm, arm_y + 100))  # the arm
    for x in (x_chord_a, x_chord_b):  # chords of the existing truss and their posts up to the upper chord
        c = s.chord_size_mm
        items += [_box("pv.structure", x - c / 2, arm_y + 100, x + c / 2, arm_y + 100 + c),
                  _box("pv.structure", x - c / 2, arm_y + 100 + s.free_height_mm, x + c / 2,
                       arm_y + 100 + s.free_height_mm + c),
                  ("line", "pv.structure", (x, arm_y + 100 + c), (x, arm_y + 100 + s.free_height_mm))]
    post = s.post_width_mm  # the existing post under the arm
    middle = (x_chord_a + x_chord_b) / 2
    items.append(_box("pv.structure", middle - post / 2, arm_y - 2 * post, middle + post / 2, arm_y))
    angle = math.radians(tilt_deg)  # module from the end of the arm, rising toward the truss
    lower = (0.0, arm_y + 100)
    upper = (lower[0] + module_length_mm * math.cos(angle), lower[1] + module_length_mm * math.sin(angle))
    items.append(("line", "pv.module", lower, upper))
    walk_x1 = x_chord_b - s.chord_size_mm
    items += [("line", "pv.access", (walk_x1 - s.walkway_width_mm, arm_y + 130), (walk_x1, arm_y + 130)),
              _box("pv.structure", x_chord_a + s.chord_size_mm, arm_y + 100, x_chord_a + s.chord_size_mm + s.tray_width_mm,
                   arm_y + 200)]
    labels = s.labels
    items += [("text", "pv.text", (upper[0], upper[1] + 2 * text), text, labels["module"], "start"),
              ("text", "pv.dim", (s.overhang_mm / 2, arm_y - 3 * text), text,
               labels["overhang"].format(mm=f"{s.overhang_mm:g}"), "middle"),
              ("text", "pv.dim", (middle, arm_y - 3 * text), text,
               labels["chords"].format(mm=f"{s.chord_spacing_mm:g}"), "middle"),
              ("text", "pv.dim", (s.arm_length_mm / 2, arm_y - 6 * text), text,
               labels["arm"].format(mm=f"{s.arm_length_mm:g}"), "middle"),
              ("text", "pv.dim", (x_chord_b + 200, arm_y + 100 + s.free_height_mm / 2), text,
               labels["free"].format(mm=f"{s.free_height_mm:g}"), "start"),
              ("text", "pv.text", (walk_x1 - s.walkway_width_mm / 2, arm_y + 130 + 2 * text), text,
               labels["walkway"].format(mm=f"{s.walkway_width_mm:g}"), "middle"),
              ("text", "pv.text", (x_chord_a + s.chord_size_mm + s.tray_width_mm / 2, arm_y + 250 + text), text,
               labels["tray"].format(mm=f"{s.tray_width_mm:g}"), "middle"),
              ("text", "pv.text", (0, upper[1] + 6 * text), 1.5 * text, labels["section_title"], "start")]
    items += _span_plan(s, x_chord_a, x_chord_b, text)
    total_arms = int(math.floor(length_m * 1000 / s.arm_spacing_mm + 1e-9)) + 1
    arms = int(math.floor(s.span_mm / s.arm_spacing_mm + 1e-9)) + 1
    return Sheet(tuple(items), dict(arms_per_span=arms, arms=total_arms, tilt_deg=tilt_deg))


def _span_plan(s, x_chord_a, x_chord_b, text):
    """Plan of a typical span, to the right of the section."""
    items, labels = [], s.labels
    x0 = s.arm_length_mm + GAP
    arms = int(math.floor(s.span_mm / s.arm_spacing_mm + 1e-9)) + 1
    for i in range(arms):
        x = x0 + i * s.arm_spacing_mm
        items.append(("line", "pv.structure", (x, 0), (x, s.arm_length_mm)))
    items += [("line", "pv.structure", (x0, s.arm_length_mm - x_chord_a), (x0 + s.span_mm, s.arm_length_mm - x_chord_a)),
              ("line", "pv.structure", (x0, s.arm_length_mm - x_chord_b), (x0 + s.span_mm, s.arm_length_mm - x_chord_b)),
              _box("pv.access", x0, s.arm_length_mm - x_chord_b, x0 + s.span_mm,
                   s.arm_length_mm - x_chord_b + s.walkway_width_mm),
              ("text", "pv.dim", (x0 + s.span_mm / 2, -3 * text), text, labels["span"].format(mm=f"{s.span_mm:g}"), "middle"),
              ("text", "pv.dim", (x0 + s.arm_spacing_mm / 2, s.arm_length_mm + 2 * text), text,
               f"{s.arm_spacing_mm:g}", "middle"),
              ("text", "pv.text", (x0, s.arm_length_mm + 6 * text), 1.5 * text, labels["plan_title"], "start")]
    return items


def hoop_levels(start_mm, top_mm, spacing_mm):
    """Hoops from the start of the cage at most ``spacing_mm`` apart, and always one closing it at the top."""
    levels = [start_mm + i * spacing_mm for i in range(int((top_mm - start_mm) // spacing_mm) + 1)]
    return tuple(levels if top_mm - levels[-1] < 1 else levels + [top_mm])


def ladder(l, text):
    """Front and side views of the fixed ladder with its cage, and the plan of a hoop."""
    steps = math.ceil(l.climb_mm / l.max_rung_spacing_mm)
    pitch = l.climb_mm / steps
    top = l.climb_mm + l.extension_mm
    half = l.width_mm / 2
    items = [("line", "pv.dim", (-1500, 0), (1500, 0)),
             ("line", "pv.access", (-half, 0), (-half, top)), ("line", "pv.access", (half, 0), (half, top))]
    for i in range(1, steps + 1):
        items.append(("line", "pv.access", (-half, i * pitch), (half, i * pitch)))
    levels = hoop_levels(l.cage_from_mm, top, l.hoop_spacing_mm)
    hoops = len(levels)
    for y in levels:
        items.append(_box("pv.access", -l.cage_width_mm / 2, y - 20, l.cage_width_mm / 2, y + 20))
    labels = l.labels
    items += [("text", "pv.dim", (half + 3 * text, l.climb_mm / 2), text, labels["climb"].format(mm=f"{l.climb_mm:g}"), "start"),
              ("text", "pv.dim", (half + 3 * text, l.climb_mm + l.extension_mm / 2), text,
               labels["extension"].format(mm=f"{l.extension_mm:g}"), "start"),
              ("text", "pv.dim", (half + 3 * text, l.cage_from_mm), text, labels["cage_from"].format(mm=f"{l.cage_from_mm:g}"), "start"),
              ("text", "pv.dim", (0, -3 * text), text, f"{l.width_mm:g}", "middle"),
              ("text", "pv.text", (-half, top + 4 * text), 1.5 * text, labels["front"], "start")]
    # side view
    sx = l.cage_depth_mm + GAP
    items += [("line", "pv.access", (sx, 0), (sx, top)), ("line", "pv.dim", (sx - 1500, 0), (sx + 2500, 0)),
              ("line", "pv.structure", (sx, l.climb_mm), (sx + 2000, l.climb_mm)),
              ("text", "pv.text", (sx + 2000, l.climb_mm + 2 * text), text, labels["landing"], "end"),
              ("text", "pv.text", (sx, top + 4 * text), 1.5 * text, labels["side"], "start")]
    for i in range(1, steps + 1):
        items.append(("line", "pv.access", (sx - 60, i * pitch), (sx, i * pitch)))
    for y in levels:
        items.append(("line", "pv.access", (sx - l.cage_depth_mm, y), (sx, y)))
    items.append(("line", "pv.access", (sx - l.cage_depth_mm, l.cage_from_mm), (sx - l.cage_depth_mm, top)))
    # plan of a hoop: a half hexagon in front of the stiles
    px = sx + 2 * GAP
    w, d = l.cage_width_mm / 2, l.cage_depth_mm
    hexagon = ((px, -w), (px - d / 2, -w * 1.15), (px - d, -w / 2), (px - d, w / 2), (px - d / 2, w * 1.15), (px, w))
    items += [("poly", "pv.access", hexagon, False), ("line", "pv.access", (px, -l.width_mm / 2), (px, l.width_mm / 2)),
              ("text", "pv.dim", (px + 2 * text, 0), text, f"{l.width_mm:g}", "start"),
              ("text", "pv.dim", (px - d / 2, -w * 1.15 - 3 * text), text, f"{l.cage_depth_mm:g}", "middle"),
              ("text", "pv.text", (px - d, w * 1.15 + 4 * text), 1.5 * text, labels["hoop"], "start")]
    return Sheet(tuple(items), dict(rungs=steps - 1 if l.extension_mm else steps, steps=steps, rung_pitch_mm=pitch,
                                    hoops=hoops, height_mm=top))
