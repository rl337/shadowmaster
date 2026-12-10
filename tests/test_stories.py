"""Every MechaHarness-format story under stories/suites is an acceptance test.

Stages run in file order; stages that share a suite workspace (``filesystem:
{type: suite}``) see each other's outputs. Stories listed in
stories/pending.yaml are strict expected failures until their verbs land.
"""

from pathlib import Path

import pytest
import yaml

from shadowmaster.config import PreviewConfig, registry
from shadowmaster.stories.runner import StoryRunner, load_suites

REPO = Path(__file__).resolve().parents[1]
STORIES = REPO / "stories"
PENDING = yaml.safe_load((STORIES / "pending.yaml").read_text()) or {}
SUITES = load_suites(STORIES / "suites")


@pytest.fixture(scope="module")
def runner():
    r = StoryRunner(registry(PreviewConfig), [REPO, STORIES])
    yield r
    r.close()


def _cases():
    for suite in SUITES:
        for stage in suite.stages:
            marks = [pytest.mark.story]
            if stage.id in PENDING:
                marks.append(pytest.mark.xfail(reason=PENDING[stage.id], strict=True))
            yield pytest.param(suite.id, stage.doc, id=f"{suite.id}/{stage.id}", marks=marks)


@pytest.mark.parametrize("suite_id,stage", list(_cases()))
def test_story(runner, suite_id, stage):
    runner.run_stage(suite_id, stage)


def test_every_pending_story_exists():
    ids = {stage.id for suite in SUITES for stage in suite.stages}
    assert set(PENDING) <= ids
