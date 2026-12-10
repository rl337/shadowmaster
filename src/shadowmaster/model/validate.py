"""Plan validation: every id a shot or prop names must resolve."""

from __future__ import annotations

from dataclasses import dataclass, field

from .production import LASER_BAND, Production


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.errors


def validate(production: Production, scope: str = "all", target: str | None = None) -> ValidationReport:
    report = ValidationReport()
    if scope == "all":
        scene_ids = list(production.scenes)
        shot_ids = list(production.shots)
    elif scope == "scene":
        production.scene(target)
        scene_ids = [target]
        shot_ids = [s.id for s in production.shots_in(target)]
    elif scope == "shot":
        shot = production.shot(target)
        scene_ids = [shot.scene]
        shot_ids = [target]
    else:
        report.errors.append(f"unknown scope {scope}")
        return report

    for sid in scene_ids:
        scene = production.scenes[sid]
        for prop in scene.props.values():
            if prop.band != LASER_BAND and prop.band not in production.bands:
                report.errors.append(f"{sid}: prop {prop.id} uses unknown band {prop.band}")
            for light in prop.lights:
                if light not in production.lights:
                    report.errors.append(f"{sid}: prop {prop.id} uses unknown light {light}")

    for shot_id in shot_ids:
        shot = production.shots[shot_id]
        scene = production.scenes.get(shot.scene)
        if scene is None:
            report.errors.append(f"{shot_id}: unknown scene {shot.scene}")
            continue
        for lid in shot.line_ids:
            if lid not in scene.line_ids:
                report.errors.append(f"{shot_id}: line {lid} is not in scene {scene.id}")
        if shot.prop_ids is None:
            report.warnings.append(f"{shot_id}: props not yet assigned ids")
        else:
            for pid in shot.prop_ids:
                if pid not in scene.props:
                    report.errors.append(f"{shot_id}: prop {pid} is not declared by scene {scene.id}")
        for step in shot.staging or []:
            for verb, params in (step.get("do") or {}).items():
                if verb == "place_prop" and shot.prop_ids is not None and params.get("id") not in shot.prop_ids:
                    report.errors.append(f"{shot_id}: staging places {params.get('id')}, which the shot does not list")
                if verb in ("rig_light", "move_light") and params.get("id") not in production.lights:
                    report.errors.append(f"{shot_id}: staging uses unknown light {params.get('id')}")
        if shot.est_seconds <= 0:
            report.errors.append(f"{shot_id}: no duration")
    return report
