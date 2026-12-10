"""Verbs that load, check, fork and lock the production plan."""

from __future__ import annotations

from pyiv.files import Filesystem

from ..errors import VerbError
from ..model.figure import FigureLibrary
from ..model.production import ProductionLoader
from ..model.validate import validate
from .base import Session, Verb


class LoadProduction(Verb):
    name = "load_production"
    summary = "Load a production directory (narration index, shot plan, scene props, staging, scores)."

    def __init__(self, loader: ProductionLoader, fs: Filesystem):
        self.loader = loader
        self.fs = fs

    def run(self, session: Session, params: dict) -> dict:
        root = session.resolve(params.get("path") or params["production"])
        production = self.loader.load(str(root))
        session.production = production
        session.figures = FigureLibrary(self.fs, production.figures_dir)
        session.stage = None
        session.stage_shot = None
        return {
            "production_id": production.id,
            "scene_count": len(production.scenes),
            "shot_count": len(production.shots),
            "prop_count": sum(len(s.props) for s in production.scenes.values()),
            "line_count": len(production.lines),
            "errors": [],
        }


class ValidatePlan(Verb):
    name = "validate_plan"
    summary = "Check every shot, prop, band, light and line id resolves."

    def run(self, session: Session, params: dict) -> dict:
        report = validate(session.require_production(), params.get("scope", "all"), params.get("id"))
        return {"valid": report.valid, "errors": report.errors, "warnings": report.warnings}


class ForkScene(Verb):
    name = "fork_scene"
    summary = "Copy a scene (and its shots and staging) under a new id for a variant."

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        source = params["scene_id"]
        new_id = params["as"]
        before = production.digest(source)
        production.fork_scene(source, new_id)
        return {"scene_id": new_id, "source_digest": before, "fork_digest": production.digest(new_id),
                "shots": [s.id for s in production.shots_in(new_id)]}


class PlanDigest(Verb):
    name = "plan_digest"
    summary = "Content digest of a scene's plan, to prove a remix left the original alone."

    def run(self, session: Session, params: dict) -> dict:
        return {"scene_id": params["scene_id"], "digest": session.require_production().digest(params["scene_id"])}


class LockScene(Verb):
    name = "lock_scene"
    summary = "Lock a scene's text; refuses while any factual claim lacks a source."

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        scene = production.scene(params["scene_id"])
        unsourced = [lid for lid in scene.line_ids
                     if any(not c.get("sources") for c in production.lines[lid].claims)]
        scene.locked = not unsourced
        return {"scene_id": scene.id, "locked": scene.locked, "unsourced_lines": unsourced}


class AttachSource(Verb):
    name = "attach_source"
    summary = "Attach a source to every unsourced claim on a narration line."

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        line = production.lines.get(params["line_id"])
        if line is None:
            raise VerbError(f"unknown line {params['line_id']}")
        if not line.claims:
            raise VerbError(f"line {line.id} has no claims to source")
        for claim in line.claims:
            if not claim.get("sources"):
                claim["sources"] = [params["source"]]
        return {"line_id": line.id, "claims": len(line.claims)}
