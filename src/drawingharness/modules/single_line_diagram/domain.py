"""Pure layout of single-line diagrams: one column per circuit hanging from a busbar, paginated to fit the free zone.

Coordinates are paper millimetres, origin upper left, y down. A symbol is placed by its upper port.

Devices form a tree through `upstream` (CHG-014): a device with no circuit and no upstream, of a type that is not a
group type, is an incomer of the board, drawn above the busbar at its left; any other device with no circuit is a
group (a residual-current device feeding several breakers), drawn hanging from the busbar with its own short busbar,
from which the columns of its circuits hang. A group is never split across sheets. With `table` the values of every
circuit are written in rows under the columns, their titles at the left.

CHG-039: a device of a circuit fed by another device of the same circuit sits at the foot of the machine (a switch-
disconnector beside the load): it is drawn after the cable, before the load. A device with no circuit that is fed from
above the busbar and feeds no circuit is head equipment (a fuse and its pilot lamps, a surge protector, a meter): its
chain hangs from the busbar in the first columns, before the circuits.
"""
from dataclasses import dataclass

from drawingharness.core.errors import DiagramError
from drawingharness.shared.diagrams import terminals
from drawingharness.shared.diagrams.devices import by_circuit
from drawingharness.shared.diagrams.scene import Line, Page, Place, Text


@dataclass(frozen=True)
class Table:
    """Rows written under the columns: their keys, titles, height and the text of a cell (key, circuit, device, feeder)."""
    rows: tuple
    titles: dict
    row_mm: float
    cell: object


def columns_per_page(zone_width_mm, layout):
    """How many circuit columns fit across the free zone."""
    return max(1, int((zone_width_mm - 2 * layout.margin_mm) // layout.circuit_pitch_mm))


def _symbol_of(device, mapping):
    """Symbol of a device type; a type with no symbol mapped is an error."""
    try:
        return mapping["protection"][device["type"]]
    except KeyError:
        raise DiagramError(f"device {device['id']}: no symbol is mapped for {device['type']!r}") from None


def _chain(circuit, device, feeder, mapping, foot=()):
    """Symbols hanging from the busbar, in order, each with the values its labels need. Missing mapping is an error."""
    try:
        chain = []
        if device:
            values = {**device, "phases": circuit["phases"]}
            residual = device.get("rcd_ma") and mapping["with_residual_current"][device["type"]]
            chain += [("protection", symbol, values) for symbol in residual or [mapping["protection"][device["type"]]]]
        if feeder:
            chain.append(("cable", mapping["cable"], feeder))
        chain += [("protection", mapping["protection"][d["type"]], {**d, "phases": circuit["phases"]}) for d in foot]
        chain.append(("load", mapping["load"][circuit["kind"]], circuit))
    except KeyError as error:
        raise DiagramError(f"circuit {circuit['id']}: no symbol is mapped for {error.args[0]!r}") from None
    return chain


def _down(symbol, symbols):
    """Distance from the upper port to the lower one, or the height of a terminal symbol."""
    bottom = symbols[symbol].get("bottom")
    return bottom[1] if bottom else symbols[symbol]["height"]


def _column(circuit, chain, x, top_y, symbols, layout, limit_y):
    """Items of one circuit: the tap from the busbar, the chain of symbols joined port to port and the description."""
    items, y = [Line(x, top_y, x, top_y + layout.tap_mm)], top_y + layout.tap_mm
    for kind, symbol, values in chain:
        items.append(Place(kind, symbol, x, y, values))
        y += _down(symbol, symbols)
    label_y = y + layout.label_gap_mm
    if label_y > limit_y:
        raise DiagramError(f"circuit {circuit['id']}: its column needs {label_y:g} mm and the free zone ends at {limit_y:g} mm")
    items.append(Text(x, label_y, layout.text_height_mm, circuit["description"]))
    return items


def head_chains(devices, incomers, reached):
    """Chains of head equipment: devices with no circuit, not incomers, that feed no circuit; each from its root down."""
    ids = {d["id"] for d in incomers} | reached
    head = [d for d in devices if not d.get("circuit") and d["id"] not in ids]
    names = {d["id"] for d in head}
    chains = []
    for root in (d for d in head if d.get("upstream") not in names):
        chain, current = [root], root
        while True:
            below = [d for d in head if d.get("upstream") == current["id"]]
            if not below:
                break
            current = below[0]
            chain.append(current)
        chains.append(chain)
    return chains


def unfused(devices, pilot_types, fuse_types):
    """Ids of the pilot lamps not fed through a fuse: signalling is protected with fuses, never a breaker."""
    by_id = {d["id"]: d for d in devices}
    return sorted(d["id"] for d in devices if d["type"] in pilot_types
                  and by_id.get(d.get("upstream"), {}).get("type") not in fuse_types)


def structure(circuits, devices, group_types):
    """(units, incomers) of a board: units in circuit order, each ("circuit", circuit) or ("group", device, [circuits]),
    after the chains of head equipment ("head", [devices]); incomers are the devices above the busbar."""
    by_id = {d["id"]: d for d in devices}
    first, _ = by_circuit(devices)

    def incomer(d):
        """A device above the busbar: no circuit, no upstream, not a group type."""
        return not d.get("circuit") and not d.get("upstream") and d["type"] not in group_types

    units, seen, incomers, reached = [], {}, [], set()
    for c in circuits:
        group, up = None, first.get(c["id"], {}).get("upstream")
        while up and up in by_id:
            parent = by_id[up]
            if incomer(parent):
                incomers += [parent] if parent not in incomers else []
                break
            group = group or parent
            reached.add(parent["id"])
            up = parent.get("upstream")
        if group is None:
            units.append(("circuit", c))
        elif group["id"] in seen:
            seen[group["id"]][2].append(c)
        else:
            seen[group["id"]] = ("group", group, [c])
            units.append(seen[group["id"]])
    incomers += [d for d in devices if not d.get("circuit") and not d.get("upstream") and d["type"] not in group_types
                 and d not in incomers and any(x.get("upstream") == d["id"] for x in devices)]
    heads = [("head", chain) for chain in head_chains(devices, incomers, reached)] if circuits else []
    return heads + units, incomers


def _width(unit):
    """Columns a unit takes: one, or one per circuit of a group."""
    return len(unit[2]) if unit[0] == "group" else 1


def _head(chain, x, bus_y, ctx):
    """A chain of head equipment hanging from the busbar, its last tag below it."""
    layout, y = ctx.layout, bus_y + ctx.layout.tap_mm
    items = [Line(x, bus_y, x, y)]
    for d in chain:
        symbol = _symbol_of(d, ctx.mapping)
        items.append(Place("protection", symbol, x, y, {**d, "phases": d.get("phases", 3)}))
        y += _down(symbol, ctx.symbols)
    if y + layout.label_gap_mm > ctx.limit_y:
        raise DiagramError(f"device {chain[0]['id']}: its column does not fit the free zone")
    return items + [Text(x, y + layout.label_gap_mm, layout.text_height_mm, chain[-1].get("description") or chain[-1]["id"])]


def _pages(units, per_page):
    """The units packed on sheets in order; a group never splits."""
    pages, current = [], []
    for unit in units:
        if _width(unit) > per_page:
            raise DiagramError(f"group {unit[1]['id']}: its {_width(unit)} circuits do not fit the {per_page} columns of a sheet")
        if sum(_width(u) for u in current) + _width(unit) > per_page:
            pages.append(current)
            current = []
        current.append(unit)
    return pages + [current] if current or not pages else pages


@dataclass(frozen=True)
class _Context:
    by_device: dict
    by_feeder: dict
    symbols: dict
    mapping: dict
    layout: object
    limit_y: float
    table: Table = None
    foot: dict = None


def plan_board(board, circuits, devices, feeders, symbols, mapping, zone, layout, table=None, group_types=("rccb",)):
    """Pages of one board. ``zone`` is ``{"x_mm", "y_mm", "width_mm", "height_mm"}``; ``symbols`` maps ids to port data."""
    units, incomers = structure(circuits, devices, group_types)
    slots = max(len(incomers), 1 if table else 0)
    per_page = columns_per_page(zone["width_mm"], layout) - slots
    if per_page < 1:
        raise DiagramError(f"board {board['id']}: the incomers and the table titles leave no column for circuits")
    raise_y = max((_down(_symbol_of(d, mapping), symbols) for d in incomers), default=0) + (2 * layout.tap_mm if incomers else 0)
    bus_y = zone["y_mm"] + layout.margin_mm + 2 * layout.text_height_mm + raise_y
    heads, foot = by_circuit(devices)
    ctx = _Context(heads, {f["circuit"]: f for f in feeders}, symbols, mapping, layout, zone["y_mm"] + zone["height_mm"] - layout.margin_mm,
                   table, foot)
    groups = _pages(units, per_page)
    left = zone["x_mm"] + layout.margin_mm
    return [_page(board, n, len(groups), group, incomers, left, slots, bus_y, ctx) for n, group in enumerate(groups, start=1)]


def _incomers(board, incomers, left, bus_y, ctx):
    """Every incomer above the busbar in the slots at its left: supply line, device, line down to the busbar."""
    layout, items = ctx.layout, []
    for k, device in enumerate(incomers):
        x = left + (k + 0.5) * layout.circuit_pitch_mm
        symbol = _symbol_of(device, ctx.mapping)
        y = bus_y - layout.tap_mm - _down(symbol, ctx.symbols)
        items += [Line(x, y - layout.tap_mm, x, y), Place("protection", symbol, x, y, {**device, "phases": 3}),
                  Line(x, y + _down(symbol, ctx.symbols), x, bus_y)]
    return items


def _group(unit, xs, bus_y, ctx):
    """A group device hanging from the busbar over its circuits, its own short busbar, and their columns."""
    _, device, circuits = unit
    layout, symbol = ctx.layout, _symbol_of(device, ctx.mapping)
    x = (xs[0] + xs[-1]) / 2
    y = bus_y + layout.tap_mm
    sub = y + _down(symbol, ctx.symbols) + layout.tap_mm
    items = [Line(x, bus_y, x, y), Place("protection", symbol, x, y, {**device, "phases": max(c["phases"] for c in circuits)}),
             Line(x, sub - layout.tap_mm, x, sub), Line(xs[0], sub, xs[-1], sub)]
    for c, cx in zip(circuits, xs):
        items += _column(c, _circuit_chain(c, ctx), cx, sub, ctx.symbols, layout, ctx.limit_y)
    return items


def _table(placed, left, label_y, ctx):
    """The rows of the table under the columns, their titles in the first slot."""
    t, layout = ctx.table, ctx.layout
    if t is None or not placed:
        return []
    top = label_y + layout.label_gap_mm
    if top + len(t.rows) * t.row_mm > ctx.limit_y:
        raise DiagramError(f"the table needs {top + len(t.rows) * t.row_mm:g} mm and the free zone ends at {ctx.limit_y:g} mm")
    right = placed[-1][1] + layout.circuit_pitch_mm / 2
    items = []
    for r, key in enumerate(t.rows):
        y = top + r * t.row_mm
        items += [Line(left, y, right, y), Text(left + layout.circuit_pitch_mm - 2, y + t.row_mm * 0.7, layout.text_height_mm, t.titles[key], "end")]
        items += [Text(x, y + t.row_mm * 0.7, layout.text_height_mm,
                       t.cell(key, c, ctx.by_device.get(c["id"]), ctx.by_feeder.get(c["id"]))) for c, x in placed]
    return items + [Line(left, top + len(t.rows) * t.row_mm, right, top + len(t.rows) * t.row_mm)]


def _page(board, number, total, units, incomers, left, slots, bus_y, ctx):
    """Items of one sheet: board title, incomers, busbar, the units side by side and the table under them."""
    layout = ctx.layout
    items = [Text(left, (bus_y if not incomers else bus_y - _top_of(incomers, ctx)) - layout.text_height_mm,
                  layout.text_height_mm, board["name"], "start")]
    items += _incomers(board, incomers, left, bus_y, ctx)
    start = left + slots * layout.circuit_pitch_mm
    count = sum(_width(u) for u in units)
    if count or incomers:
        items.append(Line(left if incomers else start, bus_y, start + count * layout.circuit_pitch_mm, bus_y))
    placed, i = [], 0
    for unit in units:
        xs = [start + (i + k + 0.5) * layout.circuit_pitch_mm for k in range(_width(unit))]
        if unit[0] == "head":
            items += _head(unit[1], xs[0], bus_y, ctx)
        elif unit[0] == "group":
            items += _group(unit, xs, bus_y, ctx)
            placed += list(zip(unit[2], xs))
        else:
            c = unit[1]
            items += _column(c, _circuit_chain(c, ctx), xs[0], bus_y, ctx.symbols, layout, ctx.limit_y)
            placed.append((c, xs[0]))
        i += _width(unit)
    labels = [item.y for item in items if isinstance(item, Text) and item.anchor == "middle"]
    items += _table(placed, left, max(labels, default=bus_y), ctx)
    circuits = tuple(c["id"] for c, _ in placed)
    return Page(board["id"], number, total, circuits, terminals.cut_at_terminals(items, terminals.spans(ctx.symbols)))


def _circuit_chain(c, ctx):
    """Symbols of one circuit column, with the devices at the foot of the machine."""
    return _chain(c, ctx.by_device.get(c["id"]), ctx.by_feeder.get(c["id"]), ctx.mapping, (ctx.foot or {}).get(c["id"], ()))


def _top_of(incomers, ctx):
    """How far above the busbar the supply line of the incomers starts."""
    return max(_down(_symbol_of(d, ctx.mapping), ctx.symbols) for d in incomers) + 2 * ctx.layout.tap_mm


def unprotected(circuits, devices):
    """Ids of the circuits that have no protection device in the data."""
    covered = {d.get("circuit") for d in devices}
    return sorted(c["id"] for c in circuits if c["id"] not in covered)
