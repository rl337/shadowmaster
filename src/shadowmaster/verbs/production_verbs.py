"""Verbs that render pictures, compile sound and make deliverables."""

from __future__ import annotations

import hashlib
import shutil

import numpy as np

from .. import optics
from ..captions import CaptionOverlay, plan_cues, to_srt, to_webvtt
from ..errors import VerbError
from ..render.raster import FrameRenderer, RenderProfile
from ..render.video import VideoEncoder
from ..sound.soundtrack import Soundtrack, SoundtrackRenderer
from ..staging import ShotStager
from ..timeline import FPS, SAMPLE_RATE, SAMPLES_PER_FRAME
from .base import Session, Verb
from .stagecraft import live_stage


class RenderFrame(Verb):
    name = "render_frame"
    summary = "Render one frame of a shot (for checks and stills)."

    def __init__(self, stager: ShotStager, renderer: FrameRenderer, encoder: VideoEncoder, profile: RenderProfile):
        self.stager, self.renderer, self.encoder, self.profile = stager, renderer, encoder, profile

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        shot = production.shot(params["shot_id"])
        stage = self.stager.stage(production, session.figures, shot, params.get("overrides"))
        session.stage, session.stage_shot = stage, shot.id
        t = int(params.get("frame", 0))
        image = self.renderer.render(stage, t)
        out = session.output(params.get("out", f"build/frames/{shot.id}_{t}.png"))
        self.encoder.write_frame(out, image)
        return {"image_sha256": hashlib.sha256(image.tobytes()).hexdigest(), "width": image.shape[1],
                "height": image.shape[0], "path": str(out)}


class CompileScore(Verb):
    name = "compile_score"
    summary = "Render a scene's music and cue parts through submediant."

    def __init__(self, sound: SoundtrackRenderer):
        self.sound = sound

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        song = params.get("score")
        scene_id = params.get("scene")
        if scene_id and not song:
            ref = production.scores[scene_id]
            song, params = ref.song, {**params, "binding": ref.binding, "studio": ref.studio}
        if scene_id is None:
            scene_id = next((k for k, v in production.scores.items() if v.song == song), None)
        track = self.sound.render(production.path(song), production.path(params["binding"]),
                                  production.path(params["studio"]))
        if scene_id:
            session.soundtracks[scene_id] = track
        return {"scene": scene_id, "pcm_frames": track.duration_frames, "sample_rate": SAMPLE_RATE,
                "sha256": track.sha256}


class RenderScene(Verb):
    name = "render_scene"
    summary = "Render every shot of a scene in order, with its score, to a master video."

    def __init__(self, stager: ShotStager, renderer: FrameRenderer, encoder: VideoEncoder,
                 sound: SoundtrackRenderer, profile: RenderProfile):
        self.stager, self.renderer, self.encoder = stager, renderer, encoder
        self.sound, self.profile = sound, profile

    def _soundtrack(self, session: Session, scene_id: str, base_scene: str | None, total: int) -> Soundtrack:
        production = session.require_production()
        track = session.soundtracks.get(scene_id)
        if track is None and scene_id in production.scores:
            ref = production.scores[scene_id]
            track = self.sound.render(production.path(ref.song), production.path(ref.binding),
                                      production.path(ref.studio))
            session.soundtracks[scene_id] = track
        pcm = np.zeros(total, dtype=np.int16)
        if track is not None:
            n = min(total, len(track.pcm))
            pcm[:n] = track.pcm[:n]
        return Soundtrack(pcm, total)

    def render_shots(self, session: Session, shots, frames_dir, overrides=None, burn=None) -> tuple[int, str]:
        """Render shots back to back. ``burn`` is a list of scene-time cues to draw into the picture."""
        production = session.require_production()
        digest = hashlib.sha256()
        index = 0
        overlay = None
        for shot in shots:
            stage = self.stager.stage(production, session.figures, shot, overrides)
            for f in range(shot.duration_samples // SAMPLES_PER_FRAME):
                image = self.renderer.render(stage, f * SAMPLES_PER_FRAME)
                if burn:
                    cue = CaptionOverlay.active(burn, index * SAMPLES_PER_FRAME)
                    if cue is not None:
                        overlay = overlay or CaptionOverlay(image.shape[1], image.shape[0])
                        image = overlay.draw(image, cue.text)
                digest.update(image.tobytes())
                self.encoder.write_frame(frames_dir / f"{index:06d}.png", image)
                index += 1
        return index, digest.hexdigest()

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        scene_id = params["scene_id"]
        shots = production.shots_in(scene_id)
        if not shots:
            raise VerbError(f"scene {scene_id} has no shots")
        out = session.output(params.get("out", f"build/{scene_id}.mp4"))
        frames_dir = out.with_suffix(".frames")
        shutil.rmtree(frames_dir, ignore_errors=True)
        frames_dir.mkdir(parents=True)
        mode = params.get("captions", "track")
        if mode not in ("off", "track", "burn"):
            raise VerbError(f"captions must be off, track or burn, not {mode}")
        cues = plan_cues(production, scene_id) if mode != "off" else []
        count, frames_sha = self.render_shots(session, shots, frames_dir, params.get("overrides"),
                                              burn=cues if mode == "burn" else None)
        total = count * SAMPLES_PER_FRAME
        track = self._soundtrack(session, scene_id, None, total)
        wav = out.with_suffix(".wav")
        self.encoder.write_wav(wav, track.pcm)
        srt = None
        if cues:
            srt = out.with_suffix(".srt")
            srt.write_text(to_srt(cues))
            out.with_suffix(".vtt").write_text(to_webvtt(cues, ESTIMATED_NOTE))
        self.encoder.mux_master(frames_dir, wav, out, subtitles=srt)
        if not params.get("keep_frames", False):
            shutil.rmtree(frames_dir)
        audio_sha = self.encoder.decoded_audio_sha256(out)
        return {"path": str(out), "shots": [s.id for s in shots], "video_frames": count, "fps": FPS,
                "duration_s": count / FPS, "frames_sha256": frames_sha, "audio_sha256": audio_sha,
                "profile": self.profile.name, "captions": mode, "caption_cues": len(cues),
                "subtitle_tracks": self.encoder.subtitle_codecs(out) if cues else []}


ESTIMATED_NOTE = ("Timing is estimated: each shot's narration lines are spread across the shot by word count "
                  "until the narration audio is aligned.")


class CaptionScene(Verb):
    name = "caption_scene"
    summary = "Plan closed captions for a scene's narration and write WebVTT and SRT files."

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        scene_id = params["scene_id"]
        cues = plan_cues(production, scene_id)
        out = session.output(params.get("out", f"build/{scene_id}.vtt"))
        out.write_text(to_webvtt(cues, ESTIMATED_NOTE))
        out.with_suffix(".srt").write_text(to_srt(cues))
        expected = [lid for shot in production.shots_in(scene_id) for lid in shot.line_ids]
        overlaps = sum(1 for a, b in zip(cues, cues[1:]) if b.start < a.end)
        return {
            "path": str(out), "cue_count": len(cues),
            "lines_in_order": [c.line_id for c in cues] == expected,
            "all_lines_covered": set(expected) <= {c.line_id for c in cues},
            "overlaps": overlaps,
            "shortest_cue_s": round(min((c.end - c.start) for c in cues) / SAMPLE_RATE, 3) if cues else 0,
            "text_available": sum(1 for c in cues if not c.text.startswith("[")),
            "estimated": True,
            "cues": [{"line_id": c.line_id, "start": c.start, "end": c.end} for c in cues],
        }


class InspectEdges(Verb):
    name = "inspect_edges"
    summary = "Check that no full-bleed set piece ever shows an end or its bottom on screen."

    def __init__(self, stager: ShotStager, profile: RenderProfile):
        self.stager, self.profile = stager, profile

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        if params.get("scene_id"):
            shots = production.shots_in(params["scene_id"])
        else:
            shots = [production.shot(params["shot_id"])]
        step = int(float(params.get("every_s", 0.5)) * SAMPLE_RATE)
        half_w = self.profile.screen_width_cm / 2
        half_h = self.profile.screen_height_cm / 2
        exposed, checked = [], 0
        for shot in shots:
            stage = self.stager.stage(production, session.figures, shot)
            for t in range(0, shot.duration_samples, step):
                for prop in stage.props.values():
                    if not prop.figure.fullbleed or prop.opacity.at(t) < 0.05:
                        continue
                    for light in stage.lights.values():
                        geom = stage.shadow(prop.id, light.id, t)
                        if geom is None:
                            continue
                        checked += 1
                        left, bottom, right, _ = geom.bbox
                        pen = geom.penumbra_cm
                        sides = [name for name, bad in (("left", left + pen > -half_w), ("right", right - pen < half_w),
                                                        ("bottom", bottom + pen > -half_h)) if bad]
                        if sides:
                            exposed.append({"shot": shot.id, "t": t, "prop": prop.id, "light": light.id, "sides": sides})
        return {"exposed_edges": len(exposed), "checks": checked, "examples": exposed[:10]}


class InspectMap(Verb):
    name = "inspect_map"
    summary = "Check that every place a line names is traced on a lit projector's sheet, and lands on the screen."

    def __init__(self, stager: ShotStager, profile: RenderProfile):
        self.stager = stager
        self.screen_cm = (profile.screen_width_cm, profile.screen_height_cm)

    def run(self, session: Session, params: dict) -> dict:
        import yaml

        from ..captions import plan_cues, shot_windows

        production = session.require_production()
        scene_id = params["scene_id"]
        geo = yaml.safe_load(open(production.path("geography.yaml")).read())["lines"]
        cues = {c.line_id: c for c in plan_cues(production, scene_id)}
        windows = {sid: a for sid, a, _ in shot_windows(production, scene_id)}
        from ..render.acetate import feature_points, on_screen, screen_coverage

        sw, sh = self.screen_cm
        named, unmarked, offscreen, coverage = 0, [], [], 1.0
        for shot in production.shots_in(scene_id):
            stage = self.stager.stage(production, session.figures, shot)
            projectors = [l for l in stage.lights.values() if l.slide is not None]
            for light in projectors:
                coverage = min(coverage, screen_coverage(light, light.slide, 0, sw, sh))
            for lid in shot.line_ids:
                want = (geo.get(lid) or {}).get("map") or {}
                if not want:
                    continue
                named += 1
                t = cues[lid].start - windows[shot.id] + params.get("settle", 36_000)  # a moment after the overlay goes down
                marked_r, marked_p, seen = set(), set(), 0
                rivers = set(projectors[0].slide.rivers(want.get("rivers") or [])) if projectors else set()
                places = set(want.get("places") or [])
                for light in projectors:
                    if light.tracks["intensity"].at(t) < 0.3:
                        continue  # a dark projector shows nothing
                    tray = light.slide
                    for m in tray.active_marks(t):
                        marked_r |= set(m.rivers)
                        marked_p |= set(m.places)
                    seen += on_screen(light, tray, t, feature_points(tray.doc, rivers, places), sw, sh)
                if not projectors or not rivers <= marked_r or not places <= marked_p:
                    unmarked.append(lid)
                elif seen == 0:
                    offscreen.append(lid)
        return {"lines_naming_places": named, "lines_traced": named - len(unmarked), "untraced_lines": unmarked,
                "off_screen_lines": offscreen, "min_projector_coverage": round(coverage, 4)}


class RenderShot(Verb):
    name = "render_shot"
    summary = "Render one shot to video with silence or the scene score's matching window."

    def __init__(self, scene: RenderScene):
        self.scene = scene

    def run(self, session: Session, params: dict) -> dict:
        production = session.require_production()
        shot = production.shot(params["shot_id"])
        out = session.output(params.get("out", f"build/{shot.id}.mp4"))
        frames_dir = out.with_suffix(".frames")
        shutil.rmtree(frames_dir, ignore_errors=True)
        frames_dir.mkdir(parents=True)
        count, frames_sha = self.scene.render_shots(session, [shot], frames_dir, params.get("overrides"))
        offset = 0
        for s in production.shots_in(shot.scene):
            if s.id == shot.id:
                break
            offset += (s.duration_samples // SAMPLES_PER_FRAME) * SAMPLES_PER_FRAME
        total = count * SAMPLES_PER_FRAME
        full = self.scene._soundtrack(session, shot.scene, None, offset + total)
        wav = out.with_suffix(".wav")
        self.scene.encoder.write_wav(wav, full.pcm[offset:])
        self.scene.encoder.mux_master(frames_dir, wav, out)
        shutil.rmtree(frames_dir)
        return {"path": str(out), "frames": count, "video_frames": count, "frames_sha256": frames_sha,
                "audio_sha256": self.scene.encoder.decoded_audio_sha256(out)}


class ExportPlayback(Verb):
    name = "export_playback"
    summary = "Make a browser playback copy (AAC sound, picture copied) from a master."

    def __init__(self, encoder: VideoEncoder):
        self.encoder = encoder

    def run(self, session: Session, params: dict) -> dict:
        source = session.resolve(params["source"])
        out = session.output(params.get("out", str(source.relative_to(session.workspace)).replace(".mp4", ".web.mp4")
                                        if source.is_relative_to(session.workspace) else "build/playback.mp4"))
        self.encoder.playback_copy(source, out, params.get("codec", "aac"))
        return {"path": str(out), "codec": self.encoder.audio_codec(out),
                "subtitle_tracks": self.encoder.subtitle_codecs(out),
                "video_stream_matches_master":
                    self.encoder.video_stream_sha256(out) == self.encoder.video_stream_sha256(source)}


class ExplainGeometry(Verb):
    name = "explain_geometry"
    summary = "Side-view teaching diagram of lamp, prop and screen with the computed values."

    def __init__(self, stager: ShotStager):
        self.stager = stager

    def run(self, session: Session, params: dict) -> dict:
        stage = live_stage(session, self.stager, params.get("shot_id"))
        prop = stage._prop(params["prop_id"])
        t = int(params.get("frame", 0))
        light_id = params.get("light_id") or next(l for l in prop.lights if l in stage.lights)
        lx, ly, lz = stage.lights[light_id].position(t)
        size = stage.lights[light_id].size_cm
        d = prop.depth_cm
        _, fy0, _, fy1 = prop.figure.bounds()
        fy0, fy1 = fy0 * prop.scale, fy1 * prop.scale
        y_bottom, y_top = prop.y.at(t) + fy0, prop.y.at(t) + fy1
        k = optics.scale(lz, d)
        values = {
            "lamp_cm": lz, "depth_cm": d, "scale": round(k, 4),
            "prop_height_cm": round(fy1 - fy0, 2), "shadow_height_cm": round((fy1 - fy0) * k, 2),
            "penumbra_cm": round(optics.penumbra(size, lz, d), 3),
            "shift_per_10cm_lamp_move": round(abs(optics.shift_for_lamp_move(10, lz, d)), 3),
        }
        out = session.output(params.get("out", f"build/diagrams/{params.get('shot_id', 'stage')}_{prop.id}.svg"))
        out.write_text(_side_view_svg(lz, ly, d, y_bottom, y_top, k, prop.id, light_id, values))
        return {"svg_path": str(out), "values": values, "light_id": light_id}


def _side_view_svg(lz, ly, d, yb, yt, k, prop_id, light_id, values) -> str:
    """Screen on the left, lamp on the right; z runs right, y runs up. 1 cm = 2 px."""
    s = 2.0
    pad = 40
    zmax = lz + 30
    ys = [ly, yb, yt, ly + (yb - ly) * k, ly + (yt - ly) * k]
    ymin, ymax = min(ys) - 20, max(ys) + 20
    w, h = zmax * s + 2 * pad, (ymax - ymin) * s + 2 * pad + 60
    X = lambda z: pad + z * s  # noqa: E731
    Y = lambda y: pad + (ymax - y) * s  # noqa: E731
    sb, st = ly + (yb - ly) * k, ly + (yt - ly) * k
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" font-family="sans-serif" font-size="12">',
        f'<rect width="100%" height="100%" fill="#fbf8f1"/>',
        f'<line x1="{X(0)}" y1="{Y(ymax)}" x2="{X(0)}" y2="{Y(ymin)}" stroke="#555" stroke-width="3"/>',
        f'<text x="{X(0) + 4}" y="{Y(ymax) + 12}">screen</text>',
        f'<line x1="{X(lz)}" y1="{Y(ly)}" x2="{X(0)}" y2="{Y(st)}" stroke="#e0a030"/>',
        f'<line x1="{X(lz)}" y1="{Y(ly)}" x2="{X(0)}" y2="{Y(sb)}" stroke="#e0a030"/>',
        f'<line x1="{X(d)}" y1="{Y(yb)}" x2="{X(d)}" y2="{Y(yt)}" stroke="#222" stroke-width="5"/>',
        f'<text x="{X(d) + 6}" y="{Y(yt) - 4}">{prop_id} (d = {d:g} cm)</text>',
        f'<line x1="{X(0)}" y1="{Y(sb)}" x2="{X(0)}" y2="{Y(st)}" stroke="#000" stroke-width="7" opacity="0.6"/>',
        f'<circle cx="{X(lz)}" cy="{Y(ly)}" r="7" fill="#f5b041"/>',
        f'<text x="{X(lz) - 30}" y="{Y(ly) - 12}">lamp {light_id} (L = {lz:g} cm)</text>',
        f'<text x="{pad}" y="{h - 34}">scale L/(L-d) = {k:.3f}; shadow {values["shadow_height_cm"]} cm from a '
        f'{values["prop_height_cm"]} cm prop; penumbra {values["penumbra_cm"]} cm</text>',
        f'<text x="{pad}" y="{h - 16}">10 cm of sideways lamp travel moves this shadow '
        f'{values["shift_per_10cm_lamp_move"]} cm the other way</text>',
        "</svg>",
    ]
    return "\n".join(lines)
