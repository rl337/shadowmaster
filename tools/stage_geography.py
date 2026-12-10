"""Write shot staging for scenes 02-03 from productions/the-river/geography.yaml.

Each narration line that names a place gets a wide terrain set piece that
fades in, drifts slowly sideways (alternating direction from line to line) and
fades out as the next place fades in. An overhead projector throws the
classroom basin-map acetate over the scene and traces the named rivers and
places in blue marker. Behind the terrain, a far range sits near the big, dim
wash lamp W and is cast by W alone: it prints large and blurred, and the key's
light fills its shadow so it reads as a grey haze, while the near terrain,
just off the cloth and blocking every lamp, stays sharp and black. Every time is written relative to a narration line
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
FAR_Y = -50           # the far range sits higher, so it peeks over the near terrain
FAR_DRIFT_CM = 25     # and drifts a third as far as the near terrain: parallax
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

        new_props = {}
        # A shadow stage has no cuts: every shot carries the whole scene's choreography, written in
        # narration-relative times, so drift, fades and marker strokes run on across shot boundaries.
        choreography, prop_ids = [], []
        for i, (pid, terrain, first, last) in enumerate(segments):
            direction = -1 if i % 2 == 0 else 1            # first place drifts right to left, the next left to right
            x0, x1 = -direction * DRIFT_CM, direction * DRIFT_CM
            opening = i == 0 and first == lines[0]
            choreography.append(step("place_prop", id=pid, figure=terrain, band="D1", x_cm=x0, y_cm=LAND_Y,
                                     lights=["K", "O1", "W"], opacity=1.0 if opening else 0.0))
            if not opening:
                choreography.append(step("fade_prop", id=pid, to=1.0, start=f"{first}.start-{FADE_S}s",
                                         end=f"{first}.start"))
            choreography.append(step("move_prop", id=pid, path=[[x0, LAND_Y], [x1, LAND_Y]],
                                     start=f"{first}.start-{FADE_S}s", end=f"{last}.end+{FADE_S}s"))
            if i + 1 < len(segments):
                nxt = segments[i + 1][2]
                choreography.append(step("fade_prop", id=pid, to=0.0, start=f"{nxt}.start-{FADE_S}s",
                                         end=f"{nxt}.start"))
            prop_ids.append(pid)
            new_props[pid] = terrain
        if scene == "s02":
            lid = next(l for l in lines if (geo.get(l) or {}).get("places") == ["Allegheny Mountains"])
            choreography += [
                step("place_prop", id="turkeys", figure="turkey", band="D1", x_cm=-260, y_cm=-58,
                     lights=["K", "O1", "W"], opacity=0.0),
                step("fade_prop", id="turkeys", to=1.0, start=f"{lid}.start", end=f"{lid}.start+0.5s"),
                step("move_prop", id="turkeys", path=[[-260, -58], [260, -58]], start=f"{lid}.start",
                     end=f"{lid}.end+3s"),
            ]
            nxt = lines[lines.index(lid) + 1]
            choreography.append(step("fade_prop", id="turkeys", to=0.0, start=f"{nxt}.start-{FADE_S}s",
                                     end=f"{nxt}.start"))
            prop_ids.append("turkeys")
        # Background layer: one far range for the whole scene, cast only by the soft wash.
        choreography[:0] = [
            step("place_prop", id="foothill", figure="foothill_ridge", band="D3", x_cm=FAR_DRIFT_CM, y_cm=FAR_Y,
                 lights=["W"]),
            step("move_prop", id="foothill", path=[[FAR_DRIFT_CM, FAR_Y], [-FAR_DRIFT_CM, FAR_Y]],
                 start=f"{lines[0]}.start-{FADE_S}s", end=f"{lines[-1]}.end+{FADE_S}s"),
        ]
        prop_ids.insert(0, "foothill")
        # The acetate: the line being spoken is traced in blue; in the litany, earlier rivers stay lightly traced.
        for k, lid in enumerate(lines):
            m = geo.get(lid, {}).get("map") or {}
            if not m:
                continue
            nxt = lines[k + 1] if k + 1 < len(lines) else None
            rivers = m.get("rivers") or []
            choreography.append(step("mark_slide", id="O1", rivers=rivers, places=m.get("places") or [], color=BLUE,
                                     start=f"{lid}.start", end=f"{nxt}.start" if nxt else None))
            if scene == "s03" and rivers != "all" and rivers and nxt:
                choreography.append(step("mark_slide", id="O1", rivers=rivers, color=FADED, start=f"{nxt}.start"))

        for n, shot in enumerate(shots):
            steps = [
                step("rig_light", id="K", kind="flame", position_cm=[0, 0, 300], radius_cm=3,
                     back="parabolic", reflector_radius_cm=18, focal_cm=4, flicker_seed=7, intensity=0.9,
                     bands=["D0", "D1", "D2", "D3"], top_cut={"y_cm": -50, "soft_cm": 45, "floor": 0.3}),
                step("rig_light", id="O1", kind="overhead", position_cm=[0, 20, 320], radius_cm=4, back="spherical", bands=["D1"],
                     focus_blur_cm=1.2,
                     slide="maps/basin.json", slide_center_cm=[0, 36], slide_width_cm=270,
                     intensity=0.0 if n == 0 else 0.8),
                # A big, dim, soft source close behind the far layer: its shadows are wide and pale.
                step("rig_light", id="W", kind="wash", position_cm=[0, -40, 350], radius_cm=10, back="black",
                     intensity=0.8, bands=["D1", "D3"], top_cut={"y_cm": -20, "soft_cm": 35, "floor": 0.0}),
            ]
            if n == 0:
                steps.append(step("move_light", id="O1", move="intensity", to=0.8, start=0, end=36000, easing="in_out"))
            shot_props = list(prop_ids)
            steps += choreography
            header = (f"# {shot['id']} \"{shot['title']}\": generated by tools/stage_geography.py from geography.yaml.\n"
                      "# Times like s02.l03.start-1s follow the narration line's caption cue; every shot carries the\n"
                      "# whole scene's choreography so motion and fades continue across shot boundaries.\n")
            body = yaml.dump({"shot": shot["id"], "steps": steps}, Dumper=Flow, sort_keys=False, width=140,
                             default_flow_style=None)
            (staging_dir / f"{shot['id']}.yaml").write_text(header + body)
            shot["propIds"] = shot_props

        # Scene props: the terrain set pieces this scene now uses.
        sp = next(s for s in props_doc["scenes"] if s["scene"] == scene)
        keep = []
        keep.insert(0, {"id": "foothill", "prop": "Far range (background layer)", "band": "D3", "lights": ["W"],
                        "motion": "drifts slowly across the whole scene; cast only by the soft wash W, so it is "
                                  "big, blurred and grey behind the sharp black near terrain"})
        if scene == "s02":
            keep.append({"id": "turkeys", "prop": "Turkeys", "band": "D1", "lights": ["K", "O1", "W"],
                         "motion": "walk the ridge crest during the Alleghenies line, then fade"})
        for pid, terrain in new_props.items():
            first = pid.split("_")[1]
            keep.append({"id": pid, "prop": f"Terrain: {terrain.replace('_', ' ')}", "band": "D1", "lights": ["K", "O1", "W"],
                         "motion": f"fades in on {scene}.{first}, drifts sideways, fades out for the next place"})
        sp["props"] = keep
        sp["lightPlan"] = ("K key flame on the near terrain; W big soft wash alone casts the far range (blurred, grey); O1 overhead projector throws the basin-map acetate and traces "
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
