"""Puppets and set pieces as jointed silhouettes.

Coordinates are centimetres in the figure's own plane (x right, y up). Each
part's outline is drawn around its own pivot at (0, 0); a child part hangs from
``pivot`` in its parent's coordinates. Holes are cut-outs (lacework, lake
cut-outs) that let light through.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import yaml
from pyiv.files import Filesystem

from ..errors import PlanError

Point = tuple[float, float]


@dataclass(frozen=True)
class Material:
    """How a hide or card passes light. Opacity 1 is a black shadow; dyed hide tints."""

    name: str
    opacity: float = 1.0
    tint: tuple[float, float, float] = (0.0, 0.0, 0.0)


MATERIALS = {
    "opaque_hide": Material("opaque_hide", 1.0),
    "card": Material("card", 1.0),
    "translucent_dye": Material("translucent_dye", 0.65, (0.75, 0.35, 0.15)),
    "scrim": Material("scrim", 0.35),
}


def material(spec: str | dict | None) -> Material:
    if spec is None:
        return MATERIALS["opaque_hide"]
    if isinstance(spec, dict):
        tint = spec.get("tint", "#000000")
        return Material(spec.get("name", "custom"), float(spec.get("opacity", 1.0)), _hex(tint))
    if spec in MATERIALS:
        return MATERIALS[spec]
    raise PlanError(f"unknown material {spec}")


def _hex(color: str) -> tuple[float, float, float]:
    c = color.lstrip("#")
    return tuple(int(c[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


@dataclass
class Part:
    name: str
    outline: list[Point]
    holes: list[list[Point]] = field(default_factory=list)
    parent: str | None = None
    pivot: Point = (0.0, 0.0)
    angle_deg: float = 0.0


@dataclass
class Rod:
    part: str
    kind: str  # main | hand
    at: Point | None = None   # where the stick meets the figure (figure coordinates); None = not drawn
    length: float = 80.0      # how far the stick runs straight down from ``at``
    width: float = 0.8        # stick thickness

    def outline(self) -> list[Point] | None:
        """The stick's silhouette: a thin bar from ``at`` straight down, held from below the stage."""
        if self.at is None:
            return None
        x, y = self.at
        w = self.width / 2
        return [(x - w, y), (x + w, y), (x + w, y - self.length), (x - w, y - self.length)]


@dataclass
class Figure:
    id: str
    parts: dict[str, Part]
    rods: list[Rod] = field(default_factory=list)
    material: Material = MATERIALS["opaque_hide"]
    fullbleed: bool = False  # a set piece whose ends and bottom must never show on screen

    @property
    def joints(self) -> list[tuple[str, str]]:
        return [(p.parent, p.name) for p in self.parts.values() if p.parent]

    def posed(self, angles: dict[str, float] | None = None) -> dict[str, tuple[list[Point], list[list[Point]]]]:
        """World-plane outlines (relative to the figure origin) for every part."""
        angles = angles or {}
        frames: dict[str, tuple[float, float, float]] = {}

        def frame(name: str) -> tuple[float, float, float]:
            if name in frames:
                return frames[name]
            part = self.parts[name]
            a = math.radians(angles.get(name, part.angle_deg))
            if part.parent is None:
                f = (part.pivot[0], part.pivot[1], a)
            else:
                px, py, pa = frame(part.parent)
                c, s = math.cos(pa), math.sin(pa)
                f = (px + c * part.pivot[0] - s * part.pivot[1], py + s * part.pivot[0] + c * part.pivot[1], pa + a)
            frames[name] = f
            return f

        out = {}
        for name, part in self.parts.items():
            x0, y0, a = frame(name)
            c, s = math.cos(a), math.sin(a)
            tf = lambda pts: [(x0 + c * x - s * y, y0 + s * x + c * y) for x, y in pts]  # noqa: E731
            out[name] = (tf(part.outline), [tf(h) for h in part.holes])
        return out

    def bounds(self) -> tuple[float, float, float, float]:
        xs, ys = [], []
        for outline, _ in self.posed().values():
            xs += [p[0] for p in outline]
            ys += [p[1] for p in outline]
        return min(xs), min(ys), max(xs), max(ys)


# Default part shapes, so a builder can name parts before drawing them.
PART_TEMPLATES: dict[str, dict] = {
    "torso": {"outline": [(-7, 0), (7, 0), (8, 38), (-8, 38)], "pivot": (0, 0)},
    "head": {"outline": [(-6, 0), (6, 0), (7, 10), (0, 16), (-7, 10)], "pivot": (0, 39)},
    "upper_arm": {"outline": [(-2.5, 0), (2.5, 0), (2, -20), (-2, -20)], "pivot": (8, 34)},
    "forearm": {"outline": [(-2, 0), (2, 0), (1.5, -19), (-1.5, -19)], "pivot": (0, -20)},
    "legs": {"outline": [(-7, 0), (7, 0), (6, -34), (-6, -34)], "pivot": (0, 0)},
}


def figure_from_spec(spec: dict) -> Figure:
    """Build a figure from a YAML/verb spec. Parts may be names (templates) or full dicts."""
    fid = spec["id"]
    raw_parts = spec.get("parts") or []
    joints = {tuple(j)[1]: tuple(j)[0] for j in spec.get("joints", [])}
    parts: dict[str, Part] = {}
    for raw in raw_parts:
        if isinstance(raw, str):
            if raw not in PART_TEMPLATES:
                raise PlanError(f"figure {fid}: no template for part {raw}; give an outline")
            raw = {"name": raw, **PART_TEMPLATES[raw]}
        name = raw["name"]
        parts[name] = Part(
            name=name,
            outline=[tuple(p) for p in raw["outline"]],
            holes=[[tuple(p) for p in h] for h in raw.get("holes", [])],
            parent=raw.get("parent", joints.get(name)),
            pivot=tuple(raw.get("pivot", (0, 0))),
            angle_deg=float(raw.get("angle_deg", 0)),
        )
    if not parts:
        raise PlanError(f"figure {fid}: no parts")
    for child, parent in joints.items():
        if child not in parts or parent not in parts:
            raise PlanError(f"figure {fid}: joint {parent}-{child} names a missing part")
        parts[child].parent = parent
    roots = [p for p in parts.values() if p.parent is None]
    if len(roots) != 1:
        raise PlanError(f"figure {fid}: expected one root part, found {len(roots)}")
    rods = [Rod(r["part"], r.get("kind", "main"), tuple(r["at"]) if r.get("at") else None,
                float(r.get("length", 80.0)), float(r.get("width", 0.8))) for r in spec.get("rods", [])]
    for r in rods:
        if r.part not in parts:
            raise PlanError(f"figure {fid}: rod on missing part {r.part}")
    return Figure(fid, parts, rods, material(spec.get("material")), bool(spec.get("fullbleed", False)))


BUILTIN_FIGURES: dict[str, dict] = {
    "test_card_20cm": {
        "id": "test_card_20cm",
        "material": "card",
        "parts": [{"name": "card", "outline": [(-10, 0), (10, 0), (10, 20), (-10, 20)]}],
    },
}


class FigureLibrary:
    """Figures defined in this session, then the production's figures, then built-ins."""

    def __init__(self, fs: Filesystem, figures_dir: str | None = None):
        self.fs = fs
        self.figures_dir = figures_dir
        self.defined: dict[str, Figure] = {}

    def define(self, spec: dict) -> Figure:
        fig = figure_from_spec(spec)
        self.defined[fig.id] = fig
        return fig

    def get(self, fid: str) -> Figure:
        if fid in self.defined:
            return self.defined[fid]
        if self.figures_dir:
            path = f"{self.figures_dir}/{fid}.yaml"
            if self.fs.exists(path):
                fig = figure_from_spec(yaml.safe_load(self.fs.read_text(path)))
                self.defined[fid] = fig
                return fig
        if fid in BUILTIN_FIGURES:
            return figure_from_spec(BUILTIN_FIGURES[fid])
        raise PlanError(f"unknown figure {fid}")
