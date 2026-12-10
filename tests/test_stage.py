from pathlib import Path

from shadowmaster.config import PreviewConfig, registry
from shadowmaster.noise import SeededNoise
from shadowmaster.stage import Stage, Track
from shadowmaster.model.figure import BUILTIN_FIGURES, figure_from_spec
from shadowmaster.verbs.base import Session

REPO = Path(__file__).resolve().parents[1]


def test_overlapping_moves_follow_the_one_still_running():
    track = Track(0.0)
    track.add(0, 100, 0, 100)   # long move
    track.add(10, 20, 0, -50)   # short move that starts later and ends first
    assert track.at(15) == -25   # the later-starting running move wins
    assert track.at(50) == 50    # after it ends, the long move is still running
    assert track.at(200) == 100  # afterwards, hold the last finished move


def test_prop_path_visits_every_waypoint():
    stage = Stage(300, {"D0": 0.0}, SeededNoise())
    stage.place_prop("p", figure_from_spec(BUILTIN_FIGURES["test_card_20cm"]), "D0")
    stage.move_prop("p", [[0, 0], [10, 0], [10, 10]], 0, 2000)
    prop = stage.props["p"]
    assert (prop.x.at(1000), prop.y.at(1000)) == (10, 0)
    assert (prop.x.at(2000), prop.y.at(2000)) == (10, 10)


def test_scene_restage_keeps_distinct_moves(tmp_path):
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    reg.call(session, "fork_scene", {"scene_id": "s02", "as": "s02-x"})
    reg.call(session, "move_light", {"scene": "s02-x", "id": "K", "move": "pedestal", "to": 20, "start": 0, "end": 1000})
    reg.call(session, "move_light", {"scene": "s02-x", "id": "K", "move": "tilt", "to": 5, "start": 0, "end": 1000})
    shot = session.production.shots["s02-x.sh01"]
    moves = [s["do"]["move_light"] for s in shot.staging if s["do"].get("move_light", {}).get("id") == "K"]
    assert [m["move"] for m in moves] == ["pedestal", "tilt"]
    assert session.production.shots["s02-x.sh02"].staging[-1] is not shot.staging[-1]


def test_a_later_move_with_the_same_start_wins():
    track = Track(0.0)
    track.add(0, 100, 0, 10)
    track.add(0, 100, 0, 40)  # a correction appended by restaging
    assert track.at(50) == 20
    assert track.at(100) == 40


def test_terrain_moves_continuously_across_a_shot_boundary(tmp_path):
    from shadowmaster.captions import shot_windows

    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    prod = session.production
    stager = reg.verbs["render_frame"].stager
    (a, a0, a1), (b, b0, _) = shot_windows(prod, "s02")[:2]
    end_a = stager.stage(prod, session.figures, prod.shot(a))
    start_b = stager.stage(prod, session.figures, prod.shot(b))
    t = a1 - a0 - 1000  # last frame of the first shot
    for pid, prop in end_a.props.items():
        if pid in start_b.props and prop.opacity.at(t) > 0:
            other = start_b.props[pid]
            assert abs(prop.x.at(t) - other.x.at(0)) < 1.0
            assert abs(prop.opacity.at(t) - other.opacity.at(0)) < 0.1


def test_litany_traces_follow_their_sheet_to_either_projector(tmp_path):
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    shot = session.production.shots["s03.sh03"]
    faded = {}
    for s in shot.staging:
        m = s["do"].get("mark_slide")
        if m and m.get("color") == "#7b98c8":
            faded.setdefault((m["slide"], tuple(m["rivers"])), set()).add(m["id"])
    assert faded and all(ids == {"O1", "O2"} for ids in faded.values())


def test_a_river_named_again_is_never_traced_twice_at_once(tmp_path):
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    reg.call(session, "render_frame", {"shot_id": "s03.sh03", "frame": 0})
    for light in ("O1", "O2"):
        tray = session.stage.lights[light].slide
        times = sorted({m.start for m in tray.marks} | {m.end for m in tray.marks if m.end is not None})
        for t in times:
            seen = [r for m in tray.active_marks(t) for r in m.rivers]
            assert len(seen) == len(set(seen)), (light, t)


def test_every_lamp_on_a_puppet_prints_it_the_same_size(tmp_path):
    """No incidental double shadows: all lamps that cast one puppet magnify it equally."""
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    reg.call(session, "render_frame", {"shot_id": "s02.sh02", "frame": 0})
    stage = session.stage
    for prop in stage.props.values():
        scales = {round(g.scale, 4) for l in stage.lights for g in [stage.shadow(prop.id, l, 0)] if g is not None}
        assert len(scales) <= 1, (prop.id, scales)


def test_ground_ledge_never_jumps(tmp_path):
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    for shot in ("s02.sh01", "s03.sh02"):
        steps = session.production.shots[shot].staging
        assert not [s for s in steps if s["do"].get("move_prop", {}).get("id") == "ground"]


def test_terrain_shadow_is_lit_only_by_the_fill(tmp_path):
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    reg.call(session, "render_frame", {"shot_id": "s02.sh01", "frame": 0})
    stage = session.stage
    terrain = [p for p in stage.props.values() if p.band == "D6"]
    assert terrain
    for p in terrain:
        lit_by = {l for l in stage.lights if stage.casts(p, stage.lights[l])}
        assert lit_by == {"K", "W"}


def test_scenes_drift_in_alternating_directions(tmp_path):
    """Every set piece in a scene drifts the same way; the next scene drifts back the other way."""
    reg = registry(PreviewConfig)
    session = Session(tmp_path, [REPO])
    reg.call(session, "load_production", {"path": "productions/the-river"})
    signs = {}
    for scene in ("s02", "s03"):
        for step in session.production.shots[f"{scene}.sh01"].staging:
            move = step["do"].get("move_prop")
            if move and len(move["path"]) == 2:
                (x0, _), (x1, _) = move["path"]
                signs.setdefault(scene, set()).add((x1 > x0) - (x1 < x0))
    assert signs["s02"] == {1} and signs["s03"] == {-1}
