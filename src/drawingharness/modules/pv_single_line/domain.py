"""Pure layout of the PV single-line diagram: one page per inverter. Paper millimetres, origin upper left, y down.

From the top: one column per string with its generator symbol; the strings of each MPPT input join on a bar; from
each bar a line goes down through the DC switch to the DC bar of the inverter, where the surge protection hangs; the
inverter, and under it the AC cable and the AC protection towards the board.
"""
from dataclasses import dataclass

from drawingharness.core.errors import DiagramError
from drawingharness.shared.diagrams.scene import Line, Page, Place, Text

GENERATOR, SWITCH, SPD, INVERTER, CABLE, BREAKER = "lv_pv_module", "lv_dc_disconnect", "lv_spd_varistor", "lv_inverter", "lv_cable_run", "lv_mcb"
SYMBOLS = (GENERATOR, SWITCH, SPD, INVERTER, CABLE, BREAKER)


@dataclass(frozen=True)
class Group:
    inverter: int
    mppt: int
    strings: tuple  # the string dicts handed over by the design


def groups(strings):
    """The strings by inverter and MPPT input, in the order of the design."""
    found = {}
    for s in strings:
        found.setdefault((int(s.get("inverter", 1)), int(s.get("mppt", 1))), []).append(s)
    return tuple(Group(i, m, tuple(v)) for (i, m), v in sorted(found.items()))


def _drop(symbols, symbol):
    """How far down the next item starts after a symbol placed by its top port."""
    bottom = symbols[symbol]["bottom"]
    return bottom[1] if bottom else symbols[symbol]["height"]


def page(inverter, own, symbols, zone, layout, number, total, ac=None):
    """Items of the page of one inverter. ``own`` are its groups; ``ac`` is True when the AC feeder is known."""
    left, text = zone["x_mm"] + layout.margin_mm, layout.text_height_mm
    columns = sum(len(g.strings) for g in own)
    if (columns + 1) * layout.string_pitch_mm > zone["width_mm"] - 2 * layout.margin_mm:
        raise DiagramError(f"inverter {inverter}: {columns} strings do not fit across the free zone")
    top = zone["y_mm"] + layout.margin_mm + 2 * text
    items, column, drops = [Text(left, top - text, text, f"INV-{inverter}", "start")], 0, []
    bar_y = top + _drop(symbols, GENERATOR) + layout.tap_mm
    for g in own:
        xs = []
        for s in g.strings:
            x = left + (column + 1) * layout.string_pitch_mm
            items += [Place("generator", GENERATOR, x, top, s), Line(x, top + _drop(symbols, GENERATOR), x, bar_y)]
            xs.append(x)
            column += 1
        items += [Line(min(xs), bar_y, max(xs), bar_y), Text(max(xs) + text, bar_y - text / 2, text, f"MPPT {g.mppt}", "start")]
        middle = (min(xs) + max(xs)) / 2
        switch_y = bar_y + layout.tap_mm
        items += [Line(middle, bar_y, middle, switch_y), Place("switch", SWITCH, middle, switch_y, {"group": g})]
        drops.append((middle, switch_y + _drop(symbols, SWITCH)))
    dc_y = max(y for _, y in drops) + layout.tap_mm
    centre = (drops[0][0] + drops[-1][0]) / 2
    items += [Line(x, y, x, dc_y) for x, y in drops]
    spd_x = drops[0][0] - layout.string_pitch_mm / 2
    items += [Line(min(spd_x, drops[0][0]), dc_y, max(x for x, _ in drops), dc_y), Line(spd_x, dc_y, spd_x, dc_y + layout.tap_mm),
              Place("spd", SPD, spd_x, dc_y + layout.tap_mm, {})]
    inverter_y = dc_y + layout.tap_mm
    items += [Line(centre, dc_y, centre, inverter_y), Place("inverter", INVERTER, centre, inverter_y, {"inverter": inverter})]
    y = inverter_y + _drop(symbols, INVERTER)
    if ac:
        items += [Place("cable", CABLE, centre, y, {"inverter": inverter})]
        y += _drop(symbols, CABLE)
        items += [Place("breaker", BREAKER, centre, y, {"inverter": inverter})]
        y += _drop(symbols, BREAKER)
    if y + 2 * text > zone["y_mm"] + zone["height_mm"] - layout.margin_mm:
        raise DiagramError(f"inverter {inverter}: the diagram needs {y + 2 * text:g} mm and the free zone ends earlier")
    return Page(f"INV-{inverter}", number, total, tuple(s["string"] for g in own for s in g.strings), tuple(items))


def pages(strings, symbols, zone, layout, ac=False):
    found = groups(strings)
    inverters = sorted({g.inverter for g in found})
    return tuple(page(i, [g for g in found if g.inverter == i], symbols, zone, layout, n, len(inverters), ac)
                 for n, i in enumerate(inverters, start=1))
