"""Shadow-screen geometry for a point-like lamp behind a flat screen.

The screen is the plane z = 0. A lamp sits ``L`` cm behind it; a prop's plane
sits ``d`` cm behind the screen (0 <= d < L). A point (x, y) on the prop casts
to the screen at ``lamp + (point - lamp) * L / (L - d)``. So a prop's shadow is
scaled by L / (L - d), a sideways lamp move of dx shifts the shadow by
``-dx * d / (L - d)``, and a lamp of diameter s gives a penumbra of
``s * d / (L - d)``. These are the same similar-triangle rules a puppeteer
uses with a ruler.
"""

from __future__ import annotations

from .errors import PlanError


def scale(lamp_z: float, depth: float) -> float:
    if depth >= lamp_z:
        raise PlanError(f"prop at {depth} cm is not between the lamp ({lamp_z} cm) and the screen")
    return lamp_z / (lamp_z - depth)


def project(point: tuple[float, float], depth: float, lamp: tuple[float, float, float]) -> tuple[float, float]:
    lx, ly, lz = lamp
    k = scale(lz, depth)
    return lx + (point[0] - lx) * k, ly + (point[1] - ly) * k


def penumbra(lamp_size: float, lamp_z: float, depth: float) -> float:
    return lamp_size * depth / (lamp_z - depth)


def shift_for_lamp_move(dx: float, lamp_z: float, depth: float) -> float:
    return -dx * depth / (lamp_z - depth)
