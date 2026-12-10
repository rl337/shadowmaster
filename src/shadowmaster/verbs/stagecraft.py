"""Verbs for building figures, rigging lamps, placing props and measuring shadows."""

from __future__ import annotations

import copy

from pyiv.files import Filesystem

from .. import optics
from ..errors import VerbError
from ..model.figure import FigureLibrary
from ..staging import Ruler, ShotStager, apply_step
from .base import Session, Verb


def live_stage(session: Session, stager: ShotStager, shot_id: str | None = None):
    """The stage a verb acts on: a named shot's staging, else the session's working stage."""
    if shot_id and shot_id != session.stage_shot:
        production = session.require_production()
        session.stage = stager.stage(production, session.figures, production.shot(shot_id))
        session.stage_shot = shot_id
    if session.stage is None:
        session.stage = stager.new_stage(session.production)
        session.stage_shot = None
    return session.stage


def figures(session: Session, fs: Filesystem) -> FigureLibrary:
    if session.figures is None:
        session.figures = FigureLibrary(fs, None)
    return session.figures


class DefineFigure(Verb):
    name = "define_figure"
    summary = "Create a puppet or prop from parts, joints, rods and hide material."

    def __init__(self, fs: Filesystem):
        self.fs = fs

    def run(self, session: Session, params: dict) -> dict:
        fig = figures(session, self.fs).define(params)
        return {"figure_id": fig.id, "part_count": len(fig.parts), "joint_count": len(fig.joints),
                "rod_count": len(fig.rods)}


class _StagingVerb(Verb):
    """rig_light / move_light / place_prop / move_prop share one code path with shot staging."""

    # Setup verbs replace an earlier step for the same id; moves add to it.
    replaces_by_id = False

    def __init__(self, stager: ShotStager, fs: Filesystem):
        self.stager = stager
        self.fs = fs

    def run(self, session: Session, params: dict) -> dict:
        scene_id = params.get("scene")
        if scene_id:
            return self._restage(session, scene_id, params)
        stage = live_stage(session, self.stager)
        from ..staging import StagingContext

        ctx = StagingContext(session.production.root if session.production else None, fs=self.fs)
        apply_step(stage, figures(session, self.fs), self.name, params, ctx)
        return self.describe(stage, params)

    def _restage(self, session: Session, scene_id: str, params: dict) -> dict:
        """Write the step into every shot of a scene, replacing an earlier step for the same id."""
        production = session.require_production()
        production.scene(scene_id)
        if production.scenes[scene_id].locked:
            raise VerbError(f"scene {scene_id} is locked")
        body = {k: v for k, v in params.items() if k != "scene"}
        shots = production.shots_in(scene_id)
        for shot in shots:
            step = {"do": {self.name: copy.deepcopy(body)}}
            staging = shot.staging or []
            replaced = False
            if self.replaces_by_id:
                # Re-rigging a lamp or re-placing a prop swaps the earlier setup in place.
                for i, existing in enumerate(staging):
                    old = existing.get("do", {}).get(self.name)
                    if old is not None and old.get("id") == params.get("id"):
                        staging[i] = step
                        replaced = True
            if not replaced:
                staging.append(step)
            shot.staging = staging
        if session.stage_shot and session.stage_shot.startswith(scene_id + "."):
            session.stage, session.stage_shot = None, None
        return {"scene": scene_id, "shots": [s.id for s in shots], "id": params.get("id")}

    def describe(self, stage, params: dict) -> dict:
        return {"id": params.get("id")}


class RigLight(_StagingVerb):
    replaces_by_id = True
    name = "rig_light"
    summary = "Place a lamp (source radius; black, spherical or parabolic back) and the depth bands it casts."

    def describe(self, stage, params):
        light = stage.lights[params["id"]]
        return {"light_id": light.id, "kind": light.kind, "bands": light.bands, "radius_cm": light.radius_cm,
                "back": light.back}


class MoveLight(_StagingVerb):
    name = "move_light"
    summary = "Animate a lamp like a camera: truck, pedestal, dolly, pan, tilt or intensity."

    def describe(self, stage, params):
        light = stage.lights[params["id"]]
        return {"light_id": light.id, "keyframes": sum(len(t.moves) for t in light.tracks.values())}


class PlaceProp(_StagingVerb):
    replaces_by_id = True
    name = "place_prop"
    summary = "Put a figure on stage at a depth band, cast by the listed lamps."

    def describe(self, stage, params):
        prop = stage.props[params["id"]]
        return {"prop_id": prop.id, "depth_cm": prop.depth_cm, "band": prop.band}


class MoveProp(_StagingVerb):
    name = "move_prop"
    summary = "Slide a prop along a path between two times."

    def describe(self, stage, params):
        prop = stage.props[params["id"]]
        return {"prop_id": prop.id, "keyframes": len(prop.x.moves)}


class FadeProp(_StagingVerb):
    name = "fade_prop"
    summary = "Fade a prop's shadow in or out (opacity 0 to 1) between two times."

    def describe(self, stage, params):
        prop = stage.props[params["id"]]
        return {"prop_id": prop.id, "keyframes": len(prop.opacity.moves)}


class MarkSlide(_StagingVerb):
    name = "mark_slide"
    summary = "Lay a pre-traced overlay sheet (rivers, place rings in coloured marker) on an overhead projector."

    def describe(self, stage, params):
        light = stage.lights[params["id"]]
        return {"light_id": light.id, "marks": len(light.slide.marks)}


class ChangeSlide(_StagingVerb):
    name = "change_slide"
    summary = "Swap the acetate on an overhead projector's glass (do it while the projector is dark)."

    def describe(self, stage, params):
        light = stage.lights[params["id"]]
        return {"light_id": light.id, "sequence": [name for _, name in light.slide.shows]}


class MeasureShadow(Verb):
    name = "measure_shadow"
    summary = "Measure one prop's shadow from one lamp on the screen: scale, position, penumbra."

    def __init__(self, stager: ShotStager, ruler: Ruler):
        self.stager = stager
        self.ruler = ruler

    def run(self, session: Session, params: dict) -> dict:
        stage = live_stage(session, self.stager, params.get("shot_id"))
        t = int(params.get("frame", 0))
        prop = stage._prop(params["prop_id"])
        geom = stage.shadow(prop.id, params["light_id"], t)
        if geom is None:
            return {"prop_id": prop.id, "light_id": params["light_id"], "present": False}
        left, bottom, right, top = self.ruler.extent(geom)
        fx0, fy0, fx1, fy1 = prop.figure.bounds()
        scale = (top - bottom) / ((fy1 - fy0) * prop.scale)
        lamp = stage.lights[params["light_id"]].position(t)
        expected = optics.scale(lamp[2], prop.depth_cm)
        result = {
            "prop_id": prop.id, "light_id": params["light_id"], "present": True,
            "scale": round(float(scale), 4), "scale_expected": round(float(expected), 4),
            "scale_error": round(float(abs(scale - expected) / expected), 5),
            "x_cm": round(float((left + right) / 2), 3), "y_cm": round(float((bottom + top) / 2), 3),
            "width_cm": round(float(right - left), 3), "height_cm": round(float(top - bottom), 3),
            "penumbra_cm": round(float(geom.penumbra_cm), 3),
            "tint": prop.figure.material.name,
        }
        if params.get("per_part"):
            result["parts"] = {}
            for name in geom.parts:
                ext = self.ruler.extent(geom, [name])
                result["parts"][name] = [round(float(v), 2) for v in ext] if ext else []
        return result


class MeasureParallax(Verb):
    name = "measure_parallax"
    summary = "How far each prop's shadow moves between two times (from a lamp move)."

    def __init__(self, stager: ShotStager, ruler: Ruler):
        self.stager = stager
        self.ruler = ruler

    def run(self, session: Session, params: dict) -> dict:
        stage = live_stage(session, self.stager, params.get("shot_id"))
        shifts = {}
        for pid in params["props"]:
            xs = []
            for t in (int(params["from_frame"]), int(params["to_frame"])):
                geom = stage.shadow(pid, params["light_id"], t)
                if geom is None:
                    raise VerbError(f"{pid} casts no shadow from {params['light_id']} at {t}")
                left, _, right, _ = self.ruler.extent(geom)
                xs.append((left + right) / 2)
            shifts[pid] = round(float(xs[1] - xs[0]), 3)
        return {"light_id": params["light_id"], "shift_cm": shifts}
