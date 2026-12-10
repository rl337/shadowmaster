"""Run MechaHarness-format user stories against the verb layer.

A suite is ``stories/suites/<suite>/suite.yaml`` plus ``stages/NNN_<id>.yaml``.
Each stage is a ``kind: user_story`` with ``environment``, ``steps`` (each
``do: {verb: params}`` with optional ``expect`` and ``save``), ``complete``
expectations, and ``cleanup``. Suites with ``filesystem: {type: suite}`` stages
share one workspace, so later stages can use earlier outputs.
"""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from ..verbs.base import Session, VerbRegistry

_MISSING = object()


def lookup(data: Any, dotted: str) -> Any:
    cur = data
    for part in str(dotted).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, dict) and part.isdigit() and int(part) in cur:
            cur = cur[int(part)]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return _MISSING
    return cur


class ExpectationFailed(AssertionError):
    pass


def check(expectations: list[dict], result: dict, saved: dict, where: str) -> None:
    for exp in expectations or []:
        key = exp["key"]
        actual = lookup(result, key)
        if actual is _MISSING:
            actual = lookup(saved, key)
        if actual is _MISSING:
            raise ExpectationFailed(f"{where}: no value for {key}")
        if "value_from" in exp:
            expected = lookup(saved, exp["value_from"])
            if expected is _MISSING:
                expected = lookup(result, exp["value_from"])
            if expected is _MISSING:
                raise ExpectationFailed(f"{where}: no saved value {exp['value_from']}")
        else:
            expected = exp.get("value")
        kind = exp["kind"]
        tol = exp.get("tolerance")
        if kind == "equals":
            ok = abs(float(actual) - float(expected)) <= float(tol) if tol is not None else actual == expected
        elif kind == "not_equals":
            ok = actual != expected
        elif kind == "gte":
            ok = actual >= expected
        elif kind == "lte":
            ok = actual <= expected
        elif kind == "contains":
            ok = any(str(expected) in str(a) for a in actual) if isinstance(actual, list) else str(expected) in str(actual)
        elif kind == "nonempty":
            ok = bool(actual)
        else:
            raise ExpectationFailed(f"{where}: unknown expectation kind {kind}")
        if not ok:
            raise ExpectationFailed(f"{where}: expected {key} {kind} {expected!r}"
                                    f"{f' ± {tol}' if tol is not None else ''}, got {actual!r}")


@dataclass
class StageFile:
    path: Path
    doc: dict

    @property
    def id(self) -> str:
        return self.doc["id"]


@dataclass
class Suite:
    path: Path
    doc: dict
    stages: list[StageFile] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.doc["id"]


def load_suites(root: Path) -> list[Suite]:
    suites = []
    for suite_file in sorted(root.glob("*/suite.yaml")):
        suite = Suite(suite_file.parent, yaml.safe_load(suite_file.read_text()))
        for stage_file in sorted((suite_file.parent / "stages").glob("*.yaml")):
            suite.stages.append(StageFile(stage_file, yaml.safe_load(stage_file.read_text())))
        suites.append(suite)
    return suites


class StoryRunner:
    def __init__(self, registry: VerbRegistry, search_roots: list[Path]):
        self.registry = registry
        self.search_roots = search_roots
        self._suite_workspaces: dict[str, Path] = {}

    def workspace_for(self, suite_id: str, stage: dict) -> Path:
        kind = ((stage.get("environment") or {}).get("filesystem") or {}).get("type", "temp")
        if kind == "suite":
            if suite_id not in self._suite_workspaces:
                self._suite_workspaces[suite_id] = Path(tempfile.mkdtemp(prefix=f"sm-{suite_id}-"))
            return self._suite_workspaces[suite_id]
        return Path(tempfile.mkdtemp(prefix=f"sm-{stage['id']}-"))

    def close(self) -> None:
        for ws in self._suite_workspaces.values():
            shutil.rmtree(ws, ignore_errors=True)
        self._suite_workspaces.clear()

    def run_stage(self, suite_id: str, stage: dict) -> Session:
        if stage.get("kind") != "user_story":
            raise ValueError(f"{stage.get('id')}: not a user_story")
        workspace = self.workspace_for(suite_id, stage)
        session = Session(workspace=workspace, search_roots=self.search_roots)
        env = stage.get("environment") or {}
        try:
            if env.get("production"):
                self.registry.call(session, "load_production", {"path": f"productions/{env['production']}"})
            for i, step in enumerate(stage.get("steps") or []):
                (verb, params), = step["do"].items()
                where = f"{stage['id']} step {i + 1} ({verb})"
                result = self.registry.call(session, verb, params or {})
                check(step.get("expect"), result, session.results, where)
                if step.get("save"):
                    session.results[step["save"]] = result
            check((stage.get("complete") or {}).get("expect"), session.last, session.results,
                  f"{stage['id']} complete")
        finally:
            for step in stage.get("cleanup") or []:
                (verb, params), = step["do"].items()
                self.registry.call(session, verb, params or {})
            if workspace not in self._suite_workspaces.values():
                shutil.rmtree(workspace, ignore_errors=True)
        return session
