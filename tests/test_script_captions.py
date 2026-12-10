"""Captions come from the retold script once the loader places it onto the shots."""
from pathlib import Path

import yaml
from pyiv.files import RealFilesystem

from shadowmaster.captions import SAMPLE_RATE, plan_cues
from shadowmaster.model.production import ProductionLoader

REPO = Path(__file__).resolve().parents[1]
PROD = ProductionLoader(RealFilesystem()).load(str(REPO / "productions/the-river"))
SCRIPT = yaml.safe_load((REPO / "productions/the-river/rewrite/script.yaml").read_text())


def script_ids(scene):
    n = scene["id"][1:]
    return [o["id"] for o in scene["opening"]] + [f"r{n}.l{i:02d}" for i in range(1, len(scene["lines"]) + 1)]


def test_every_scene_captions_its_whole_script_in_order():
    for scene in SCRIPT["scenes"]:
        cues = plan_cues(PROD, scene["id"])
        assert [c.line_id for c in cues] == script_ids(scene), scene["id"]
        assert all(a.end <= b.start for a, b in zip(cues, cues[1:])), scene["id"]


def test_captions_carry_the_script_text():
    texts = {c.line_id: c.text for s in SCRIPT["scenes"] for c in plan_cues(PROD, s["id"])}
    assert texts["r22.l18"] == "We built it. All of us. And we are still here."
    assert texts["s22.l01"].startswith("We got")


def test_quoted_openings_stay_on_the_shot_of_the_line_they_quote():
    for scene in SCRIPT["scenes"]:
        first = PROD.shots_in(scene["id"])
        holder = next(sh for sh in first if sh.line_ids)
        assert scene["opening"][0]["id"] in holder.line_ids, scene["id"]


def test_captions_are_readable_at_the_narrators_pace():
    for scene in SCRIPT["scenes"]:
        for cue in plan_cues(PROD, scene["id"]):
            seconds = (cue.end - cue.start) / SAMPLE_RATE
            assert len(cue.text.split()) / seconds <= 1.6, (cue.line_id, cue.text)
