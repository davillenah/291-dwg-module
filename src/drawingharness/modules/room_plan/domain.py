"""The plan: every room at its place on the floor with the luminaires and outlets of the other designs. Pure."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Device:
    kind: str  # luminaire, socket or socket_special
    tag: str
    x_m: float
    y_m: float


@dataclass(frozen=True)
class PlacedRoom:
    id: str
    name: str
    x_m: float
    y_m: float
    length_m: float
    width_m: float
    openings: tuple  # (x1, y1, x2, y2) on the floor
    devices: tuple
    issues: tuple  # sources that disagree or are missing


def _opening(origin, room, opening):
    a, b = opening["offset_m"], opening["offset_m"] + opening["width_m"]
    length, width = room["length_m"], room["width_m"]
    x1, y1, x2, y2 = {"south": (a, 0, b, 0), "east": (length, a, length, b),
                      "north": (length - a, width, length - b, width), "west": (0, width - a, 0, width - b)}[opening["wall"]]
    return (origin[0] + x1, origin[1] + y1, origin[0] + x2, origin[1] + y2)


def _size(lighting, power, tolerance):
    """Length and width of the room, and the issue when the two designs give it different sizes."""
    sizes = [(s["length_m"], s["width_m"]) for s in (lighting, power) if s]
    if len(sizes) == 2 and any(abs(a - b) > tolerance for a, b in zip(*sizes)):
        return sizes[0], ("size",)
    return sizes[0], ()


def place(rooms, lighting, power, gap_m, tolerance_m):
    """Rooms with an origin keep it; the others follow in a row along x, ``gap_m`` after the right edge so far."""
    lighting, power = {r["id"]: r for r in lighting}, {r["room"]: r for r in power}
    placed, edge = [], 0.0
    for room in rooms:
        lit, pow_ = lighting.get(room.lighting_room), power.get(room.power_room)
        issues = tuple(name for name, wanted, found in (("lighting", room.lighting_room, lit), ("power", room.power_room, pow_))
                       if wanted and not found)
        if not lit and not pow_:
            placed.append(PlacedRoom(room.id, room.name, edge, 0.0, 0.0, 0.0, (), (), issues))
            continue
        (length, width), mismatch = _size(lit, pow_, tolerance_m)
        origin = room.origin if room.origin else (edge + (gap_m if placed else 0.0), 0.0)
        devices = [Device("luminaire", p["tag"], origin[0] + p["x_m"], origin[1] + p["y_m"]) for p in (lit or {}).get("positions", ())]
        kind = "socket_special" if pow_ and pow_["family"] == "TUE" else "socket"
        devices += [Device(kind, o["tag"], origin[0] + o["x_m"], origin[1] + o["y_m"]) for o in (pow_ or {}).get("outlets", ())]
        openings = tuple(_opening(origin, pow_, o) for o in (pow_ or {}).get("openings", ()))
        placed.append(PlacedRoom(room.id, room.name, origin[0], origin[1], length, width, openings, tuple(devices),
                                 issues + mismatch))
        edge = max(edge, origin[0] + length)
    return tuple(placed)


def counts(placed):
    return {kind: sum(1 for r in placed for d in r.devices if d.kind == kind) for kind in ("luminaire", "socket", "socket_special")}
