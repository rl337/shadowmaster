"""Closed captions for the narration.

Until narration audio is aligned (``align_narration``), each shot's lines are
spread across the shot in reading order, each given time in proportion to its
word count. Cues are marked ``estimated`` so nobody mistakes them for aligned
timing. Lines with no text in this checkout (the original script is not
committed) caption as their line id.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .model.production import Production
from .timeline import SAMPLE_RATE, SAMPLES_PER_FRAME

LEAD_IN = SAMPLE_RATE // 2      # half a second of picture before the first line of a shot
GAP = SAMPLE_RATE // 4          # a breath between lines
DEFAULT_WORDS = 6               # weight for a line whose text isn't available


@dataclass(frozen=True)
class Cue:
    line_id: str
    start: int  # samples from the start of the scene
    end: int
    text: str
    estimated: bool = True


def shot_windows(production: Production, scene_id: str) -> list[tuple[str, int, int]]:
    """(shot id, start, end) in scene samples, on whole video frames as render_scene lays them out."""
    out, t = [], 0
    for shot in production.shots_in(scene_id):
        length = (shot.duration_samples // SAMPLES_PER_FRAME) * SAMPLES_PER_FRAME
        out.append((shot.id, t, t + length))
        t += length
    return out


def line_text(production: Production, line_id: str) -> str:
    text = production.lines[line_id].text if line_id in production.lines else None
    text = (text or "").strip()
    return text or f"[{line_id}]"


def plan_cues(production: Production, scene_id: str) -> list[Cue]:
    cues: list[Cue] = []
    for shot_id, start, end in shot_windows(production, scene_id):
        lines = production.shot(shot_id).line_ids
        if not lines:
            continue
        texts = [line_text(production, lid) for lid in lines]
        weights = [max(1, len(t.split())) if not t.startswith("[") else DEFAULT_WORDS for t in texts]
        usable = end - start - LEAD_IN - GAP * len(lines)
        if usable <= 0:
            raise ValueError(f"shot {shot_id} is too short for {len(lines)} caption lines")
        t = start + LEAD_IN
        for lid, text, w in zip(lines, texts, weights):
            length = int(usable * w / sum(weights))
            cues.append(Cue(lid, t, t + length, text))
            t += length + GAP
    return cues


def _stamp(samples: int, sep: str) -> str:
    ms = int(round(samples * 1000 / SAMPLE_RATE))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def to_webvtt(cues: list[Cue], note: str | None = None) -> str:
    out = ["WEBVTT", ""]
    if note:
        out += [f"NOTE {note}", ""]
    for cue in cues:
        out += [cue.line_id, f"{_stamp(cue.start, '.')} --> {_stamp(cue.end, '.')}", cue.text, ""]
    return "\n".join(out)


def to_srt(cues: list[Cue]) -> str:
    out = []
    for i, cue in enumerate(cues, 1):
        out += [str(i), f"{_stamp(cue.start, ',')} --> {_stamp(cue.end, ',')}", cue.text, ""]
    return "\n".join(out)


class CaptionOverlay:
    """Burns a caption into a frame: white text on a dark box, bottom centre, as on broadcast CC."""

    def __init__(self, width: int, height: int):
        self.size = max(12, height // 20)
        self.font, self.full_unicode = self._font(self.size)
        self.chars = 42
        self.width, self.height = width, height

    @staticmethod
    def _font(size: int):
        """A system sans with full punctuation if there is one, else Pillow's built-in font."""
        for name in ("DejaVuSans.ttf", "Arial.ttf", "Helvetica.ttc", "LiberationSans-Regular.ttf"):
            try:
                return ImageFont.truetype(name, size), True
            except OSError:
                continue
        return ImageFont.load_default(size=size), False

    def _plain(self, text: str) -> str:
        if self.full_unicode:
            return text
        return text.translate(str.maketrans({"\u2014": "--", "\u2013": "-", "\u2018": "'", "\u2019": "'",
                                             "\u201c": '"', "\u201d": '"'}))

    def draw(self, frame: np.ndarray, text: str) -> np.ndarray:
        img = Image.fromarray(frame)
        draw = ImageDraw.Draw(img, "RGBA")
        lines = textwrap.wrap(self._plain(text), self.chars)[:3]
        ascent, descent = self.font.getmetrics()
        pad = self.size // 3
        line_h = ascent + descent + pad
        y = self.height - pad * 2 - line_h * len(lines)
        for line in lines:
            w = int(draw.textlength(line, font=self.font))
            x = (self.width - w) // 2
            draw.rectangle((x - pad, y, x + w + pad, y + line_h), fill=(0, 0, 0, 190))
            draw.text((x, y + pad // 2), line, font=self.font, fill=(255, 255, 255, 255))
            y += line_h
        return np.asarray(img)

    @staticmethod
    def active(cues: list[Cue], t: int) -> Cue | None:
        for cue in cues:
            if cue.start <= t < cue.end:
                return cue
        return None
