"""Score rendering through submediant, behind an injectable interface."""

from __future__ import annotations

import hashlib
import json
import tempfile
import wave
from pathlib import Path
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

import numpy as np
from pyiv.files import Filesystem


@dataclass
class Soundtrack:
    pcm: np.ndarray  # int16 mono at 24 kHz, trimmed or padded to the authored length
    duration_frames: int

    @property
    def sha256(self) -> str:
        return hashlib.sha256(np.asarray(self.pcm, dtype="<i2").tobytes()).hexdigest()


class SoundtrackRenderer(ABC):
    @abstractmethod
    def render(self, song: str, binding: str, studio: str) -> Soundtrack:
        """Render a submediant song with a binding and equipment studio (paths)."""


class SubmediantSoundtrack(SoundtrackRenderer):
    def __init__(self, fs: Filesystem):
        self.fs = fs

    def render(self, song: str, binding: str, studio: str) -> Soundtrack:
        from submediant import EquipmentStudio
        from submediant.equipment_model import EquipmentStudioDefinition
        from submediant.performance_model import MusicalSong, PerformanceBinding

        song_doc = json.loads(self.fs.read_text(song))
        definition = EquipmentStudioDefinition.from_dict(json.loads(self.fs.read_text(studio), parse_float=Decimal))
        musical = MusicalSong.from_dict(song_doc)
        bind = PerformanceBinding.from_dict(json.loads(self.fs.read_text(binding)))
        # Spooled export keeps long scenes under submediant's in-memory observation limit.
        with tempfile.TemporaryDirectory(prefix="sm-score-") as tmp:
            wav_path = Path(tmp) / "score.wav"
            with EquipmentStudio(definition).session(musical, bind).export(wav_path):
                pass
            with wave.open(str(wav_path), "rb") as w:
                channels = w.getnchannels()
                pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").copy()
            if channels > 1:
                pcm = pcm.reshape(-1, channels)
        if pcm.ndim > 1:
            pcm = pcm.mean(axis=1).astype(np.int16)
        n = musical.duration_frames
        window = np.zeros(n, dtype=np.int16)
        window[: min(n, len(pcm))] = pcm[:n]
        return Soundtrack(window, n)
