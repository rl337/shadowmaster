"""Write shot staging for scenes 02-03 from productions/the-river/geography.yaml.

Each narration line that names a place gets a wide terrain set piece that
fades in, drifts slowly sideways (one way for a whole scene, the other way in the next) and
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pyiv.files import RealFilesystem  # noqa: E402

from shadowmaster.model.production import ProductionLoader  # noqa: E402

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
# beams never pass a puppet on their way to the screen: no double shadows. The key K and the wash W are
# tight spotlights side by side far back (equal magnification, so no offset second shadows); cut-outs are
# made smaller in proportion so they print at their design size. Three layers:
#   foreground (D5): ground line and rod puppets, block K, W and the fill E -> black and sharp, drift fastest
#   near background (D6): each place's terrain, blocks K and W -> only the cool fill E reaches it: mid grey
#   far background (D7): the distant range, blocks W (soft) -> K and E fill it: pale and blurred, slowest
K_Z = W_Z = 750
FG_BAND, FG_D = "D5", 330
MID_BAND, MID_D = "D6", 390
FAR_BAND, FAR_D = "D7", 480
GROUND_Y = -100       # the foreground ground line on the screen
FG_DRIFT_CM = 110     # foreground drifts furthest: parallax
OLD_NEAR = 300 / (300 - 10)  # the screen size the terrain was designed for (10 cm off the cloth, lamp at 300)
MID_SCALE = OLD_NEAR * (K_Z - MID_D) / K_Z
FAR_SCALE = (350 / 240) * (W_Z - FAR_D) / W_Z
FG_SIZE = 1.8                  # foreground figures print this many times their drawn size
FG_SCALE = FG_SIZE * (K_Z - FG_D) / K_Z
FG_LIGHTS = ["K", "W", "E"]
FEET = {"turkey": -4.0}      # figures whose feet are not at y=0
# Tall pieces are cut smaller so they stay under the projector cards' edge (above it the map light washes them).
FG_FIT = {"pine": 0.6, "windmill": 0.48, "barn": 0.85}

# Foreground pieces for each place's terrain: (figure, x offset on the screen from the drifting centre).
FOREGROUND = {
    "idaho_sawtooth": [("pine", -150), ("pine", -105), ("deer", 25), ("pine", 150)],
    "glacier_peaks": [("pine", -160), ("deer", -20), ("pine", 120), ("pine", 165)],
    "new_york_hills": [("fence", -120), ("cow", -40), ("barn", 70), ("fence", 165)],
    "allegheny_ridges_wide": [("pine", -170), ("pine", -125), ("deer", 95), ("pine", 160)],
    "minnesota_pines": [("pine", -165), ("pine", -120), ("deer", -20), ("pine", 105), ("pine", 150)],
    "gulf_delta": [("reeds", -150), ("heron", -70), ("reeds", 20), ("reeds", 120), ("heron", 165)],
    "streams_wide": [("cow", -120), ("cow", -60), ("fence", 30), ("windmill", 140)],
    "badlands_bison": [("bison", -130), ("bison", -50), ("bison", 60), ("bison", 140)],
    "high_plains": [("windmill", -130), ("cow", -30), ("fence", 70), ("cow", 150)],
    "prairie_farm": [("barn", -130), ("fence", -30), ("cow", 60), ("windmill", 150)],
    "river_bluffs": [("pine", -150), ("deer", -60), ("pine", 110), ("reeds", 165)],
}


def at(screen_cm, depth_cm, lamp_z=K_Z):
    """Where to stand a cut-out so its shadow lands at ``screen_cm`` (the lamps are on axis)."""
    return round(screen_cm * (lamp_z - depth_cm) / lamp_z, 2)


def near(screen_cm):
    return at(screen_cm, MID_D)


def far(screen_cm):
    return at(screen_cm, FAR_D, W_Z)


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
    # The narration being staged: the production's script (the rewrite) when it names one.
    production = ProductionLoader(RealFilesystem()).load(str(root))

    for n_scene, scene in enumerate(SCENES):
        shots = [s for s in plan["shots"] if s["scene"] == scene]
        lines = [lid for s in shots for lid in production.shot(s["id"]).line_ids]
        # The whole scene drifts one way; the next scene drifts back the other way.
        direction = 1 if n_scene % 2 == 0 else -1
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
            if segments and segments[-1][0] == "land_" + o.replace(".", ""):
                segments[-1][3] = lid
            else:
                segments.append(["land_" + o.replace(".", ""), geo[o]["terrain"], lid, lid])

        new_props = {}
        # A shadow stage has no cuts: every shot carries the whole scene's choreography, written in
        # narration-relative times, so drift, fades and marker strokes run on across shot boundaries.
        choreography, prop_ids = [], []
        for i, (pid, terrain, first, last) in enumerate(segments):
            opening = i == 0 and first == lines[0]
            window = dict(start=f"{first}.start-{FADE_S}s", end=f"{last}.end+{FADE_S}s")
            nxt = segments[i + 1][2] if i + 1 < len(segments) else None
            # The place's terrain (near background) and its foreground pieces, which drift further: parallax.
            pieces = [(pid, terrain, MID_BAND, MID_D, MID_SCALE, ["K", "W"], 0.0, DRIFT_CM, LAND_Y)]
            for k, (fig, off) in enumerate(FOREGROUND.get(terrain, [])):
                fit = FG_FIT.get(fig, 1.0)
                pieces.append((f"{pid}_{fig}{k}", fig, FG_BAND, FG_D, FG_SCALE * fit, FG_LIGHTS, off, FG_DRIFT_CM,
                               GROUND_Y - FG_SIZE * fit * FEET.get(fig, 0.0)))
            for prop, fig, band, depth, scale, lights, off, drift, y in pieces:
                x0, x1 = at(off - direction * drift, depth), at(off + direction * drift, depth)
                yy = at(y, depth)
                choreography.append(step("place_prop", id=prop, figure=fig, band=band, x_cm=x0, y_cm=yy,
                                         scale=round(scale, 4), lights=lights, opacity=1.0 if opening else 0.0))
                if not opening:
                    choreography.append(step("fade_prop", id=prop, to=1.0, start=f"{first}.start-{FADE_S}s",
                                             end=f"{first}.start"))
                choreography.append(step("move_prop", id=prop, path=[[x0, yy], [x1, yy]], **window))
                if nxt:
                    choreography.append(step("fade_prop", id=prop, to=0.0, start=f"{nxt}.start-{FADE_S}s",
                                             end=f"{nxt}.start"))
                prop_ids.append(prop)
                new_props[prop] = (fig, band, lights, first)
            # The ground line is a fixed ledge, like the banana-trunk stage of wayang: puppets are carried
            # along it, so it never has to follow two places drifting opposite ways during a cross-fade.
            if i == 0:
                choreography.append(step("place_prop", id="ground", figure="ground_strip", band=FG_BAND, x_cm=0,
                                         y_cm=at(GROUND_Y, FG_D), scale=round(FG_SCALE, 4), lights=FG_LIGHTS))
                prop_ids.append("ground")
                new_props["ground"] = ("ground_strip", FG_BAND, FG_LIGHTS, lines[0])
        if scene == "s02":
            lid = next(l for l in lines if (geo.get(l) or {}).get("turkeys"))
            choreography += [
                step("place_prop", id="turkeys", figure="turkey", band=FG_BAND, x_cm=at(-direction * 260, FG_D),
                     y_cm=at(GROUND_Y + 4 * FG_SIZE, FG_D), scale=round(FG_SCALE, 4), lights=FG_LIGHTS, opacity=0.0),
                step("fade_prop", id="turkeys", to=1.0, start=f"{lid}.start", end=f"{lid}.start+0.5s"),
                step("move_prop", id="turkeys", path=[[at(-direction * 260, FG_D), at(GROUND_Y + 4 * FG_SIZE, FG_D)], [at(direction * 260, FG_D), at(GROUND_Y + 4 * FG_SIZE, FG_D)]], start=f"{lid}.start",
                     end=f"{lid}.end+3s"),
            ]
            nxt = lines[lines.index(lid) + 1]
            choreography.append(step("fade_prop", id="turkeys", to=0.0, start=f"{nxt}.start-{FADE_S}s",
                                     end=f"{nxt}.start"))
            prop_ids.append("turkeys")
        # Background layer: one far range for the whole scene, cast only by the soft wash.
        choreography[:0] = [
            step("place_prop", id="foothill", figure="foothill_ridge", band=FAR_BAND, x_cm=far(-direction * FAR_DRIFT_CM),
                 y_cm=far(FAR_Y), scale=round(FAR_SCALE, 4), lights=["W"]),
            step("move_prop", id="foothill", path=[[far(-direction * FAR_DRIFT_CM), far(FAR_Y)], [far(direction * FAR_DRIFT_CM), far(FAR_Y)]],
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
                     beam_deg=36, beam_soft_deg=3, flicker_seed=7, intensity=0.9, bands=[FG_BAND, MID_BAND], top_cut={"y_cm": -50, "soft_cm": 45, "floor": 0.3}),
                *[step("rig_light", id=proj, kind="overhead", position_cm=[x, OHP_Y, OHP_Z], aim_cm=OHP_AIM,
                       radius_cm=4, back="spherical", bands=[], focus_blur_cm=1.2, slide="maps/basin.json",
                       slides=slides, show=first_sheet[proj], throw_width_cm=OHP_THROW,
                       slide_mask_bottom=OHP_CARD, intensity=0.0)
                  for proj, x in zip(PROJECTORS, OHP_X)],
                # A big, dim, soft source close behind the far layer: its shadows are wide and pale.
                # A cool fill beside them: the only light that reaches into the place terrain's shadow.
                step("rig_light", id="E", kind="electric", position_cm=[0, 0, K_Z], radius_cm=0.8, back="black",
                     beam_deg=36, beam_soft_deg=3, intensity=0.35, bands=[FG_BAND],
                     top_cut={"y_cm": 0, "soft_cm": 40, "floor": 0.0}),
                step("rig_light", id="W", kind="wash", position_cm=[0, 0, W_Z], radius_cm=4, back="black",
                     intensity=0.55, bands=[FG_BAND, MID_BAND, FAR_BAND], top_cut={"y_cm": 0, "soft_cm": 40, "floor": 0.0}),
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
        keep.insert(0, {"id": "foothill", "prop": "Far range (far background)", "band": FAR_BAND, "lights": ["W"],
                        "motion": "drifts slowly across the whole scene; cast only by the soft wash W, so it is "
                                  "big, blurred and pale behind the grey terrain"})
        if scene == "s02":
            keep.append({"id": "turkeys", "prop": "Turkeys (rod puppets)", "band": FG_BAND, "lights": FG_LIGHTS,
                         "motion": "walk the ground line during the Alleghenies line, then fade"})
        for pid, (fig, band, lights, first) in new_props.items():
            if pid == "ground":
                keep.append({"id": pid, "prop": "Ground line with grass tufts (foreground floor)", "band": band,
                             "lights": lights, "motion": "a fixed ledge; the foreground puppets are carried along it"})
                continue
            kind = "Terrain" if band == MID_BAND else "Foreground"
            keep.append({"id": pid, "prop": f"{kind}: {fig.replace('_', ' ')}", "band": band, "lights": lights,
                         "motion": f"fades in on {first}, drifts sideways, fades out for the next place"})
        sp["props"] = keep
        sp["lightPlan"] = ("K tight key spot and W soft wash side by side 750 cm back: the foreground blocks both "
                           "(black), the place terrain only K (grey), the far range only W (pale, blurred); overhead projectors O1 (stage left) and O2 (stage right) stand either side "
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
