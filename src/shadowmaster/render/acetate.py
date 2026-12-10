"""Classroom overhead projectors: acetate sheets thrown onto the shadow screen from where the projector stands.

An overhead projector throws a bright, focused image of the sheet on its glass. Whatever is on the
acetate filters that light: black ink blocks it, and a transparent marker passes only its own colour.

Geometry is real: each projector has a position behind the screen and an aim point on the screen. A
screen point is lit by the ray from the projector lens through it, so a projector standing off to one
side throws a keystoned image (bigger and dimmer on the far side), and two projectors either side of
the key lamp each fill the screen with their own distortion.

Sheets are stylized maps: city dots and names as landmarks, rivers in ink, no coastline or borders,
so a sheet can be cropped hard (large parts off frame or behind other projections) and still read.
A projector's tray holds several sheets cut from one map at different windows; ``change_slide`` swaps
the sheet on the glass (do it while the projector is dark, as a teacher would). Highlights are overlay
sheets with a river or place already traced in marker, laid on at ``start`` and lifted at ``end``:
acetate is just plastic, so nothing on it animates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..errors import PlanError

LOADED = -(1 << 62)  # the sheet on the glass when the projector is rigged: before any change, even one in a past shot
SHEET_ASPECT = 0.66  # height / width of the projected sheet (the glass is cropped to roughly the screen's shape)
SHEET_PX = 2000      # raster width of one sheet
INK = 0.05           # transmission of black ink
MARKER_CM = 2.4      # marker stroke width on the screen
CITY_CM = 2.6        # city dot diameter on the screen
TEXT_CM = 9.0        # lettering height on the screen


@dataclass
class Mark:
    sheet: str
    rivers: list[str]
    places: list[str]
    color: tuple[float, float, float]
    start: int
    end: int | None


@dataclass(frozen=True)
class Sheet:
    """One acetate: the map window centred on ``center`` [lon, lat], ``span_deg`` of longitude wide."""

    name: str
    center: tuple[float, float]
    span_deg: float

    def to_sheet(self, lon: float, lat: float) -> tuple[float, float]:
        """Map coordinates to sheet coordinates: u, v in [-1, 1] across the glass (v up)."""
        k = math.cos(math.radians(self.center[1]))
        u = (lon - self.center[0]) * k / (self.span_deg * k / 2)
        v = (lat - self.center[1]) / (self.span_deg * k * SHEET_ASPECT / 2)
        return u, v


@dataclass
class SlideTray:
    """The sheets loaded for one overhead projector, which one is on the glass when, and its overlays."""

    doc: dict
    sheets: dict[str, Sheet]
    shows: list[tuple[int, str]]      # (start, sheet name), sorted
    throw_width_cm: float = 480.0     # image width at the aim point, measured square to the beam
    focus_cm: float = 0.8             # projector focus: blur of the ink and marker on the screen
    edge_cm: float = 6.0              # softness of the image border
    vignette: float = 0.25            # how much dimmer the sheet's corners are than its centre
    mask_bottom: float = 0.0          # share of the image, from the bottom, cut off by an opaque card
    mask_soft_cm: float = 25.0        # the card is held above the glass, out of focus: a soft edge on the screen
    marks: list[Mark] = field(default_factory=list)

    def showing(self, t: int) -> Sheet:
        name = self.shows[0][1]
        for start, n in self.shows:  # sorted; the rigged sheet is first
            if start <= t:
                name = n
        return self.sheets[name]

    def show(self, name: str, start: int) -> None:
        if name not in self.sheets:
            raise PlanError(f"no slide {name}; loaded: {', '.join(self.sheets)}")
        self.shows = sorted([s for s in self.shows if s[0] != start] + [(int(start), name)])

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

    def active_marks(self, t: int) -> list[Mark]:
        sheet = self.showing(t).name
        return [m for m in self.marks if m.sheet == sheet and m.start <= t and (m.end is None or t < m.end)]


def build_tray(doc: dict, slides: dict | None, show: str | None, **settings) -> SlideTray:
    """``slides``: {name: {center: [lon, lat], span_deg: n}}. Without it, one sheet of the whole map."""
    if not slides:
        west, south, east, north = doc["extent"]
        slides = {"map": {"center": [(west + east) / 2, (south + north) / 2], "span_deg": east - west}}
    sheets = {n: Sheet(n, tuple(s["center"]), float(s["span_deg"])) for n, s in slides.items()}
    first = show or next(iter(sheets))
    if first not in sheets:
        raise PlanError(f"no slide {first}; loaded: {', '.join(sheets)}")
    return SlideTray(doc, sheets, [(LOADED, first)], **settings)


class Projection:
    """Where a projector's sheet lands: a pinhole lens at ``pos`` (z = distance behind the screen) aimed at
    ``aim`` on the screen, throwing an image ``throw_w`` x ``throw_h`` wide at the aim distance."""

    def __init__(self, pos, aim, throw_w: float, throw_h: float):
        self.p = np.asarray(pos, dtype=np.float64)
        a = np.array([aim[0], aim[1], 0.0]) - self.p
        self.dist = float(np.linalg.norm(a))
        self.a = a / self.dist
        r = np.array([1.0, 0.0, 0.0]) - self.a[0] * self.a
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.a)
        self.hw, self.hh = throw_w / 2, throw_h / 2

    def sheet_coords(self, sx, sy):
        """Sheet coordinates (u, v) of screen points, and the relative irradiance there (1 at the aim point)."""
        dx, dy, dz = sx - self.p[0], sy - self.p[1], -self.p[2]
        along = dx * self.a[0] + dy * self.a[1] + dz * self.a[2]
        scale = self.dist / along
        u = scale * (dx * self.r[0] + dy * self.r[1] + dz * self.r[2]) / self.hw
        v = scale * (dx * self.u[0] + dy * self.u[1] + dz * self.u[2]) / self.hh
        d2 = dx * dx + dy * dy + dz * dz
        d = np.sqrt(d2)
        cos_a, cos_s = along / d, self.p[2] / d
        # Equal light per unit of sheet: intensity per steradian goes as 1/cos^3 off axis; the screen then
        # receives I cos(incidence) / d^2. Normalised to the aim point.
        irr = (cos_s / (d2 * cos_a ** 3)) / ((self.p[2] / self.dist) / self.dist ** 2)
        return u, v, irr

    def to_screen(self, u: float, v: float) -> tuple[float, float]:
        ray = self.a + (u * self.hw / self.dist) * self.r + (v * self.hh / self.dist) * self.u
        s = -self.p[2] / ray[2]
        q = self.p + s * ray
        return float(q[0]), float(q[1])


def projection(light, tray: SlideTray, t: int) -> Projection:
    x, y, z = light.position(t)
    aim = (x + light.tracks["aim_x"].at(t), y + light.tracks["aim_y"].at(t))
    return Projection((x, y, z), aim, tray.throw_width_cm, tray.throw_width_cm * SHEET_ASPECT)


def feature_points(doc: dict, rivers=(), places=()) -> list[tuple[float, float]]:
    pts = [tuple(p) for r in rivers for p in doc["rivers"][r]["points"]]
    return pts + [tuple(doc["places"][p]["at"]) for p in places]


class AcetateRenderer:
    """Rasterises sheets in their own space (cached), then samples them onto the screen through each
    projector's geometry (sampling grid cached per projector pose)."""

    def __init__(self, width: int, height: int, px_per_cm: float, screen_w_cm: float, screen_h_cm: float):
        self.w, self.h, self.k = width, height, px_per_cm
        self.sw, self.sh = screen_w_cm, screen_h_cm
        xs = (np.arange(width) + 0.5) / px_per_cm - screen_w_cm / 2
        ys = screen_h_cm / 2 - (np.arange(height) + 0.5) / px_per_cm
        self.sx, self.sy = np.meshgrid(xs, ys)
        self._sheets: dict = {}
        self._grids: dict = {}

    # --- sheet space -------------------------------------------------------
    def _sheet_px(self, tray: SlideTray) -> tuple[int, int, float]:
        w = SHEET_PX
        h = int(round(w * SHEET_ASPECT))
        return w, h, w / tray.throw_width_cm  # sheet px per screen cm (at the aim distance)

    def _font(self, tray: SlideTray):
        _, _, k = self._sheet_px(tray)
        return _font(max(9, int(TEXT_CM * k)))

    def _xy(self, tray: SlideTray, sheet: Sheet, lon: float, lat: float):
        w, h, _ = self._sheet_px(tray)
        u, v = sheet.to_sheet(lon, lat)
        return ((u + 1) / 2 * (w - 1), (1 - v) / 2 * (h - 1))

    def _sheet(self, tray: SlideTray, sheet: Sheet, marks: tuple[Mark, ...]) -> np.ndarray:
        key = (id(tray), sheet.name, tuple(id(m) for m in marks))
        if key in self._sheets:
            return self._sheets[key]
        w, h, k = self._sheet_px(tray)
        doc = tray.doc
        # Ink: rivers as lines, cities as dots with their names. No outline: the cities are the reference.
        img = Image.new("L", (w, h), 255)
        d = ImageDraw.Draw(img)
        ink = int(INK * 255)
        font = self._font(tray)
        for river in doc["rivers"].values():
            width = max(1, int((1.6 if river.get("rank", 2) == 1 else 0.9) * k))
            d.line([self._xy(tray, sheet, *p) for p in river["points"]], fill=ink, width=width, joint="curve")
        r = CITY_CM * k / 2
        for city in doc.get("cities", {}).values():
            cx, cy = self._xy(tray, sheet, *city["at"])
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
            d.text((cx + r * 1.6, cy - r * 3.2), city["name"], font=font, fill=ink)
        blur = max(0.1, tray.focus_cm / 2) * k
        base = np.asarray(img.filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
        out = base[..., None].repeat(3, axis=2)
        if marks:
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            for mark in marks:
                rgb = tuple(int(c * 255) for c in mark.color) + (255,)
                for rid in mark.rivers:
                    d.line([self._xy(tray, sheet, *p) for p in doc["rivers"][rid]["points"]], fill=rgb,
                           width=max(2, int(MARKER_CM * k)), joint="curve")
                for pid in mark.places:
                    place = doc["places"][pid]
                    cx, cy = self._xy(tray, sheet, *place["at"])
                    rr = 6 * k
                    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=rgb, width=max(2, int(0.8 * k)))
                    d.text((cx + rr * 1.2, cy - rr), place["name"], font=font, fill=rgb)
            # Blur premultiplied colour so soft stroke edges keep the marker's hue instead of going dark.
            m = np.asarray(layer, dtype=np.float32) / 255.0
            a = m[..., 3:4]
            pre = np.concatenate([m[..., :3] * a, a], axis=2)
            pre = np.stack([np.asarray(Image.fromarray((pre[..., c] * 255).astype(np.uint8))
                                       .filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
                            for c in range(4)], axis=2)
            a = pre[..., 3:4]
            colour = pre[..., :3] / np.maximum(a, 1e-4)
            # A transparent marker filters the light: inside a stroke, only the marker colour passes.
            out = out * (1 - a) + out * colour * a
        self._sheets[key] = out
        return out

    # --- screen space ------------------------------------------------------
    def _grid(self, tray: SlideTray, proj: Projection):
        key = (id(tray), tuple(np.round(proj.p, 3)), tuple(np.round(proj.a, 6)), proj.hw, tray.mask_bottom, tray.mask_soft_cm)
        if key not in self._grids:
            u, v, irr = proj.sheet_coords(self.sx, self.sy)
            # Image border: soft over edge_cm; corners dimmer (condenser/Fresnel falloff).
            soft_u = tray.edge_cm / proj.hw
            soft_v = tray.edge_cm / proj.hh
            aperture = (np.clip((1 - np.abs(u)) / soft_u + 0.5, 0, 1) * np.clip((1 - np.abs(v)) / soft_v + 0.5, 0, 1))
            if tray.mask_bottom > 0:
                # A card held just above the glass: out of the focal plane, so its edge is soft.
                v_card = -1 + 2 * tray.mask_bottom
                w = np.clip((v - v_card) / (tray.mask_soft_cm / proj.hh) + 0.5, 0, 1)
                aperture = aperture * w * w * (3 - 2 * w)
            gain = aperture * (1 - tray.vignette * np.clip((u * u + v * v) / 2, 0, 1)) * irr
            self._grids[key] = (u, v, gain.astype(np.float32))
        return self._grids[key]

    def transmission(self, light, tray: SlideTray, t: int) -> np.ndarray:
        """Light (RGB, 1 = the projector's full output at the aim point) landing on each screen pixel."""
        proj = projection(light, tray, t)
        u, v, gain = self._grid(tray, proj)
        sheet = self._sheet(tray, tray.showing(t), tuple(tray.active_marks(t)))
        return _sample(sheet, u, v) * gain[..., None]

    def coverage(self, light, tray: SlideTray, t: int) -> float:
        """Share of the screen inside the projected image."""
        u, v, _ = self._grid(tray, projection(light, tray, t))
        return float(((np.abs(u) <= 1) & (np.abs(v) <= 1)).mean())


def on_screen(light, tray: SlideTray, t: int, points, screen_w_cm: float, screen_h_cm: float) -> int:
    """How many of these map points the projector puts inside the screen with the current sheet
    (not hidden under the bottom card)."""
    proj = projection(light, tray, t)
    sheet = tray.showing(t)
    v_card = -1 + 2 * tray.mask_bottom if tray.mask_bottom > 0 else -1
    n = 0
    for lon, lat in points:
        u, v = sheet.to_sheet(lon, lat)
        if abs(u) > 1 or abs(v) > 1 or v < v_card:
            continue
        x, y = proj.to_screen(u, v)
        if abs(x) <= screen_w_cm / 2 and abs(y) <= screen_h_cm / 2:
            n += 1
    return n


def screen_coverage(light, tray: SlideTray, t: int, screen_w_cm: float, screen_h_cm: float) -> float:
    """Share of the screen (on a 1 cm grid) inside the projector's image frame. The bottom card is a
    deliberate mask, so it is not counted against coverage."""
    xs, ys = np.meshgrid(np.linspace(-screen_w_cm / 2, screen_w_cm / 2, int(screen_w_cm) + 1),
                         np.linspace(-screen_h_cm / 2, screen_h_cm / 2, int(screen_h_cm) + 1))
    u, v, _ = projection(light, tray, t).sheet_coords(xs, ys)
    return float(((np.abs(u) <= 1) & (np.abs(v) <= 1)).mean())


def _sample(img: np.ndarray, u, v) -> np.ndarray:
    """Bilinear lookup of sheet pixels at sheet coordinates; zero outside the sheet."""
    h, w = img.shape[:2]
    x = (u + 1) / 2 * (w - 1)
    y = (1 - v) / 2 * (h - 1)
    inside = (x >= 0) & (x <= w - 1) & (y >= 0) & (y <= h - 1)
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    top = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    bot = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return (top * (1 - fy) + bot * fy) * inside[..., None]


def _font(size: int):
    for name in ("DejaVuSans.ttf", "Arial.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)
