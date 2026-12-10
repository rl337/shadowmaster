# shadowmaster

A virtual shadow puppet theater. Rigged lamps (moved like cameras), props on
depth bands between lamp and screen, jointed hide figures, and a front laser
(milestone 2) render shadow-play video; [submediant](https://github.com/rl337/submediant)
renders the sound on the same 24 kHz clock.

The stagecraft borrows from several traditions — wayang kulit's single flame
and dalang, Chinese piyingxi's dyed translucent figures, Karagöz's screen
comedy — and from big projected-silhouette shows, for contemporary,
Western-themed productions.

The first production is **The River** (Pare Lorentz, 1938). Milestone 1 is
scenes 02–03 (the headwaters and the tributary litany). See
[docs/sources.md](docs/sources.md) for where the film and narration come from
and why the narration text is not stored here.

## How it's organised

- **Verbs are the interface.** Every way of building a show is a verb
  (`rig_light`, `place_prop`, `move_light`, `render_scene`, …). Shot staging
  files, production scripts, the CLI and the tests all call the same verbs.
  Catalog: [docs/verbs.md](docs/verbs.md).
- **Stories are the spec.** `stories/suites/` holds MechaHarness-format user
  stories written for a production team of personas
  ([stories/README.md](stories/README.md)). Each story is a YAML list of verb
  calls with expectations, and each one runs as a test. Stories whose verbs
  aren't built yet are listed in `stories/pending.yaml`.
- **Everything is injected.** pyiv wires files, FFmpeg, randomness, rendering
  and submediant; verbs are a pyiv map multibinder. See
  [docs/architecture.md](docs/architecture.md).

## Use it

Needs Python 3.11+ and FFmpeg.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -e '.[test]'           # pulls submediant from GitHub
shadowmaster verbs                 # list the verb layer
shadowmaster stories               # run the acceptance stories (PASS / PENDING / FAIL)
pytest                             # same stories plus unit tests
```

Render the headwaters scene with a production script:

```yaml
# headwaters.yaml
- do: {load_production: {path: productions/the-river}}
- do: {validate_plan: {scope: scene, id: s02}}
- do: {render_scene: {scene_id: s02, out: build/s02.mp4}}
- do: {export_playback: {source: build/s02.mp4, out: build/s02.web.mp4}}
```

```sh
shadowmaster run headwaters.yaml --workspace build/ws --profile laptop
```

## Status

Milestone 1 in progress. Built: plan loading and validation, figures with
joints and dyed hide, lamp rigs with camera moves and seeded flame flicker,
band-limited multi-lamp shadow rendering with penumbra, measurement verbs,
submediant scoring, scene masters and browser copies with closed captions
(estimated timing until the narration audio is aligned), scene forks and source
locking. Scenes 02–03 have
the geography sequence: drifting full-bleed terrain for every place named and a
classroom overhead-projector map with the named rivers traced in blue.
Next: rod physics, the front laser layer, narration alignment
and sync inspection, render estimates and archives.
