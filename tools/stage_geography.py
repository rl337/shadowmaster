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
PROJECTORS = ("O1", "O2")  # stage left and stage right of the key lamp
OHP_X = (-110, 110)   # each overhead projector stands this far off centre ...
OHP_Y, OHP_Z = 10, 300
OHP_AIM = [0, 15]     # ... aimed at the middle of the screen, so its image keystones
OHP_THROW = 520       # image width at the aim point: wide enough that both fill the whole screen
OHP_LEVEL = 0.5
OHP_CARD = 0.36       # an opaque card over the bottom third of the glass keeps the map off the near terrain
FAR_Y = -54.6         # the far range sits higher (on the screen), so it peeks over the near terrain
FAR_DRIFT_CM = 36     # and drifts about half as far as the near terrain: parallax

# Everything that casts a shadow stands behind the overhead projectors (OHP_Z), so the projectors'
# beams never pass a puppet on their way to the screen: no double shadows. The key is a tight
# spotlight far back; the cut-outs are made smaller in proportion so they print the same size.
K_Z = 750             # key spotlight distance behind the screen
NEAR_BAND = "D5"      # near terrain and turkeys: just behind the projector line
NEAR_D = 340
W_Z = 750             # soft wash, beside the key: same magnification, so no second offset shadow
FAR_BAND = "D6"       # the far range, near the wash
FAR_D = 450
OLD_NEAR = 300 / (300 - 10)  # the screen size the terrain was designed for (10 cm off the cloth, lamp at 300)
NEAR_SCALE = OLD_NEAR * (K_Z - NEAR_D) / K_Z
FAR_SCALE = (350 / 240) * (W_Z - FAR_D) / W_Z


def near(screen_cm):
    """Where to stand a near cut-out so its shadow lands at ``screen_cm`` (the key is on axis)."""
    return round(screen_cm * (K_Z - NEAR_D) / K_Z, 2)


def far(screen_cm):
    return round(screen_cm * (W_Z - FAR_D) / W_Z, 2)
SCENES = ("s02", "s03")


class Flow(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def step(verb, **params):
    return {"do": {verb: params}}


def main(root: Path) -> None:
    geography = yaml.safe_load((root / "geography.yaml").read_text())
    geo, slides = geography["lines"], geography["slides"]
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
            x0, x1 = near(-direction * DRIFT_CM), near(direction * DRIFT_CM)
            opening = i == 0 and first == lines[0]
            choreography.append(step("place_prop", id=pid, figure=terrain, band=NEAR_BAND, x_cm=x0,
                                     y_cm=near(LAND_Y), scale=round(NEAR_SCALE, 4),
                                     lights=["K", "W"], opacity=1.0 if opening else 0.0))
            if not opening:
                choreography.append(step("fade_prop", id=pid, to=1.0, start=f"{first}.start-{FADE_S}s",
                                         end=f"{first}.start"))
            choreography.append(step("move_prop", id=pid, path=[[x0, near(LAND_Y)], [x1, near(LAND_Y)]],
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
                step("place_prop", id="turkeys", figure="turkey", band=NEAR_BAND, x_cm=near(-260), y_cm=near(-58),
                     scale=round(NEAR_SCALE, 4), lights=["K", "W"], opacity=0.0),
                step("fade_prop", id="turkeys", to=1.0, start=f"{lid}.start", end=f"{lid}.start+0.5s"),
                step("move_prop", id="turkeys", path=[[near(-260), near(-58)], [near(260), near(-58)]], start=f"{lid}.start",
                     end=f"{lid}.end+3s"),
            ]
            nxt = lines[lines.index(lid) + 1]
            choreography.append(step("fade_prop", id="turkeys", to=0.0, start=f"{nxt}.start-{FADE_S}s",
                                     end=f"{nxt}.start"))
            prop_ids.append("turkeys")
        # Background layer: one far range for the whole scene, cast only by the soft wash.
        choreography[:0] = [
            step("place_prop", id="foothill", figure="foothill_ridge", band=FAR_BAND, x_cm=far(FAR_DRIFT_CM),
                 y_cm=far(FAR_Y), scale=round(FAR_SCALE, 4), lights=["W"]),
            step("move_prop", id="foothill", path=[[far(FAR_DRIFT_CM), far(FAR_Y)], [far(-FAR_DRIFT_CM), far(FAR_Y)]],
                 start=f"{lines[0]}.start-{FADE_S}s", end=f"{lines[-1]}.end+{FADE_S}s"),
        ]
        prop_ids.insert(0, "foothill")
        # Two overhead projectors either side of the key lamp take turns. Each run of lines on one sheet
        # is a segment; the next sheet goes onto the dark projector and dissolves in as the other fades.
        sheet_of, current = {}, None
        for lid in lines:
            current = ((geo.get(lid) or {}).get("map") or {}).get("slide", current)
            sheet_of[lid] = current
        runs = []  # [projector, sheet, first line]
        for lid in lines:
            if sheet_of[lid] and (not runs or runs[-1][1] != sheet_of[lid]):
                runs.append([PROJECTORS[len(runs) % 2], sheet_of[lid], lid])
        projector_of = {}
        for i, (proj, sheet, first) in enumerate(runs):
            for lid in lines[lines.index(first):]:
                if i + 1 < len(runs) and lid == runs[i + 1][2]:
                    break
                projector_of[lid] = proj
            if i == 0:
                choreography.append(step("move_light", id=proj, move="intensity", to=OHP_LEVEL,
                                         start=f"{first}.start-{FADE_S + 0.8}s", end=f"{first}.start", easing="in_out"))
            else:
                prev = runs[i - 1][0]
                if i >= 2:  # swap the sheet while this projector is dark
                    choreography.append(step("change_slide", id=proj, show=sheet, start=f"{first}.start-{FADE_S + 0.3}s"))
                choreography += [
                    step("move_light", id=prev, move="intensity", to=0.0, start=f"{first}.start-{FADE_S}s",
                         end=f"{first}.start", easing="in_out"),
                    step("move_light", id=proj, move="intensity", to=OHP_LEVEL, start=f"{first}.start-{FADE_S}s",
                         end=f"{first}.start", easing="in_out"),
                ]
        first_sheet = {p: next((r[1] for r in runs if r[0] == p), runs[0][1]) for p in PROJECTORS}
        # The overlay: the line being spoken is traced in blue; in the litany, earlier rivers stay lightly traced.
        for k, lid in enumerate(lines):
            m = geo.get(lid, {}).get("map") or {}
            if not m:
                continue
            nxt = lines[k + 1] if k + 1 < len(lines) else None
            rivers = m.get("rivers") or []
            proj, sheet = projector_of[lid], sheet_of[lid]
            choreography.append(step("mark_slide", id=proj, slide=sheet, rivers=rivers, places=m.get("places") or [],
                                     color=BLUE, start=f"{lid}.start", end=f"{nxt}.start" if nxt else None))
            if scene == "s03" and rivers != "all" and rivers and nxt:
                # The lighter overlay stays with its map sheet, whichever projector the sheet goes on next.
                # A river named again later is lifted off the lighter overlay while it is traced in blue.
                for river in rivers:
                    again = next((l for l in lines[k + 1:] if river in (((geo.get(l) or {}).get("map") or {})
                                                                        .get("rivers") or [])), None)
                    for other in PROJECTORS:
                        choreography.append(step("mark_slide", id=other, slide=sheet, rivers=[river], color=FADED,
                                                 start=f"{nxt}.start", end=f"{again}.start" if again else None))

        for n, shot in enumerate(shots):
            steps = [
                # A tight spotlight: small source, its cone just covering the screen.
                step("rig_light", id="K", kind="flame", position_cm=[0, 0, K_Z], radius_cm=0.6, back="spherical",
                     beam_deg=36, beam_soft_deg=3, flicker_seed=7, intensity=0.9, bands=[NEAR_BAND], top_cut={"y_cm": -50, "soft_cm": 45, "floor": 0.3}),
                *[step("rig_light", id=proj, kind="overhead", position_cm=[x, OHP_Y, OHP_Z], aim_cm=OHP_AIM,
                       radius_cm=4, back="spherical", bands=[], focus_blur_cm=1.2, slide="maps/basin.json",
                       slides=slides, show=first_sheet[proj], throw_width_cm=OHP_THROW,
                       slide_mask_bottom=OHP_CARD, intensity=0.0)
                  for proj, x in zip(PROJECTORS, OHP_X)],
                # A big, dim, soft source close behind the far layer: its shadows are wide and pale.
                step("rig_light", id="W", kind="wash", position_cm=[0, 0, W_Z], radius_cm=4, back="black",
                     intensity=0.8, bands=[NEAR_BAND, FAR_BAND], top_cut={"y_cm": -20, "soft_cm": 35, "floor": 0.0}),
            ]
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
        keep.insert(0, {"id": "foothill", "prop": "Far range (background layer)", "band": FAR_BAND, "lights": ["W"],
                        "motion": "drifts slowly across the whole scene; cast only by the soft wash W, so it is "
                                  "big, blurred and grey behind the sharp black near terrain"})
        if scene == "s02":
            keep.append({"id": "turkeys", "prop": "Turkeys", "band": NEAR_BAND, "lights": ["K", "W"],
                         "motion": "walk the ridge crest during the Alleghenies line, then fade"})
        for pid, terrain in new_props.items():
            first = pid.split("_")[1]
            keep.append({"id": pid, "prop": f"Terrain: {terrain.replace('_', ' ')}", "band": NEAR_BAND, "lights": ["K", "W"],
                         "motion": f"fades in on {scene}.{first}, drifts sideways, fades out for the next place"})
        sp["props"] = keep
        sp["lightPlan"] = ("K key flame, centred, on the near terrain; W big soft wash alone casts the far range "
                           "(blurred, grey); overhead projectors O1 (stage left) and O2 (stage right) stand either side "
                           "of K, each keystoned across the whole screen, and dissolve between stylized map sheets "
                           "(cities as landmarks), each named river or place traced in blue marker on an overlay.")
    lights = props_doc["stage"]["lights"]
    lights.pop("O", None)
    lights["O1"] = ("Overhead projector 1, stage left of the key lamp, aimed at screen centre: stylized map sheets "
                    "(black ink blocks light, coloured marker passes its colour); its image keystones across the whole screen")
    lights["O2"] = ("Overhead projector 2, stage right: the same, mirrored; the two take turns so each new sheet "
                    "dissolves in over the last")
    f = lights.pop("F", None)
    if f:
        lights["F"] = f  # keep the front laser listed last
    (root / "shot-plan.json").write_text(json.dumps(plan, indent=1))
    (root / "scene-props.json").write_text(json.dumps(props_doc, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "productions/the-river"))
