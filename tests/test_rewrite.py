"""The retold narration: structure, sources, and the narrowed no-original-text rule."""
import json
import sys

import yaml

from conftest import REPO

sys.path.insert(0, str(REPO / "tools"))
from rewrite_guard import digest, violations, words  # noqa: E402

RIVER = REPO / "productions/the-river"
SCRIPT = yaml.safe_load((RIVER / "rewrite/script.yaml").read_text())
SOURCES = yaml.safe_load((RIVER / "rewrite/sources.yaml").read_text())["sources"]
HASHES = json.loads((RIVER / "rewrite/original-line-hashes.json").read_text())
INDEX = json.loads((RIVER / "narration-index.json").read_text())


def test_scenes_map_one_to_one_onto_the_original():
    assert [s["id"] for s in SCRIPT["scenes"]] == [s["id"] for s in INDEX["scenes"]]


def test_hashes_cover_exactly_the_indexed_lines():
    assert set(HASHES["lines"]) == {lid for s in INDEX["scenes"] for lid in s["lineIds"]}


def test_openings_are_the_first_original_lines_quoted_verbatim():
    """The only original text allowed in the repo: each scene's first line or two."""
    index = {s["id"]: s["lineIds"] for s in INDEX["scenes"]}
    for scene in SCRIPT["scenes"]:
        ids = [o["id"] for o in scene["opening"]]
        assert 1 <= len(ids) <= 2, scene["id"]
        assert ids == index[scene["id"]][: len(ids)], scene["id"]
        for o in scene["opening"]:
            assert digest(words(o["text"])) == HASHES["lines"][o["id"]]["sha256"], o["id"]


def test_new_lines_do_not_repeat_original_text():
    new = [t for s in SCRIPT["scenes"] for t in s["lines"]]
    assert all(isinstance(t, str) and t.strip() for t in new)
    assert violations(new, HASHES) == []


def test_guard_catches_a_copied_line():
    some = next(iter(SCRIPT["scenes"]))["opening"][0]["text"]
    assert violations([some], HASHES)
    assert violations(["Prefix words before. " + some], HASHES)


def test_every_scene_cites_known_sources():
    for scene in SCRIPT["scenes"]:
        assert scene["sources"], scene["id"]
        assert set(scene["sources"]) <= set(SOURCES), scene["id"]
    for key, src in SOURCES.items():
        assert src["url"].startswith("https://"), key
