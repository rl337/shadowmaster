"""pyiv wiring. Every outside effect (files, FFmpeg, randomness, sound) is injected.

``ShadowmasterConfig`` is the production wiring. Tests and stories subclass it
to swap a binding, e.g. a smaller render profile.
"""

from __future__ import annotations

from pyiv import Config, get_injector
from pyiv.files import Filesystem, RealFilesystem
from pyiv.process import ProcessRunner, RealProcessRunner

from .model.production import ProductionLoader
from .noise import NoiseSource, SeededNoise
from .render.raster import PROFILES, FrameRenderer, RasterRenderer, RenderProfile
from .render.video import VideoEncoder
from .sound.soundtrack import SoundtrackRenderer, SubmediantSoundtrack
from .staging import Ruler, ShotStager
from .verbs import plan, production_verbs, stagecraft
from .verbs.base import Verb, VerbRegistry

VERBS = [
    plan.LoadProduction, plan.ValidatePlan, plan.ForkScene, plan.PlanDigest, plan.LockScene, plan.AttachSource,
    stagecraft.DefineFigure, stagecraft.RigLight, stagecraft.MoveLight, stagecraft.PlaceProp, stagecraft.MoveProp, stagecraft.FadeProp, stagecraft.MarkSlide, stagecraft.ChangeSlide,
    stagecraft.MeasureShadow, stagecraft.MeasureParallax,
    production_verbs.RenderFrame, production_verbs.CompileScore, production_verbs.RenderScene,
    production_verbs.RenderShot, production_verbs.ExportPlayback, production_verbs.CaptionScene, production_verbs.InspectEdges, production_verbs.InspectMap, production_verbs.ExplainGeometry,
]


class ShadowmasterConfig(Config):
    profile_name = "laptop"

    def configure(self):
        fs = RealFilesystem()
        runner = RealProcessRunner()
        noise = SeededNoise()
        profile = PROFILES[self.profile_name]
        renderer = RasterRenderer(profile)
        stager = ShotStager(noise, fs)
        encoder = VideoEncoder(runner)
        self.register_instance(Filesystem, fs)
        self.register_instance(ProcessRunner, runner)
        self.register_instance(NoiseSource, noise)
        self.register_instance(RenderProfile, profile)
        self.register_instance(FrameRenderer, renderer)
        self.register_instance(RasterRenderer, renderer)
        self.register_instance(ShotStager, stager)
        self.register_instance(Ruler, Ruler())
        self.register_instance(VideoEncoder, encoder)
        self.register_instance(ProductionLoader, ProductionLoader(fs))
        self.register_instance(SoundtrackRenderer, SubmediantSoundtrack(fs))
        verbs = self.map_multibinder(Verb)
        for verb in VERBS:
            verbs.add(verb.name, verb)


class PreviewConfig(ShadowmasterConfig):
    """Small frames for tests and quick looks; optics are resolution independent."""

    profile_name = "preview"


def registry(config=ShadowmasterConfig) -> VerbRegistry:
    return get_injector(config).inject(VerbRegistry)
