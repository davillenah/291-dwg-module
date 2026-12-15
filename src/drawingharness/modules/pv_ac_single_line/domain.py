"""Pure layout of the AC single-line diagram of a photovoltaic installation. Paper millimetres, origin upper left, y down.

From the top: the board the installation feeds, the current transformer of the meter (with the meter beside it) when
the design gives its ratio, the general breaker and the residual-current device, the collector bar, and one column per
inverter with its breaker, its AC cable and the inverter.
"""
from drawingharness.core.errors import DiagramError
from drawingharness.shared.diagrams.scene import Line, Page, Place, Text

CT, METER, MAIN, RCD, BREAKER, CABLE, INVERTER = ("lv_ct", "lv_energy_meter_kwh", "lv_mccb_basic", "lv_rccb", "lv_mcb",
                                                  "lv_cable_run", "lv_inverter")
SYMBOLS = (CT, METER, MAIN, RCD, BREAKER, CABLE, INVERTER)


def _drop(symbols, symbol):
    bottom = symbols[symbol]["bottom"]
    return bottom[1] if bottom else symbols[symbol]["height"]


def _chain(x, y, chain, symbols, tap):
    """Symbols one under the other from ``y``, joined by short lines; returns the items and where the chain ends."""
    items = []
    for kind, symbol, values in chain:
        items += [Line(x, y, x, y + tap), Place(kind, symbol, x, y + tap, values)]
        y += tap + _drop(symbols, symbol)
    return items, y


def page(inverters, metered, symbols, zone, layout, board):
    """The items of the one page. ``inverters`` is their count; ``metered`` draws the CT and the meter."""
    left, text, tap = zone["x_mm"] + layout.margin_mm, layout.text_height_mm, layout.tap_mm
    width = inverters * layout.column_pitch_mm
    if width > zone["width_mm"] - 2 * layout.margin_mm:
        raise DiagramError(f"{inverters} inverters do not fit across the free zone")
    centre = left + width / 2
    top = zone["y_mm"] + layout.margin_mm + 2 * text
    items = [Text(centre, top - text, text, board, "middle"), Line(centre - width / 2 + layout.column_pitch_mm / 2, top,
                                                                    centre + width / 2 - layout.column_pitch_mm / 2, top)]
    head = ([("ct", CT, {})] if metered else []) + [("main", MAIN, {}), ("rcd", RCD, {})]
    found, y = _chain(centre, top, head, symbols, tap)
    items += found
    if metered:
        ct_y = top + tap
        meter_x = centre + layout.column_pitch_mm / 2
        sx, sy = symbols[CT]["secondary"]
        items += [Line(centre + sx, ct_y + sy, meter_x, ct_y + sy), Line(meter_x, ct_y + sy, meter_x, ct_y + sy + tap),
                  Place("meter", METER, meter_x, ct_y + sy + tap, {})]
    bar_y = y + tap
    xs = [left + (i + 0.5) * layout.column_pitch_mm for i in range(inverters)]
    items += [Line(centre, y, centre, bar_y), Line(min(xs + [centre]), bar_y, max(xs + [centre]), bar_y)]
    bottom = bar_y
    for number, x in enumerate(xs, start=1):
        found, end = _chain(x, bar_y, [("breaker", BREAKER, {"inverter": number}), ("cable", CABLE, {"inverter": number}),
                                       ("inverter", INVERTER, {"inverter": number})], symbols, tap)
        items += found
        bottom = max(bottom, end)
    if bottom + 2 * text > zone["y_mm"] + zone["height_mm"] - layout.margin_mm:
        raise DiagramError(f"the diagram needs {bottom + 2 * text:g} mm and the free zone ends earlier")
    return Page("AC", 1, 1, tuple(f"INV-{n}" for n in range(1, inverters + 1)), tuple(items))
