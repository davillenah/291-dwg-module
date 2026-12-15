"""What the project declares for the structure sheets: survey of the existing structure, chosen support and access
geometry. Every value is declared (survey or design choice); the sheets derive only counts and spacings from them."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Level:
    name: str
    height_mm: float


@dataclass(frozen=True)
class GeneralPlan:
    code: str
    post_spacing_m: float
    first_post_m: float
    levels: tuple  # Level, from the ground up; the last is the top of the structure
    inverter_label: str
    joint_gap_m: float  # a gap between neighbour modules at least this wide is an expansion joint


@dataclass(frozen=True)
class Supports:
    code: str
    arm_length_mm: float
    overhang_mm: float  # of the arm beyond the first chord, on the side of the modules
    chord_spacing_mm: float
    chord_size_mm: float
    post_width_mm: float
    arm_spacing_mm: float
    walkway_width_mm: float
    tray_width_mm: float
    free_height_mm: float
    span_mm: float  # typical span between posts, drawn in plan
    labels: dict
    notes: tuple


@dataclass(frozen=True)
class Ladder:
    code: str
    climb_mm: float  # from the ground to the landing
    extension_mm: float  # of the stiles above the landing
    width_mm: float
    max_rung_spacing_mm: float
    cage_from_mm: float
    cage_width_mm: float
    cage_depth_mm: float
    hoop_spacing_mm: float
    labels: dict
    notes: tuple


@dataclass(frozen=True)
class Parameters:
    text_height_mm: float
    general: object = None
    supports: object = None
    ladder: object = None


def _general(root):
    if root.raw("general_plan", None) is None:
        return None
    g = root.section("general_plan")
    levels = tuple(Level(item.text("name"), item.number("height_mm", minimum=0)) for item in g.items("levels"))
    return GeneralPlan(g.text("drawing_code"), g.number("post_spacing_m", minimum=0.5), g.number("first_post_m", minimum=0),
                       levels, g.text("inverter_label"), g.number("joint_gap_m", minimum=0.001))


def _supports(root):
    if root.raw("supports", None) is None:
        return None
    s = root.section("supports")
    return Supports(s.text("drawing_code"), *(s.number(k, minimum=1) for k in (
        "arm_length_mm", "overhang_mm", "chord_spacing_mm", "chord_size_mm", "post_width_mm", "arm_spacing_mm",
        "walkway_width_mm", "tray_width_mm", "free_height_mm", "span_mm")),
        dict(s.section("labels").data), tuple(s.raw("notes", [])))


def _ladder(root):
    if root.raw("ladder", None) is None:
        return None
    s = root.section("ladder")
    return Ladder(s.text("drawing_code"), *(s.number(k, minimum=1) for k in (
        "climb_mm", "extension_mm", "width_mm", "max_rung_spacing_mm", "cage_from_mm", "cage_width_mm",
        "cage_depth_mm", "hoop_spacing_mm")), dict(s.section("labels").data), tuple(s.raw("notes", [])))


def parse(raw):
    root = ParameterReader(raw, "pv-structure")
    return Parameters(root.number("text_height_mm", minimum=1), _general(root), _supports(root), _ladder(root))
