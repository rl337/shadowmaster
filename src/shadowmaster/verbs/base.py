"""The verb layer: the programmatic interface for producing shows.

Each verb is a small injected class with a ``name`` and a ``run(session,
params)`` that returns a plain result dict. Stories call verbs with
``do: {verb: params}``; scripts and the CLI call the same ``VerbRegistry``.
A production is a sequence of verb calls, and shot staging files are too.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Dict

from ..errors import VerbError
from ..model.figure import FigureLibrary
from ..model.production import Production
from ..sound.soundtrack import Soundtrack
from ..stage import Stage

DEFAULT_BANDS = {"D0": 0.0, "D1": 10.0, "D2": 45.0, "D3": 110.0, "D4": 200.0}


@dataclass
class Session:
    """Mutable state for one run: the loaded production, the live stage, saved results."""

    workspace: Path
    search_roots: list[Path]
    production: Production | None = None
    figures: FigureLibrary | None = None
    stage: Stage | None = None
    stage_shot: str | None = None
    soundtracks: dict[str, Soundtrack] = field(default_factory=dict)
    results: dict[str, Any] = field(default_factory=dict)
    last: dict[str, Any] = field(default_factory=dict)

    def resolve(self, path: str) -> Path:
        """Find an input: workspace first, then the read-only roots (repo, stories)."""
        p = Path(path)
        if p.is_absolute():
            return p
        for root in [self.workspace, *self.search_roots]:
            if (root / p).exists():
                return root / p
        raise VerbError(f"cannot find {path}")

    def output(self, path: str) -> Path:
        out = Path(path) if Path(path).is_absolute() else self.workspace / path
        out.parent.mkdir(parents=True, exist_ok=True)
        return out

    def require_production(self) -> Production:
        if self.production is None:
            raise VerbError("no production loaded; call load_production first")
        return self.production


class Verb(ABC):
    name: ClassVar[str]
    summary: ClassVar[str] = ""

    @abstractmethod
    def run(self, session: Session, params: dict) -> dict:
        ...


class VerbRegistry:
    def __init__(self, verbs: Dict[str, Verb]):
        self.verbs = verbs

    def names(self) -> list[str]:
        return sorted(self.verbs)

    def call(self, session: Session, name: str, params: dict | None = None) -> dict:
        verb = self.verbs.get(name)
        if verb is None:
            raise VerbError(f"verb {name} is not implemented yet")
        result = verb.run(session, dict(params or {}))
        session.last = result
        return result
