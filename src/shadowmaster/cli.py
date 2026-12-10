"""Command line: list verbs, run a production script, or run the stories.

    shadowmaster verbs
    shadowmaster run script.yaml --workspace build/ws [--profile preview]
    shadowmaster stories [--suite milestone_headwaters] [--profile preview]

A production script is a YAML list of ``- do: {verb: params}`` steps, the same
shape as a story's steps.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from .config import ShadowmasterConfig, registry
from .errors import ShadowmasterError
from .stories.runner import ExpectationFailed, StoryRunner, load_suites
from .verbs.base import Session


def _config(profile: str):
    return type("CliConfig", (ShadowmasterConfig,), {"profile_name": profile})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shadowmaster")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verbs", help="list the verb layer")
    run = sub.add_parser("run", help="run a YAML production script of verb steps")
    run.add_argument("script")
    run.add_argument("--workspace", default="build/workspace")
    run.add_argument("--profile", default="laptop", choices=["preview", "laptop", "master"])
    stories = sub.add_parser("stories", help="run the acceptance stories")
    stories.add_argument("--root", default="stories")
    stories.add_argument("--suite")
    stories.add_argument("--profile", default="preview", choices=["preview", "laptop", "master"])
    args = parser.parse_args(argv)

    if args.command == "verbs":
        reg = registry()
        for name in reg.names():
            print(f"{name:18} {reg.verbs[name].summary}")
        return 0

    if args.command == "run":
        reg = registry(_config(args.profile))
        workspace = Path(args.workspace).resolve()
        workspace.mkdir(parents=True, exist_ok=True)
        session = Session(workspace, [Path.cwd(), Path(args.script).resolve().parent])
        steps = yaml.safe_load(Path(args.script).read_text())
        steps = steps.get("steps", steps) if isinstance(steps, dict) else steps
        try:
            for step in steps:
                (verb, params), = step["do"].items()
                result = reg.call(session, verb, params or {})
                print(json.dumps({verb: result}, default=str))
                if step.get("save"):
                    session.results[step["save"]] = result
        except ShadowmasterError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0

    root = Path(args.root).resolve()
    pending = yaml.safe_load((root / "pending.yaml").read_text()) if (root / "pending.yaml").exists() else {}
    runner = StoryRunner(registry(_config(args.profile)), [root.parent, root])
    failures = 0
    try:
        for suite in load_suites(root / "suites"):
            if args.suite and suite.id != args.suite:
                continue
            for stage in suite.stages:
                label = f"{suite.id}/{stage.id}"
                try:
                    runner.run_stage(suite.id, stage.doc)
                    print(f"PASS     {label}")
                except (ExpectationFailed, ShadowmasterError) as exc:
                    if stage.id in (pending or {}):
                        print(f"PENDING  {label}: {pending[stage.id]}")
                    else:
                        failures += 1
                        print(f"FAIL     {label}: {exc}")
    finally:
        runner.close()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
