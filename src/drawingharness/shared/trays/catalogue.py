"""The tray line of a catalogue as functions over its data (`data/catalogue.json` or the project's own): widths, rail
heights, sheet gauges and finishes. Pure: millimetres or metres as each name says.
"""
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")


@lru_cache(maxsize=None)
def _stored(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def reference_catalogue():
    """The catalogue extract kept with the harness (pending review); a project may give its own."""
    return _stored("catalogue.json")


def reference_sizes():
    """The drawing sizes of the parts kept with the harness (`ladder`, `library`, `bracket`, metres, pending review)."""
    return _stored("drawing-sizes.json")


def gauge_mm(cat, gauge):
    """The sheet thickness of a gauge number (22, 20, 18, 14)."""
    return float(cat["gauge_mm"][str(gauge)])


def rail_gauge(cat, rail_mm, gauge=""):
    """The gauge of the rail: the asked one when the rail height has it, else the first one the height has.

    A height that is not in the catalogue takes the next one up.
    """
    heights = sorted(int(h) for h in cat["rail_heights_mm"])
    chosen = next((h for h in heights if h >= rail_mm - 1e-9), heights[-1])
    allowed = cat["rail_heights_mm"][str(chosen)]["gauges"]
    want = gauge or cat["default"]["gauge"]
    return want if want in allowed else allowed[0]


def rail_thickness_mm(cat, rail_mm, gauge=""):
    return gauge_mm(cat, rail_gauge(cat, rail_mm, gauge))


def cover_thickness_mm(cat, width_mm, finish=""):
    """The sheet of the cover of a width: by the finish and the nearest width at or above."""
    table = cat["cover_gauge"][finish or cat["default"]["finish"]]
    widths = sorted(int(w) for w in table)
    chosen = next((w for w in widths if w >= width_mm), widths[-1])
    return gauge_mm(cat, table[str(chosen)])


def sizes(cat):
    """Every (width, rail height, useful height) in mm, smallest free section first."""
    rows = [(float(w), float(a), float(h["useful_mm"])) for w in cat["widths_mm"] for a, h in cat["rail_heights_mm"].items()]
    return sorted(rows, key=lambda r: (r[0] * r[2], r[0]))


def fill_candidates(cat):
    """The sizes as a fill check reads them: width, useful height (the fill is over it) and rail height."""
    return [{"width_mm": w, "useful_mm": u, "rail_mm": a} for w, a, u in sizes(cat)]


def ladder(drawing, cat, rail_mm=90, width_mm=0, finish="", gauge=""):
    """The drawing sizes of a tray (`drawing`, metres) with those the catalogue fixes filled in.

    Adds the sheet of the rail (by rail height and gauge) and of the covers (by finish and width), the length of a
    section, the inside bend radius and the links of the vertical bend.
    """
    finish = finish or cat["default"]["finish"]
    widths = sorted(int(w) for w in cat["cover_gauge"][finish])
    thin = cover_thickness_mm(cat, widths[0], finish)
    wide = [w for w in widths if cover_thickness_mm(cat, w, finish) != thin]
    return {**drawing, "rail_m": rail_thickness_mm(cat, rail_mm, gauge) / 1000,
            "cover_m": cover_thickness_mm(cat, width_mm or widths[0], finish) / 1000,
            "cover_wide_m": cover_thickness_mm(cat, widths[-1], finish) / 1000,
            "cover_wide_from_m": (min(wide) if wide else widths[-1]) / 1000,
            "elbow_radius_m": cat["inner_bend_radius_mm"] / 1000, "vertical_links": cat["articulated_bend"]["links"],
            "joint_m": cat["length_mm"] / 1000}


def thread_turns(cat, size, length_mm):
    """The turns of the thread over a threaded length, by the pitch of the named bolt (`3/8` or `M6`), rounded down."""
    return int(length_mm / cat["threads"][size]["pitch_mm"] + 1e-9)


def thread_pitch_m(cat, size):
    return cat["threads"][size]["pitch_mm"] / 1000


def divider_thickness_mm(cat, finish=""):
    """The sheet of the barrier strip by finish."""
    by_finish = cat["parts"]["barrier_strip"]["gauge_by_finish"]
    return gauge_mm(cat, by_finish[finish or cat["default"]["finish"]])
