"""Video muxing through an injected FFmpeg ProcessRunner.

Masters follow submediant's pattern: H.264 picture plus lossless ALAC sound.
Browsers can't play ALAC, so ``export_playback`` makes an AAC copy with the
picture stream copied untouched.
"""

from __future__ import annotations

import hashlib
import wave
from pathlib import Path

import numpy as np
from PIL import Image
from pyiv.process import ProcessRunner, RunOptions

from ..errors import ShadowmasterError
from ..timeline import FPS, SAMPLE_RATE


class VideoEncoder:
    def __init__(self, runner: ProcessRunner, ffmpeg: str = "ffmpeg"):
        self.runner = runner
        self.ffmpeg = ffmpeg

    def _run(self, argv: list[str]) -> None:
        result = self.runner.run([self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *argv],
                                 options=RunOptions(timeout=1800))
        if result.returncode != 0:
            raise ShadowmasterError(f"ffmpeg failed: {result.stderr.strip()[:400]}")

    @staticmethod
    def write_frame(path: Path, frame: np.ndarray) -> None:
        Image.fromarray(frame).save(path, compress_level=1)

    @staticmethod
    def write_wav(path: Path, pcm: np.ndarray) -> None:
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(np.asarray(pcm, dtype="<i2").tobytes())

    def mux_master(self, frames_dir: Path, wav: Path, out: Path, subtitles: Path | None = None) -> None:
        """H.264 picture, ALAC sound and, optionally, a closed-caption track (mov_text) players can toggle."""
        out.parent.mkdir(parents=True, exist_ok=True)
        argv = ["-framerate", str(FPS), "-i", str(frames_dir / "%06d.png"), "-i", str(wav)]
        if subtitles is not None:
            argv += ["-i", str(subtitles)]
        argv += ["-map", "0:v", "-map", "1:a"]
        if subtitles is not None:
            argv += ["-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
                     "-disposition:s:0", "default"]
        argv += ["-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "alac", str(out)]
        self._run(argv)

    def decoded_audio_sha256(self, video: Path) -> str:
        pcm = video.with_suffix(".decoded.s16le")
        self._run(["-i", str(video), "-map", "0:a", "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1",
                   "-ar", str(SAMPLE_RATE), str(pcm)])
        digest = hashlib.sha256(pcm.read_bytes()).hexdigest()
        pcm.unlink()
        return digest

    def video_stream_sha256(self, video: Path) -> str:
        """Digest of the coded picture packets, independent of the audio track."""
        out = video.with_suffix(".vhash")
        self._run(["-i", str(video), "-map", "0:v", "-c", "copy", "-f", "hash", "-hash", "sha256", str(out)])
        digest = out.read_text().strip().split("=", 1)[-1]
        out.unlink()
        return digest

    def playback_copy(self, source: Path, out: Path, codec: str = "aac") -> None:
        if codec != "aac":
            raise ShadowmasterError(f"unsupported playback codec {codec}")
        self._run(["-i", str(source), "-map", "0:v", "-map", "0:a", "-map", "0:s?", "-c:v", "copy", "-c:a", "aac",
                   "-b:a", "192k", "-c:s", "copy", "-movflags", "+faststart", str(out)])

    def audio_codec(self, video: Path) -> str:
        result = self.runner.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                  "stream=codec_name", "-of", "default=nw=1:nk=1", str(video)])
        return result.stdout.strip()

    def subtitle_codecs(self, video: Path) -> list[str]:
        result = self.runner.run(["ffprobe", "-v", "error", "-select_streams", "s", "-show_entries",
                                  "stream=codec_name", "-of", "default=nw=1:nk=1", str(video)])
        return [c for c in result.stdout.split() if c]
