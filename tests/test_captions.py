from pathlib import Path

import numpy as np

from pyiv.files import RealFilesystem

from shadowmaster.captions import CaptionOverlay, plan_cues, shot_windows, to_srt, to_webvtt
from shadowmaster.model.production import ProductionLoader

REPO = Path(__file__).resolve().parents[1]


def production():
    return ProductionLoader(RealFilesystem()).load(str(REPO / "productions/the-river"))


def test_every_cue_sits_inside_its_own_shot():
    prod = production()
    windows = {sid: (a, b) for sid, a, b in shot_windows(prod, "s02")}
    for cue in plan_cues(prod, "s02"):
        shot = next(s for s in prod.shots_in("s02") if cue.line_id in s.line_ids)
        a, b = windows[shot.id]
        assert a <= cue.start < cue.end <= b


def test_timestamps():
    prod = production()
    cues = plan_cues(prod, "s02")
    vtt = to_webvtt(cues, "estimated")
    assert vtt.startswith("WEBVTT") and "00:00:00.500 --> " in vtt
    assert to_srt(cues).splitlines()[1].startswith("00:00:00,500 --> ")


def test_burned_caption_marks_the_bottom_of_the_frame_only():
    frame = np.full((180, 320, 3), 200, dtype=np.uint8)
    out = CaptionOverlay(320, 180).draw(frame, "Down from the glacier peaks of the Rockies")
    changed = np.argwhere((out != frame).any(axis=2))
    assert len(changed) and changed[:, 0].min() > 180 // 2


def test_blank_line_text_still_gets_a_readable_cue():
    prod = production()
    for lid in prod.shot("s02.sh01").line_ids:
        prod.lines[lid].text = "   "
    cues = [c for c in plan_cues(prod, "s02") if c.line_id in prod.shot("s02.sh01").line_ids]
    assert all(c.end - c.start > 24_000 and c.text.startswith("[") for c in cues)
