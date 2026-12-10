# Agent guide

- Read `README.md`, `docs/architecture.md` and `docs/verbs.md` first.
- New capability = a new verb (class in `src/shadowmaster/verbs/`, one line in
  `config.VERBS`) plus a story under `stories/suites/` that calls it. Remove a
  story from `stories/pending.yaml` when it passes (the test is strict).
- Keep every outside effect behind an injected interface (pyiv): files,
  processes, randomness, sound. Tests swap bindings by subclassing the config.
- Times are integer samples at 24 kHz; 1000 samples per frame at 24 fps.
- Do not commit narration text from the original film; see `docs/sources.md`.
- Run `pytest` before pushing.
