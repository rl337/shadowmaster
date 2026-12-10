"""Turn a shot's staging steps (verb calls) into a live Stage, and measure shadows on it."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from pyiv.files import Filesystem

from .errors import PlanError
from .model.figure import FigureLibrary
from .model.production import Production, Shot
from .noise import NoiseSource
from .stage import Stage, ShadowGeom
from .timeline import SAMPLE_RATE

STAGING_VERBS = ("rig_light", "move_light", "place_prop", "move_prop", "fade_prop", "mark_slide")
TIME_KEYS = ("start", "end")
_TIME = re.compile(r"^(?P<line>s\d+\.l\d+)\.(?P<edge>start|end)(?:(?P<sign>[+-])(?P<sec>\d+(?:\.\d+)?)s)?$")


@dataclass
class StagingContext:
    """What staging needs from the production: file paths and caption-cue times for this shot."""

    root: str | None = None
    shot_start: int = 0                     # the shot's first sample in scene time
    cues: dict[str, tuple[int, int]] = field(default_factory=dict)
    fs: Any = None

    def time(self, value) -> int:
        """Samples, or a narration-relative time like ``s02.l03.start+0.5s`` (shot-relative result)."""
        if isinstance(value, (int, float)):
            return int(value)
        m = _TIME.match(str(value).strip())
        if not m:
            raise PlanError(f"cannot read time {value!r}; use samples or e.g. s02.l03.start+0.5s")
        if m["line"] not in self.cues:
            raise PlanError(f"time {value!r} names line {m['line']}, which has no cue in this scene")
        start, end = self.cues[m["line"]]
        t = (start if m["edge"] == "start" else end) - self.shot_start
        if m["sec"]:
            offset = int(round(float(m["sec"]) * SAMPLE_RATE))
            t += offset if m["sign"] == "+" else -offset
        return t

    def slide(self, path: str) -> dict:
        full = str(PurePosixPath(self.root) / path) if self.root else path
        reader = self.fs.read_text if self.fs is not None else (lambda p: open(p).read())
        return json.loads(reader(full))


def apply_step(stage: Stage, figures: FigureLibrary, verb: str, params: dict, ctx: StagingContext | None = None) -> None:
    ctx = ctx or StagingContext()
    params = dict(params)
    params.pop("scene", None)
    for key in TIME_KEYS:
        if key in params and params[key] is not None:
            params[key] = ctx.time(params[key])
    if "draw_s" in params:
        params["draw"] = int(round(float(params.pop("draw_s")) * SAMPLE_RATE))
    if verb == "rig_light":
        if "slide" in params:
            params["slide_doc"] = ctx.slide(params.pop("slide"))
        stage.rig_light(**params)
    elif verb == "move_light":
        stage.move_light(**params)
    elif verb == "place_prop":
        fig = figures.get(params.pop("figure"))
        stage.place_prop(figure=fig, **params)
    elif verb == "move_prop":
        stage.move_prop(**params)
    elif verb == "fade_prop":
        stage.fade_prop(**params)
    elif verb == "mark_slide":
        stage.mark_slide(**params)
    else:
        raise PlanError(f"staging step {verb} is not a staging verb ({', '.join(STAGING_VERBS)})")


def apply_overrides(stage: Stage, overrides: dict | None) -> None:
    """Overrides like ``K.flicker_seed: 7`` or ``K.size_cm: 4`` after staging."""
    for key, value in (overrides or {}).items():
        light_id, _, attr = key.partition(".")
        light = stage.lights.get(light_id)
        if light is None:
            raise PlanError(f"override names unknown light {light_id}")
        if attr == "flicker_seed":
            light.flicker_seed = int(value)
        elif attr == "size_cm":
            light.size_cm = float(value)
        elif attr in light.tracks:
            light.tracks[attr].base = float(value)
        else:
            raise PlanError(f"cannot override {key}")


class ShotStager:
    def __init__(self, noise: NoiseSource, fs: Filesystem):
        self.noise = noise
        self.fs = fs

    def new_stage(self, production: Production | None) -> Stage:
        from .verbs.base import DEFAULT_BANDS

        if production is None:
            return Stage(300.0, dict(DEFAULT_BANDS), self.noise)
        return Stage(production.lamp_distance_cm, {k: b.depth_cm for k, b in production.bands.items()}, self.noise)

    def stage(self, production: Production, figures: FigureLibrary, shot: Shot, overrides: dict | None = None) -> Stage:
        if shot.staging is None:
            raise PlanError(f"shot {shot.id} has no staging yet")
        stage = self.new_stage(production)
        ctx = self.context(production, shot)
        for step in copy.deepcopy(shot.staging):
            for verb, params in (step.get("do") or {}).items():
                apply_step(stage, figures, verb, params or {}, ctx)
        apply_overrides(stage, overrides)
        return stage


    def context(self, production: Production, shot: Shot) -> StagingContext:
        from .captions import plan_cues, shot_windows

        shot_start = next(a for sid, a, _ in shot_windows(production, shot.scene) if sid == shot.id)
        cues = {c.line_id: (c.start, c.end) for c in plan_cues(production, shot.scene)}
        return StagingContext(production.root, shot_start, cues, self.fs)


class Ruler:
    """Measures a shadow the way a person would: rasterise it finely and read its extent."""

    def __init__(self, px_per_cm: float = 10.0):
        self.k = px_per_cm

    def extent(self, geom: ShadowGeom, parts: list[str] | None = None) -> tuple[float, float, float, float] | None:
        x0, y0, x1, y1 = geom.bbox
        pad = 2.0
        w = int(np.ceil((x1 - x0 + 2 * pad) * self.k))
        h = int(np.ceil((y1 - y0 + 2 * pad) * self.k))
        img = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(img)
        to_px = lambda pts: [((x - x0 + pad) * self.k, (y1 + pad - y) * self.k) for x, y in pts]  # noqa: E731
        for name, (outline, holes) in geom.parts.items():
            if parts is not None and name not in parts:
                continue
            draw.polygon(to_px(outline), fill=255)
            for hole in holes:
                draw.polygon(to_px(hole), fill=0)
        m = np.asarray(img) > 127
        if not m.any():
            return None
        rows = np.where(m.any(axis=1))[0]
        cols = np.where(m.any(axis=0))[0]
        left = cols[0] / self.k + x0 - pad
        right = (cols[-1] + 1) / self.k + x0 - pad
        top = y1 + pad - rows[0] / self.k
        bottom = y1 + pad - (rows[-1] + 1) / self.k
        return left, bottom, right, top
