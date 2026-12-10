import json
from pathlib import Path

from pyiv import get_injector
from pyiv.process import CompletedProcess, MemoryProcessRunner, ProcessRunner

from shadowmaster.config import VERBS, PreviewConfig
from shadowmaster.render.video import VideoEncoder
from shadowmaster.verbs.base import VerbRegistry

REPO = Path(__file__).resolve().parents[1]


def test_every_verb_is_bound_by_name():
    reg = get_injector(PreviewConfig).inject(VerbRegistry)
    assert reg.names() == sorted(v.name for v in VERBS)


def test_ffmpeg_is_reached_only_through_the_injected_runner(tmp_path):
    runner = MemoryProcessRunner()
    runner.set_default(lambda argv: CompletedProcess(argv, 0))

    class Fake(PreviewConfig):
        def configure(self):
            super().configure()
            self.register_instance(ProcessRunner, runner)
            self.register_instance(VideoEncoder, VideoEncoder(runner))

    encoder = get_injector(Fake).inject(VideoEncoder)
    encoder.playback_copy(tmp_path / "a.mp4", tmp_path / "b.mp4")
    argv = runner.calls[-1]
    assert argv[0] == "ffmpeg"
    assert argv[argv.index("-c:v") + 1] == "copy" and argv[argv.index("-c:a") + 1] == "aac"


def test_original_narration_text_is_not_committed():
    """Line text stays out of the index (see docs/sources.md); the only exception is the
    rewrite's quoted openings, checked in tests/test_rewrite.py."""
    index = json.loads((REPO / "productions/the-river/narration-index.json").read_text())
    assert index["source"]["text"].startswith("https://archive.org/")
    for scene in index["scenes"]:
        assert "lines" not in scene
