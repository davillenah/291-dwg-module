"""Our own codes and bilingual names of the tray models and parts (`data/names.json`), free of any maker.

    code("ladder", 300, 90)                -> "BN-ESC-300x90"
    code("ladder", 300, 90, "elbow90")     -> "BN-ESC-C90-300x90"
    code("ladder", 300, 90, gauge="18", finish="Z") -> "BN-ESC-300x90-18Z"
    part("bolt", "M6x25")                  -> {"code": "SB-BUL-M6x25", "name": {"en": ..., "es": ...}}
"""
import json
from functools import lru_cache
from pathlib import Path

from drawingharness.core.errors import ParameterError

PART_FITTINGS = {"straight": "straight", "tee": "tee", "cross": "cross", "reducer": "reduction_central"}


@lru_cache(maxsize=1)
def names():
    return json.loads((Path(__file__).with_name("data") / "names.json").read_text(encoding="utf-8"))


def fitting_of(part, angle_deg=None):
    """The fitting of a part of a run (None for a part that is not a tray fitting, such as a support)."""
    if part == "elbow":
        if angle_deg is not None and abs(angle_deg - 45) < 1:
            return "elbow45"
        if angle_deg is not None and abs(angle_deg - 90) < 1:
            return "elbow90"
        return "elbow_adjustable"
    return PART_FITTINGS.get(part)


def code(kind, width_mm, height_mm, fitting="straight", gauge="", finish=""):
    table = names()
    if kind not in table["kinds"]:
        raise ParameterError(f"tray kind {kind!r} is unknown; use one of: {', '.join(table['kinds'])}")
    if fitting not in table["fittings"]:
        raise ParameterError(f"tray fitting {fitting!r} is unknown; use one of: {', '.join(table['fittings'])}")
    parts = [table["prefix"], table["kinds"][kind]["code"], table["fittings"][fitting]["code"],
             f"{round(width_mm)}x{round(height_mm)}"]
    return "-".join(p for p in parts if p) + (f"-{gauge}{finish}" if gauge or finish else "")


def name(kind, fitting="straight"):
    table = names()
    k, f = table["kinds"][kind]["name"], table["fittings"][fitting]["name"]
    return {lang: f"{f[lang]} ({k[lang]})" for lang in ("en", "es")}


def part(key, size):
    """The code and bilingual name of a support or fastener: SB-BUL-M8x25."""
    hardware = names()["hardware"]
    if key not in hardware["parts"]:
        raise ParameterError(f"tray part {key!r} is unknown; use one of: {', '.join(hardware['parts'])}")
    item = hardware["parts"][key]
    return {"code": "-".join((hardware["prefix"], item["code"], size)), "name": dict(item["name"])}
