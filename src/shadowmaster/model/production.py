"""Production plan: scenes, narration line ids, shots, props and staging.

A production directory holds ``production.yaml`` plus the planning files it
names. The narration index carries line ids only; line text is optional and
comes from an uncommitted ``local/narration.json`` when present.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

import yaml
from pyiv.files import Filesystem

from ..errors import PlanError

SHADOW_BANDS = ("D0", "D1", "D2", "D3", "D4")
LASER_BAND = "F"


@dataclass(frozen=True)
class Band:
    id: str
    depth_cm: float
    label: str = ""


@dataclass
class PropSpec:
    id: str
    name: str
    band: str
    lights: list[str]
    motion: str = ""


@dataclass
class Line:
    id: str
    scene: str
    text: str | None = None
    claims: list[dict] = field(default_factory=list)


@dataclass
class Scene:
    id: str
    title: str
    kind: str
    line_ids: list[str]
    props: dict[str, PropSpec]
    light_plan: str = ""
    locked: bool = False


@dataclass
class Shot:
    id: str
    scene: str
    title: str
    desc: str
    line_ids: list[str]
    prop_ids: list[str] | None
    caps: list[str]
    est_seconds: float
    staging: list[dict] | None = None

    @property
    def duration_samples(self) -> int:
        from ..timeline import seconds_to_samples

        return seconds_to_samples(self.est_seconds)


@dataclass
class ScoreRef:
    song: str
    binding: str
    studio: str


@dataclass
class Production:
    id: str
    title: str
    root: str
    lamp_distance_cm: float
    bands: dict[str, Band]
    lights: dict[str, str]
    scenes: dict[str, Scene]
    shots: dict[str, Shot]
    lines: dict[str, Line]
    scores: dict[str, ScoreRef]
    figures_dir: str
    sources: dict[str, str] = field(default_factory=dict)

    def path(self, relative: str) -> str:
        return str(PurePosixPath(self.root) / relative)

    def shots_in(self, scene_id: str) -> list[Shot]:
        return [s for s in self.shots.values() if s.scene == scene_id]

    def shot(self, shot_id: str) -> Shot:
        try:
            return self.shots[shot_id]
        except KeyError:
            raise PlanError(f"unknown shot {shot_id}") from None

    def scene(self, scene_id: str) -> Scene:
        try:
            return self.scenes[scene_id]
        except KeyError:
            raise PlanError(f"unknown scene {scene_id}") from None

    def band_depth(self, band: str) -> float:
        if band not in self.bands:
            raise PlanError(f"unknown depth band {band}")
        return self.bands[band].depth_cm

    def digest(self, scene_id: str) -> str:
        """Content digest of one scene: its props, lines, shots and staging."""
        scene = self.scene(scene_id)
        doc = {
            "scene": _plain(scene),
            "shots": [_plain(s) for s in self.shots_in(scene_id)],
            "lines": [_plain(self.lines[i]) for i in scene.line_ids if i in self.lines],
            "score": _plain(self.scores.get(scene_id)),
        }
        blob = json.dumps(doc, sort_keys=True, default=str).encode()
        return hashlib.sha256(blob).hexdigest()

    def fork_scene(self, scene_id: str, new_id: str) -> Scene:
        """Copy a scene and its shots under a new id; the original is untouched."""
        if new_id in self.scenes:
            raise PlanError(f"scene {new_id} already exists")
        scene = copy.deepcopy(self.scene(scene_id))
        scene.id = new_id
        scene.locked = False
        self.scenes[new_id] = scene
        for shot in self.shots_in(scene_id):
            twin = copy.deepcopy(shot)
            twin.id = new_id + shot.id[len(scene_id):]
            twin.scene = new_id
            self.shots[twin.id] = twin
        if scene_id in self.scores:
            self.scores[new_id] = copy.deepcopy(self.scores[scene_id])
        return scene


def _plain(obj: Any) -> Any:
    if obj is None:
        return None
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _plain(getattr(obj, k)) for k in obj.__dataclass_fields__}
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return obj


class ProductionLoader:
    """Reads a production directory through the injected filesystem."""

    def __init__(self, fs: Filesystem):
        self.fs = fs

    def _json(self, path: str) -> dict:
        return json.loads(self.fs.read_text(path))

    def _yaml(self, path: str) -> Any:
        return yaml.safe_load(self.fs.read_text(path))

    def load(self, root: str) -> Production:
        manifest_path = str(PurePosixPath(root) / "production.yaml")
        if not self.fs.exists(manifest_path):
            raise PlanError(f"no production.yaml in {root}")
        manifest = self._yaml(manifest_path)
        if manifest.get("format") != "shadowmaster.production":
            raise PlanError(f"{manifest_path}: not a shadowmaster.production manifest")
        rel = lambda p: str(PurePosixPath(root) / p)  # noqa: E731

        props_doc = self._json(rel(manifest["sceneProps"]))
        stage = props_doc["stage"]
        bands = {k: Band(k, float(v["depthCm"]), v.get("label", "")) for k, v in stage["bands"].items()}
        lights = dict(stage["lights"])

        narration = self._json(rel(manifest["narration"]))
        scenes: dict[str, Scene] = {}
        lines: dict[str, Line] = {}
        for s in narration["scenes"]:
            scenes[s["id"]] = Scene(s["id"], s["title"], s.get("kind", "narration"), list(s["lineIds"]), {})
            details = {d["id"]: d for d in s.get("lines", [])}
            for lid in s["lineIds"]:
                d = details.get(lid, {})
                lines[lid] = Line(lid, s["id"], d.get("text"), list(d.get("claims", [])))
        local = rel("local/narration.json")
        if self.fs.exists(local):
            for s in self._json(local).get("scenes", []):
                for d in s.get("lines", []):
                    if d["id"] in lines and lines[d["id"]].text is None:
                        lines[d["id"]].text = d.get("text")

        for s in props_doc["scenes"]:
            scene = scenes.get(s["scene"])
            if scene is None:
                raise PlanError(f"scene-props names unknown scene {s['scene']}")
            scene.light_plan = s.get("lightPlan", "")
            for p in s["props"]:
                scene.props[p["id"]] = PropSpec(p["id"], p["prop"], p["band"], list(p["lights"]), p.get("motion", ""))

        staging_dir = manifest.get("staging")
        shots: dict[str, Shot] = {}
        for s in self._json(rel(manifest["shotPlan"]))["shots"]:
            staging = None
            if staging_dir:
                spath = rel(f"{staging_dir}/{s['id']}.yaml")
                if self.fs.exists(spath):
                    staging = self._yaml(spath).get("steps", [])
            shots[s["id"]] = Shot(
                s["id"], s["scene"], s["title"], s.get("desc", ""), list(s.get("lineIds", [])),
                list(s["propIds"]) if "propIds" in s else None, list(s.get("caps", [])),
                float(s.get("estSeconds", 0)), staging,
            )

        scores = {k: ScoreRef(v["song"], v["binding"], v["studio"]) for k, v in (manifest.get("scores") or {}).items()}
        return Production(
            id=manifest["id"], title=manifest["title"], root=str(root),
            lamp_distance_cm=float(stage.get("lampDistanceCm", 300)), bands=bands, lights=lights,
            scenes=scenes, shots=shots, lines=lines, scores=scores,
            figures_dir=rel(manifest.get("figures", "figures")), sources=dict(manifest.get("sources", {})),
        )
