"""Write shot staging for scenes 02-03 from productions/the-river/geography.yaml.

Each narration line that names a place gets a wide terrain set piece that
fades in, drifts slowly sideways (alternating direction from line to line) and
fades out as the next place fades in. An overhead projector throws the
classroom basin-map acetate over the scene and traces the named rivers and
places in blue marker. Every time is written relative to a narration line
(e.g. ``s02.l03.start-1s``), so the staging follows the captions now and the
aligned narration later without being regenerated.

    python tools/stage_geography.py productions/the-river
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

FADE_S = 1.2          # crossfade between places
DRIFT_CM = 70         # each place drifts this far either side of centre
LAND_Y = -95          # horizon baseline for terrain (cm from screen centre)
BLUE = "#1f5fff"      # marker for the river or place being named
FADED = "#7b98c8"     # earlier tributaries stay traced in a lighter marker (scene 03)
SCENES = ("s02", "s03")


class Flow(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def step(verb, **params):
    return {"do": {verb: params}}


def main(root: Path) -> None:
    geo = yaml.safe_load((root / "geography.yaml").read_text())["lines"]
    plan = json.loads((root / "shot-plan.json").read_text())
    props_doc = json.loads((root / "scene-props.json").read_text())
    staging_dir = root / "staging"

    for scene in SCENES:
        shots = [s for s in plan["shots"] if s["scene"] == scene]
        lines = [lid for s in shots for lid in s["lineIds"]]
        # Which terrain owns each line (a line naming no place keeps the one before).
        owner, current = {}, None
        for lid in lines:
            if geo.get(lid, {}).get("terrain"):
                current = lid
            owner[lid] = current
        segments = []  # (land prop id, terrain, first line, last line)
        for lid in lines:
            o = owner[lid]
            if o is None:
                continue
            if segments and segments[-1][0] == f"land_{o.split('.')[1]}":
                segments[-1][3] = lid
            else:
                segments.append([f"land_{o.split('.')[1]}", geo[o]["terrain"], lid, lid])
        seg_index = {seg[0]: i for i, seg in enumerate(segments)}

        marked: list[str] = []  # rivers traced earlier in the scene (cumulative in scene 03)
        new_props = {}
        for n, shot in enumerate(shots):
            steps = [
                step("rig_light", id="K", kind="flame", position_cm=[0, 0, 300], size_cm=2, flicker_seed=7, intensity=0.9,
                     bands=["D0", "D1", "D2", "D3"], top_cut={"y_cm": -50, "soft_cm": 45, "floor": 0.3}),
                step("rig_light", id="O1", kind="overhead", position_cm=[0, 20, 320], size_cm=6, bands=["D1"],
                     slide="maps/basin.json", slide_center_cm=[0, 36], slide_width_cm=270,
                     intensity=0.0 if n == 0 else 0.8),
            ]
            if n == 0:
                steps.append(step("move_light", id="O1", move="intensity", to=0.8, start=0, end=36000, easing="in_out"))
            prop_ids = []
            if shot["id"] == "s02.sh01":
                steps.append(step("place_prop", id="foothill", figure="foothill_ridge", band="D3", x_cm=0, y_cm=-70,
                                  lights=["K"]))
                prop_ids.append("foothill")
            shot_lines = shot["lineIds"]
            # Terrain segments that touch this shot.
            for seg in segments:
                pid, terrain, first, last = seg
                seg_lines = lines[lines.index(first): lines.index(last) + 1]
                if not set(seg_lines) & set(shot_lines) and not (
                        owner.get(shot_lines[0]) and f"land_{owner[shot_lines[0]].split('.')[1]}" == pid):
                    continue
                i = seg_index[pid]
                direction = -1 if i % 2 == 0 else 1        # first place drifts right to left, next left to right
                x0, x1 = -direction * DRIFT_CM, direction * DRIFT_CM
                starts_here = first in shot_lines
                ends_here = last in shot_lines and last != shot_lines[-1] or (last in shot_lines and n == len(shots) - 1)
                begin = f"{first}.start-{FADE_S}s" if starts_here else 0
                finish = f"{last}.end+{FADE_S}s"
                steps.append(step("place_prop", id=pid, figure=terrain, band="D1", x_cm=x0, y_cm=LAND_Y, lights=["K", "O1"],
                                  opacity=0.0 if starts_here and first != shot_lines[0] else 1.0))
                if starts_here and first != shot_lines[0]:
                    steps.append(step("fade_prop", id=pid, to=1.0, start=begin, end=f"{first}.start"))
                steps.append(step("move_prop", id=pid, path=[[x0, LAND_Y], [x1, LAND_Y]],
                                  start=f"{first}.start-{FADE_S}s" if starts_here else 0, end=finish))
                if last in shot_lines and lines.index(last) + 1 < len(lines) and lines[lines.index(last) + 1] in shot_lines:
                    nxt = lines[lines.index(last) + 1]
                    steps.append(step("fade_prop", id=pid, to=0.0, start=f"{nxt}.start-{FADE_S}s", end=f"{nxt}.start"))
                prop_ids.append(pid)
                new_props[pid] = terrain
            if any(geo.get(l, {}).get("places") == ["Allegheny Mountains"] for l in shot_lines) and scene == "s02":
                lid = next(l for l in shot_lines if geo[l]["places"] == ["Allegheny Mountains"])
                steps.append(step("place_prop", id="turkeys", figure="turkey", band="D1", x_cm=-260, y_cm=-58,
                                  lights=["K", "O1"], opacity=0.0))
                steps.append(step("fade_prop", id="turkeys", to=1.0, start=f"{lid}.start", end=f"{lid}.start+0.5s"))
                steps.append(step("move_prop", id="turkeys", path=[[-260, -58], [260, -58]], start=f"{lid}.start",
                                  end=f"{lid}.end+3s"))
                prop_ids.append("turkeys")
            # The acetate: earlier tributaries stay traced lightly; the line being spoken is traced in blue.
            if scene == "s03" and marked:
                steps.append(step("mark_slide", id="O1", rivers=list(marked), color=FADED, start=0, draw_s=0))
            for lid in shot_lines:
                m = geo.get(lid, {}).get("map") or {}
                nxt = lines[lines.index(lid) + 1] if lines.index(lid) + 1 < len(lines) else None
                end = f"{nxt}.start" if nxt in shot_lines else None
                rivers = m.get("rivers") or []
                steps.append(step("mark_slide", id="O1", rivers=rivers, places=m.get("places") or [], color=BLUE,
                                  start=f"{lid}.start", end=end, draw_s=2.0 if rivers == "all" else 1.0))
                if scene == "s03" and rivers != "all":
                    if end is not None or nxt is not None:
                        steps.append(step("mark_slide", id="O1", rivers=rivers, color=FADED,
                                          start=f"{nxt}.start" if nxt in shot_lines else f"{lid}.end", draw_s=0))
                    marked.extend(r for r in rivers if r not in marked)
            header = (f"# {shot['id']} \"{shot['title']}\": generated by tools/stage_geography.py from geography.yaml.\n"
                      "# Times like s02.l03.start-1s follow the narration line's caption cue.\n")
            body = yaml.dump({"shot": shot["id"], "steps": steps}, Dumper=Flow, sort_keys=False, width=140,
                             default_flow_style=None)
            (staging_dir / f"{shot['id']}.yaml").write_text(header + body)
            shot["propIds"] = prop_ids

        # Scene props: the terrain set pieces this scene now uses.
        sp = next(s for s in props_doc["scenes"] if s["scene"] == scene)
        keep = [p for p in sp["props"] if p["id"] in ("foothill", "turkeys")]
        if scene == "s02" and not any(p["id"] == "foothill" for p in keep):
            keep.append({"id": "foothill", "prop": "Foothill ridge, foreground", "band": "D3", "lights": ["K"],
                         "motion": "static; frames the headwaters near the lamp"})
        if scene == "s02" and not any(p["id"] == "turkeys" for p in keep):
            keep.append({"id": "turkeys", "prop": "Turkeys", "band": "D1", "lights": ["K"], "motion": "walk the ridge crest"})
        for pid, terrain in new_props.items():
            first = pid.split("_")[1]
            keep.append({"id": pid, "prop": f"Terrain: {terrain.replace('_', ' ')}", "band": "D1", "lights": ["K", "O1"],
                         "motion": f"fades in on {scene}.{first}, drifts sideways, fades out for the next place"})
        sp["props"] = keep
        sp["lightPlan"] = ("K key flame on the terrain; O1 overhead projector throws the basin-map acetate and traces "
                           "each named river or place in blue marker.")
    lights = props_doc["stage"]["lights"]
    lights.pop("O", None)
    lights["O1"] = ("Overhead projector 1: classroom acetate (the basin map); a focused rectangle where black ink "
                    "blocks light and coloured marker passes its colour")
    lights["O2"] = "Overhead projector 2: a second acetate (spare; for a second map, lettering or a cross-fade)"
    f = lights.pop("F", None)
    if f:
        lights["F"] = f  # keep the front laser listed last
    (root / "shot-plan.json").write_text(json.dumps(plan, indent=1))
    (root / "scene-props.json").write_text(json.dumps(props_doc, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "productions/the-river"))
