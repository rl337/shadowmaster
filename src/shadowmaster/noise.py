"""Injected randomness. Every random-looking effect takes an explicit seed."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class NoiseSource(ABC):
    @abstractmethod
    def value(self, seed: int, t: float) -> float:
        """Smooth noise in [-1, 1] at time t (in video frames) for a seed."""


class SeededNoise(NoiseSource):
    """Value noise on integer knots, cosine-interpolated; pure function of (seed, t)."""

    def __init__(self, knot_frames: float = 3.0):
        self.knot = knot_frames

    def _knot(self, seed: int, k: int) -> float:
        return float(np.random.default_rng([int(seed) & 0xFFFFFFFF, k & 0xFFFFFFFF]).uniform(-1, 1))

    def value(self, seed: int, t: float) -> float:
        u = t / self.knot
        k = int(np.floor(u))
        f = u - k
        w = (1 - np.cos(np.pi * f)) / 2
        return (1 - w) * self._knot(seed, k) + w * self._knot(seed, k + 1)
