"""The classroom overhead projector: an acetate map laid on a light table.

An overhead projector throws a bright, sharply focused rectangle. Whatever is
on the acetate filters that light: black ink blocks it, and a transparent
marker passes only its own colour. So on the shadow screen the map reads as
dark lines inside a bright patch, and a river traced in blue marker glows blue.

Highlights are overlay sheets: a second acetate with the river already traced
in marker is laid on the glass at ``start`` and lifted off at ``end``. Acetate
is just plastic, so nothing on it animates. ``focus_cm`` sets how soft the
projector's focus is on the screen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..errors import PlanError


@dataclass
class Mark:
    rivers: list[str]
    places: list[str]
    color: tuple[float, float, float]
    start: int
    end: int | None


@dataclass
class Slide:
    """A map acetate placed so it lands ``width_cm`` wide, centred at ``center_cm`` on the screen."""

    doc: dict
    center_cm: tuple[float, float]
    width_cm: float
    focus_cm: float = 0.8   # projector focus: blur of the ink and marker on the screen
    edge_cm: float = 6.0    # softness of the bright patch's border (the stage aperture is out of the focal plane)
    vignette: float = 0.25  # how much dimmer the patch corners are than its centre (Fresnel/condenser falloff)
    marks: list[Mark] = field(default_factory=list)

    def __post_init__(self):
        west, south, east, north = self.doc["extent"]
        self.lat0 = math.radians((south + north) / 2)
        self.x_span = (east - west) * math.cos(self.lat0)
        self.y_span = north - south
        self.height_cm = self.width_cm * self.y_span / self.x_span

    def to_screen(self, lon: float, lat: float) -> tuple[float, float]:
        west, south, east, north = self.doc["extent"]
        u = (lon - west) * math.cos(self.lat0) / self.x_span
        v = (lat - south) / self.y_span
        return (self.center_cm[0] + (u - 0.5) * self.width_cm, self.center_cm[1] + (v - 0.5) * self.height_cm)

    def rivers(self, selector) -> list[str]:
        if selector == "all":
            return list(self.doc["rivers"])
        unknown = [r for r in selector or [] if r not in self.doc["rivers"]]
        if unknown:
            raise PlanError(f"map has no river {', '.join(unknown)}")
        return list(selector or [])

    def places(self, selector) -> list[str]:
        unknown = [p for p in selector or [] if p not in self.doc["places"]]
        if unknown:
            raise PlanError(f"map has no place {', '.join(unknown)}")
        return list(selector or [])


INK = 0.05          # transmission of black ink
MARKER_WIDTH = 2.4  # marker strokes are fatter than the ink rivers (cm on screen)


class AcetateRenderer:
    """Rasterises a slide's transmission (RGB in [0, 1]) for a screen grid; the base ink is cached."""

    def __init__(self, width: int, height: int, px_per_cm: float, screen_w_cm: float, screen_h_cm: float):
        self.w, self.h, self.k = width, height, px_per_cm
        self.sw, self.sh = screen_w_cm, screen_h_cm
        self._base: dict[int, np.ndarray] = {}
        self.font = _font(max(9, int(3.6 * px_per_cm)))

    def px(self, pt):
        return ((pt[0] + self.sw / 2) * self.k, (self.sh / 2 - pt[1]) * self.k)

    def _polyline(self, slide: Slide, points):
        return [self.px(slide.to_screen(*p)) for p in points]

    def base(self, slide: Slide) -> np.ndarray:
        key = id(slide)
        if key in self._base:
            return self._base[key]
        x0, y0 = slide.center_cm[0] - slide.width_cm / 2, slide.center_cm[1] + slide.height_cm / 2
        x1, y1 = slide.center_cm[0] + slide.width_cm / 2, slide.center_cm[1] - slide.height_cm / 2
        # The lit patch: its border is soft, and it is brightest in the middle.
        patch = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(patch).rectangle([self.px((x0, y0)), self.px((x1, y1))], fill=255)
        patch = patch.filter(ImageFilter.GaussianBlur(max(0.1, slide.edge_cm / 2) * self.k))
        lit = np.asarray(patch, dtype=np.float32) / 255.0
        ys, xs = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        cx, cy = self.px(slide.center_cm)
        r2 = ((xs - cx) / (slide.width_cm / 2 * self.k)) ** 2 + ((ys - cy) / (slide.height_cm / 2 * self.k)) ** 2
        lit *= 1.0 - slide.vignette * np.clip(r2 / 2, 0, 1)
        # The ink on the acetate, focused by the projector head.
        img = Image.new("L", (self.w, self.h), 255)
        d = ImageDraw.Draw(img)
        ink = int(INK * 255)
        line = max(1, int(0.6 * self.k))
        d.line(self._polyline(slide, slide.doc["outline"]), fill=ink, width=line, joint="curve")
        for lake in slide.doc.get("lakes", {}).values():
            d.polygon(self._polyline(slide, lake), outline=ink, fill=200)
        for river in slide.doc["rivers"].values():
            width = max(1, int((0.7 if river.get("rank", 2) == 1 else 0.4) * self.k))
            d.line(self._polyline(slide, river["points"]), fill=ink, width=width, joint="curve")
        img = img.filter(ImageFilter.GaussianBlur(max(0.1, slide.focus_cm / 2) * self.k))  # projector focus
        arr = lit * (np.asarray(img, dtype=np.float32) / 255.0)
        self._base[key] = arr
        return arr

    def transmission(self, slide: Slide, t: int) -> np.ndarray:
        base = self.base(slide)[..., None].repeat(3, axis=2)
        active = [m for m in slide.marks if m.start <= t and (m.end is None or t < m.end)]
        if not active:
            return base
        layer = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for mark in active:
            rgb = tuple(int(c * 255) for c in mark.color)
            for rid in mark.rivers:
                pts = self._polyline(slide, slide.doc["rivers"][rid]["points"])
                d.line(pts, fill=rgb + (255,), width=max(2, int(MARKER_WIDTH * self.k)), joint="curve")
            for pid in mark.places:
                place = slide.doc["places"][pid]
                cx, cy = self.px(slide.to_screen(*place["at"]))
                r = 3.2 * self.k
                d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgb + (255,), width=max(2, int(0.8 * self.k)))
                d.text((cx + r * 1.2, cy - r), place["name"], font=self.font, fill=rgb + (255,))
        # Blur premultiplied colour so soft stroke edges keep the marker's hue instead of going dark.
        marker = np.asarray(layer, dtype=np.float32) / 255.0
        alpha = marker[..., 3:4]
        radius = max(0.1, slide.focus_cm / 2) * self.k
        premult = np.concatenate([marker[..., :3] * alpha, alpha], axis=2)
        blurred = np.stack([np.asarray(Image.fromarray((premult[..., c] * 255).astype(np.uint8))
                                       .filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0
                            for c in range(4)], axis=2)
        alpha = blurred[..., 3:4]
        marker = np.concatenate([blurred[..., :3] / np.maximum(alpha, 1e-4), alpha], axis=2)
        # A transparent marker filters the light: inside a stroke, only the marker colour passes.
        filtered = base * (1 - alpha) + base * marker[..., :3] * alpha
        return filtered


def _font(size: int):
    for name in ("DejaVuSans.ttf", "Arial.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)
