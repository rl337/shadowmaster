"""Raster renderer: one shadow pass per lamp, summed on the screen cloth.

Each lamp lights the cloth with an inverse-square-and-cosine hot spot in its
own colour. Every prop that lamp casts blocks part of that light; edges are
blurred by the penumbra the lamp's size gives at the prop's depth. Passes add,
so two coloured lamps give two coloured shadows, as on a real screen.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..stage import ShadowGeom, Stage


@dataclass(frozen=True)
class RenderProfile:
    name: str
    width: int
    height: int
    screen_width_cm: float = 400.0

    @property
    def px_per_cm(self) -> float:
        return self.width / self.screen_width_cm

    @property
    def screen_height_cm(self) -> float:
        return self.screen_width_cm * self.height / self.width


PROFILES = {
    "preview": RenderProfile("preview", 320, 180),
    "laptop": RenderProfile("laptop", 960, 540),
    "master": RenderProfile("master", 1920, 1080),
}

CLOTH = np.array([0.93, 0.90, 0.84])  # off-white cotton screen


class FrameRenderer(ABC):
    @abstractmethod
    def render(self, stage: Stage, t: int) -> np.ndarray:
        """Return an HxWx3 uint8 frame of the screen as the audience sees it at sample t."""


class RasterRenderer(FrameRenderer):
    def __init__(self, profile: RenderProfile):
        self.profile = profile
        p = profile
        from .acetate import AcetateRenderer

        self.acetate = AcetateRenderer(p.width, p.height, p.px_per_cm, p.screen_width_cm, p.screen_height_cm)
        xs = (np.arange(p.width) + 0.5) / p.px_per_cm - p.screen_width_cm / 2
        ys = p.screen_height_cm / 2 - (np.arange(p.height) + 0.5) / p.px_per_cm
        self.sx, self.sy = np.meshgrid(xs, ys)

    def to_px(self, pts):
        p = self.profile
        return [((x + p.screen_width_cm / 2) * p.px_per_cm, (p.screen_height_cm / 2 - y) * p.px_per_cm) for x, y in pts]

    def mask(self, geom: ShadowGeom, parts: list[str] | None = None, blur: bool = True,
             penumbra_cm: float | None = None) -> np.ndarray:
        """Coverage in [0, 1] of a shadow (optionally only some parts), with penumbra blur."""
        p = self.profile
        img = Image.new("L", (p.width, p.height), 0)
        draw = ImageDraw.Draw(img)
        for name, (outline, holes) in geom.parts.items():
            if parts is not None and name not in parts:
                continue
            draw.polygon(self.to_px(outline), fill=255)
            for h in holes:
                draw.polygon(self.to_px(h), fill=0)
        radius = (geom.penumbra_cm if penumbra_cm is None else penumbra_cm) * p.px_per_cm / 2
        if blur and radius > 0.25:
            img = img.filter(ImageFilter.GaussianBlur(radius))
        return np.asarray(img, dtype=np.float32) / 255.0

    def render(self, stage: Stage, t: int) -> np.ndarray:
        light_sum = np.zeros(self.sx.shape + (3,), dtype=np.float32)
        for light in stage.lights.values():
            state = light.state(t, stage.noise)
            if state["intensity"] <= 0:
                continue
            color = np.asarray(light.color, dtype=np.float32)
            if light.slide is not None:
                # Focused projector: light lands only where the slide sends it.
                # Its back still shapes the source the puppets see (penumbra), not where the light lands.
                field = self.acetate.transmission(light, light.slide, t).astype(np.float32).copy()
                comps = [(c, c.weight, field) for c in light.components(light.position(t)[2])]
            else:
                comps = [(c, c.weight, stage.light_falloff(light, t, self.sx, self.sy, c).astype(np.float32)[..., None])
                         for c in light.components(light.position(t)[2])]
            for index, (comp, weight, field) in enumerate(comps):
                transmit = np.ones_like(light_sum)
                for prop in stage.props.values():
                    geom = stage.shadow(prop.id, light.id, t)
                    if geom is None:
                        continue
                    penumbra = geom.components[index][1]
                    m = self.mask(geom, penumbra_cm=penumbra)[..., None]
                    mat = prop.figure.material
                    opacity = mat.opacity * prop.opacity.at(t)
                    transmit *= 1.0 - m * opacity * (1.0 - np.asarray(mat.tint, dtype=np.float32))
                light_sum += state["intensity"] * weight * field * color * transmit
        rgb = CLOTH * light_sum
        # Soft highlight roll-off (like film or the eye) so stacked lamps don't clip detail away.
        rgb = 1.0 - np.exp(-1.25 * rgb)
        rgb = np.clip(rgb / (1.0 - np.exp(-1.25)), 0.0, 1.0) ** (1 / 2.2)
        return (rgb * 255 + 0.5).astype(np.uint8)
