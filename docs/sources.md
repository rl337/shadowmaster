# Sources

## The River (1938)

Written and directed by Pare Lorentz for the Farm Security Administration,
narrated by Thomas Hardie Chalmers. A US government work in the public domain.

- Film: National Archives catalog, NAID 13593 — https://catalog.archives.gov/id/13593
  (also Library of Congress item 2007640253; the Internet Archive copy is missing part 3).
- Narration text: Pare Lorentz, *The River* (Stackpole Sons, 1938), whose preface
  says the text is verbatim from the film. OCR text from the Internet Archive:
  https://archive.org/download/riverparelorentz00lorerich/riverparelorentz00lorerich_djvu.txt

### Why the narration text is not in this repository

The original script has passages that this production does not want to
republish as-is, and the
plan is a scene-by-scene rewrite anyway. So the repository keeps only the
narration *structure*: scene ids, titles and line ids, in
`productions/the-river/narration-index.json`. Shots, props and stories refer to
lines by id.

To work with the text locally, put a cleaned copy at
`productions/the-river/local/narration.json` (same shape as the index, with a
`text` on each line). That folder is git-ignored and the loader attaches the
text when it is there. Without it, captions show line ids (`[s02.l03]`) so timing
can still be reviewed. A test (`tests/test_wiring.py`) fails if line text is
ever added to the committed index.

### The retold narration and its one exception

The production's own narration is in `productions/the-river/rewrite/`
(`script.yaml`, with every source in `sources.yaml`). Each of its 22 scenes opens
by quoting the original's first line or two, then turns into a new retelling.
Those quoted openings are the **only** original text allowed in the repository
(decided 2026-12-10), and `tests/test_rewrite.py` enforces it:

- each opening must be the first one or two lines of its scene, and must match
  the original exactly;
- no new line may equal an original line, or contain one that is six words or
  longer (shorter echoes such as "We fought a war" are deliberate and allowed).

CI checks this without the text, using SHA-256 digests of each normalized
original line in `rewrite/original-line-hashes.json`. Regenerate them from a
local copy with `python tools/rewrite_guard.py hash productions/the-river/local/narration.json`.

The production's captions use this script (see `productions/the-river/rewrite/README.md`).

Sources are cited per scene for now. Per-line `claims`, so that `lock_scene`
can refuse a scene with an unsourced claim, are the next step.
