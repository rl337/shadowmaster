"""Live stage state: rigged lamps and placed props, animated on the sample clock."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from . import optics
from .errors import PlanError
from .model.figure import Figure, _hex
from .noise import NoiseSource
from .timeline import SAMPLES_PER_FRAME

LIGHT_KINDS = {
    # kind: (default colour, default intensity, flickers)
    "flame": ("#ffc880", 1.0, True),
    "electric": ("#dbe9ff", 1.0, False),
    "colored": ("#ffffff", 0.9, False),
    "wash": ("#ffe8c8", 0.3, False),
    # A classroom overhead projector: a focused rectangle filtered by an acetate slide.
    "overhead": ("#f2f5ff", 1.0, False),
}

# Which attribute each camera-like move animates.
MOVE_AXES = {
    "truck": "x",
    "pedestal": "y",
    "dolly": "z",
    "pan": "aim_x",
    "tilt": "aim_y",
    "intensity": "intensity",
}


def ease(kind: str, u: float) -> float:
    u = min(1.0, max(0.0, u))
    if kind in ("in_out", "smooth"):
        return u * u * (3 - 2 * u)
    if kind == "in":
        return u * u
    if kind == "out":
        return 1 - (1 - u) * (1 - u)
    return u


@dataclass
class Track:
    """A keyframed value: piecewise moves from ``start`` to ``end`` samples."""

    base: float
    moves: list[tuple[int, int, float, float, str]] = field(default_factory=list)

    def add(self, start: int, end: int, a: float, b: float, easing: str = "linear") -> None:
        if end < start:
            raise PlanError("move ends before it starts")
        self.moves.append((int(start), int(end), float(a), float(b), easing))
        self.moves.sort(key=lambda m: m[0])

    def at(self, t: int) -> float:
        """The latest-starting move that is running wins; otherwise hold the most recently finished move."""
        # moves is stably sorted by start, so list position breaks ties: the move added later wins.
        running = [(m[0], i, m) for i, m in enumerate(self.moves) if m[0] <= t < m[1]]
        if running:
            start, end, a, b, easing = max(running)[2]
            return a + (b - a) * ease(easing, (t - start) / (end - start))
        finished = [(m[1], m[0], i, m) for i, m in enumerate(self.moves) if m[1] <= t]
        if finished:
            return max(finished)[3][3]
        return self.base


@dataclass
class Light:
    id: str
    kind: str
    color: tuple[float, float, float]
    size_cm: float
    bands: list[str]
    flicker_seed: int | None
    tracks: dict[str, Track]
    slide: Any = None  # render.acetate.Slide for an overhead projector
    top_cut: dict | None = None  # barn door: {y_cm, soft_cm, floor} dims the light above y_cm

    def state(self, t: int, noise: NoiseSource) -> dict:
        s = {k: tr.at(t) for k, tr in self.tracks.items()}
        if self.flicker_seed is not None:
            s["intensity"] *= 1.0 + 0.07 * noise.value(self.flicker_seed, t / SAMPLES_PER_FRAME)
        return s

    def position(self, t: int) -> tuple[float, float, float]:
        return self.tracks["x"].at(t), self.tracks["y"].at(t), self.tracks["z"].at(t)


@dataclass
class PlacedProp:
    id: str
    figure: Figure
    band: str
    depth_cm: float
    lights: list[str]
    x: Track
    y: Track
    angles: dict[str, float] = field(default_factory=dict)
    visible: list[tuple[int, int]] | None = None  # sample windows when on stage
    opacity: Track = field(default_factory=lambda: Track(1.0))  # 0 = faded out entirely

    def on_stage(self, t: int) -> bool:
        if self.opacity.at(t) <= 0.001:
            return False
        return self.visible is None or any(a <= t < b for a, b in self.visible)


@dataclass
class ShadowGeom:
    prop_id: str
    light_id: str
    parts: dict[str, tuple[list[tuple[float, float]], list[list[tuple[float, float]]]]]
    scale: float
    penumbra_cm: float
    bbox: tuple[float, float, float, float]


class Stage:
    def __init__(self, lamp_distance_cm: float, bands: dict[str, float], noise: NoiseSource):
        self.lamp_distance_cm = lamp_distance_cm
        self.bands = bands
        self.noise = noise
        self.lights: dict[str, Light] = {}
        self.props: dict[str, PlacedProp] = {}

    # --- rigging -----------------------------------------------------------
    def rig_light(self, id: str, kind: str, position_cm=None, size_cm: float = 2.0, color: str | None = None,
                  intensity: float | None = None, flicker_seed: int | None = None, bands=None,
                  slide_doc: dict | None = None, slide_center_cm=(0.0, 0.0), slide_width_cm: float = 300.0,
                  top_cut: dict | None = None, **_) -> Light:
        if kind not in LIGHT_KINDS:
            raise PlanError(f"unknown light kind {kind}")
        default_color, default_intensity, flickers = LIGHT_KINDS[kind]
        x, y, z = position_cm or (0, 0, self.lamp_distance_cm)
        if kind == "overhead":
            if slide_doc is None:
                raise PlanError(f"overhead projector {id} needs a slide")
            bands = list(bands or [])  # it projects past the puppets; nothing on stage blocks it
        else:
            bands = list(bands or self.bands)
        for b in bands:
            if b not in self.bands:
                raise PlanError(f"light {id}: unknown band {b}")
        tracks = {
            "x": Track(x), "y": Track(y), "z": Track(z), "aim_x": Track(0.0), "aim_y": Track(0.0),
            "intensity": Track(default_intensity if intensity is None else intensity),
        }
        slide = None
        if slide_doc is not None:
            from .render.acetate import Slide

            slide = Slide(slide_doc, tuple(slide_center_cm), float(slide_width_cm))
        light = Light(id, kind, _hex(color or default_color), float(size_cm), bands,
                      (flicker_seed if flicker_seed is not None else 1) if flickers else None, tracks, slide,
                      dict(top_cut) if top_cut else None)
        self.lights[id] = light
        return light

    def move_light(self, id: str, move: str, to: float, start: int, end: int, easing: str = "linear",
                   **params) -> Light:
        light = self._light(id)
        if move not in MOVE_AXES:
            raise PlanError(f"unknown light move {move}")
        track = light.tracks[MOVE_AXES[move]]
        frm = params.get("from", track.at(start))
        track.add(start, end, frm, to, easing)
        return light

    def place_prop(self, id: str, figure: Figure, band: str, x_cm: float = 0.0, y_cm: float = 0.0,
                   lights=None, visible=None, opacity: float = 1.0, **_) -> PlacedProp:
        if band not in self.bands:
            raise PlanError(f"prop {id}: unknown band {band}")
        prop = PlacedProp(id, figure, band, self.bands[band], list(lights or self.lights), Track(x_cm), Track(y_cm),
                          visible=[tuple(v) for v in visible] if visible else None, opacity=Track(float(opacity)))
        self.props[id] = prop
        return prop

    def move_prop(self, id: str, path, start: int, end: int, easing: str = "linear", **_) -> PlacedProp:
        """Follow every waypoint at constant speed; easing shapes the first and last legs."""
        prop = self._prop(id)
        points = [tuple(map(float, p)) for p in path]
        if len(points) < 2:
            raise PlanError(f"prop {id}: a path needs at least two points")
        legs = [math.dist(a, b) for a, b in zip(points, points[1:])]
        total = sum(legs) or 1.0
        t0, run = int(start), 0.0
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
            run += legs[i] if sum(legs) else total / len(legs)
            t1 = int(end) if i == len(legs) - 1 else int(start + (end - start) * run / total)
            if len(legs) == 1:
                leg_ease = easing
            elif i == 0 and easing in ("in", "in_out", "smooth"):
                leg_ease = "in"
            elif i == len(legs) - 1 and easing in ("out", "in_out", "smooth"):
                leg_ease = "out"
            else:
                leg_ease = "linear"
            prop.x.add(t0, t1, x0, x1, leg_ease)
            prop.y.add(t0, t1, y0, y1, leg_ease)
            t0 = t1
        return prop

    def fade_prop(self, id: str, to: float, start: int, end: int, easing: str = "in_out", **params) -> PlacedProp:
        prop = self._prop(id)
        frm = params.get("from", prop.opacity.at(start))
        prop.opacity.add(start, end, frm, to, easing)
        return prop

    def mark_slide(self, id: str, color: str = "#1f5fff", rivers=None, places=None, start: int = 0,
                   end: int | None = None, draw: int = 24_000, **_) -> Light:
        from .render.acetate import Mark

        light = self._light(id)
        if light.slide is None:
            raise PlanError(f"light {id} has no slide to mark")
        mark = Mark(light.slide.rivers(rivers), light.slide.places(places), _hex(color), int(start),
                    None if end is None else int(end), int(draw))
        light.slide.marks.append(mark)
        return light

    def _light(self, id: str) -> Light:
        if id not in self.lights:
            raise PlanError(f"unknown light {id}")
        return self.lights[id]

    def _prop(self, id: str) -> PlacedProp:
        if id not in self.props:
            raise PlanError(f"unknown prop {id}")
        return self.props[id]

    # --- optics ------------------------------------------------------------
    def casts(self, prop: PlacedProp, light: Light) -> bool:
        return light.id in prop.lights and prop.band in light.bands

    def shadow(self, prop_id: str, light_id: str, t: int) -> ShadowGeom | None:
        prop, light = self._prop(prop_id), self._light(light_id)
        if not self.casts(prop, light) or not prop.on_stage(t):
            return None
        lamp = light.position(t)
        d = prop.depth_cm
        ox, oy = prop.x.at(t), prop.y.at(t)
        parts = {}
        xs, ys = [], []
        for name, (outline, holes) in prop.figure.posed(prop.angles).items():
            proj = lambda pts: [optics.project((ox + px, oy + py), d, lamp) for px, py in pts]  # noqa: E731
            o = proj(outline)
            parts[name] = (o, [proj(h) for h in holes])
            xs += [p[0] for p in o]
            ys += [p[1] for p in o]
        return ShadowGeom(prop_id, light_id, parts, optics.scale(lamp[2], d),
                          optics.penumbra(light.size_cm, lamp[2], d), (min(xs), min(ys), max(xs), max(ys)))

    def light_falloff(self, light: Light, t: int, sx, sy):
        """Relative irradiance on the screen from a lamp: inverse square times cosine (cos^3)."""
        x, y, z = light.position(t)
        ax, ay = light.tracks["aim_x"].at(t), light.tracks["aim_y"].at(t)
        r2 = (sx - x - ax) ** 2 + (sy - y - ay) ** 2
        fall = (z * z / (z * z + r2)) ** 1.5
        if light.top_cut:
            # A barn door above the beam: light fades to ``floor`` over ``soft_cm`` above ``y_cm``.
            cut = light.top_cut
            u = (sy - float(cut["y_cm"])) / max(1e-6, float(cut.get("soft_cm", 20)))
            u = u.clip(0, 1) if hasattr(u, "clip") else min(1.0, max(0.0, u))
            fall = fall * (1 - (1 - float(cut.get("floor", 0.0))) * u * u * (3 - 2 * u))
        return fall


def band_depths(production) -> dict[str, float]:
    return {k: b.depth_cm for k, b in production.bands.items()}


__all__ = ["Stage", "Light", "PlacedProp", "ShadowGeom", "Track", "ease", "math"]
