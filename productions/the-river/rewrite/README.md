# The River, retold

A scene-by-scene rewrite of the narration of *The River* (1938). Each scene opens
with the original's first line or two, quoted, then turns into a 1619 Project–style
retelling of the same scene that centers the people the film's "we" leaves out:
the Native nations whose names the rivers carry, the enslaved and convict labor
behind the levees and the cotton, the Black refugees held in guarded camps in
1927, the families moved off TVA land.

- `script.yaml`: the 22 scenes, mapped one to one onto `../narration-index.json`
  so the shot plan still fits. `opening` holds the quoted original lines by id;
  `lines` holds the new narration (ids `rNN.lMM` by position).
- `sources.yaml`: every source, by key. Each scene lists the keys it relies on.
- `original-line-hashes.json`: digests that let `tests/test_rewrite.py` prove no
  other original text slipped in. See `docs/sources.md`.

Status: draft.
