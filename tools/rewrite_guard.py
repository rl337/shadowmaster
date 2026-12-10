"""Guard for the retold narration (productions/the-river/rewrite/).

The original 1938 narration text is not committed. The only exception, decided by
the production, is each rewritten scene's quoted opening (its first line or two).
To let CI enforce that without the text, the repository keeps unsalted SHA-256
digests of each *normalized* original line in original-line-hashes.json.

    python tools/rewrite_guard.py hash productions/the-river/local/narration.json
        regenerates original-line-hashes.json from a local copy of the text.

The checks themselves live in tests/test_rewrite.py and use the helpers here.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HASHES = REPO / "productions/the-river/rewrite/original-line-hashes.json"

# An original line this long or longer may not appear inside a new line, even as part of it.
# Shorter phrases ("We fought a war", "First came the dams") are deliberate echoes and allowed,
# but a new line may never be identical to any original line.
MIN_CONTAINED_WORDS = 6


def words(text: str) -> list[str]:
    text = text.lower().replace("—", " ").replace("-", "")
    return re.sub(r"[^a-z0-9 ]", " ", text).split()


def digest(ws: list[str]) -> str:
    return hashlib.sha256(" ".join(ws).encode()).hexdigest()


def build(narration: dict) -> dict:
    return {
        "format": "shadowmaster.original-line-hashes",
        "version": 1,
        "normalize": "lowercase; em dash to space; drop hyphens; non-alphanumerics to space; split on whitespace; join with one space",
        "lines": {l["id"]: {"words": len(words(l["text"])), "sha256": digest(words(l["text"]))}
                  for s in narration["scenes"] for l in s["lines"]},
    }


def violations(new_lines: list[str], hashes: dict) -> list[tuple[str, str]]:
    """(new line, original id) pairs where a new line repeats original text."""
    exact = {h["sha256"]: lid for lid, h in hashes["lines"].items()}
    by_len: dict[int, dict[str, str]] = {}
    for lid, h in hashes["lines"].items():
        if h["words"] >= MIN_CONTAINED_WORDS:
            by_len.setdefault(h["words"], {})[h["sha256"]] = lid
    out = []
    for text in new_lines:
        ws = words(text)
        if digest(ws) in exact:
            out.append((text, exact[digest(ws)]))
            continue
        for n, table in by_len.items():
            for i in range(len(ws) - n + 1):
                lid = table.get(digest(ws[i:i + n]))
                if lid:
                    out.append((text, lid))
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "hash":
        sys.exit(__doc__)
    HASHES.write_text(json.dumps(build(json.loads(Path(sys.argv[2]).read_text())), indent=1) + "\n")
    print(f"wrote {HASHES}")
