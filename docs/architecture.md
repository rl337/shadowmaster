# Architecture

```
productions/<id>/          plan data: narration index, shot plan, scene props,
                           figures/*.yaml, staging/<shot>.yaml, score/, studios/
stories/suites/            MechaHarness-format acceptance stories (the spec)
src/shadowmaster/
  verbs/                   the verb layer = the programmatic interface
  stories/runner.py        runs stories against the verb layer
  model/                   production plan, validation, figures
  stage.py, optics.py      lamps, props, tracks; similar-triangle optics
  staging.py               shot staging -> live Stage; the ruler for measuring
  render/raster.py         per-lamp shadow passes summed on the cloth
  render/video.py          FFmpeg muxing through an injected ProcessRunner
  sound/soundtrack.py      submediant score rendering behind an interface
  config.py                pyiv wiring
```

## One clock

Everything runs on submediant's 24 kHz sample clock. At 24 fps a video frame
is exactly 1000 samples, so a laser stroke, a drum note and a narration word
can be compared exactly. Story params like `frame: 48000` are samples.

## Optics

The screen is z = 0; each lamp sits `z` cm behind it; each prop sits at its
depth band's distance `d`. Shadows are similar triangles: scale `L/(L-d)`,
sideways shift `-dx·d/(L-d)` for a lamp move `dx`, penumbra `size·d/(L-d)`.
Depth bands D0–D4 come from `scene-props.json` (0, 10, 45, 110, 200 cm).

Each lamp lights only the bands it is assigned, and only props that list it
(barn doors and flags on a real stage). The renderer does one pass per lamp:
lamp colour × inverse-square-and-cosine hot spot × what every cast prop lets
through (opacity and dye tint), blurred at the edges by that lamp's penumbra.
Passes add, so two coloured lamps make two coloured shadows. Flame lamps
flicker from an explicit seed through the injected `NoiseSource`.

Overhead projectors (O1, O2) throw an acetate sheet (`render/acetate.py`) from
where they stand: each screen pixel is lit along the ray from the projector lens,
so an off-centre projector keystones its image and lights its near side more.
Sheets are rasterised once in their own space and sampled through the
projector's geometry. Black ink blocks the light and transparent marker passes
only its own colour, so a river traced in blue marker glows blue on the screen. Puppets in a projector's bands block it like any lamp. Props can fade
(`fade_prop`), and set pieces marked `fullbleed` are checked by
`inspect_edges` so their ends and bottoms never show.

## Geography sequence (scenes 02–03)

`productions/the-river/geography.yaml` lists every place each narration line
names, which stylized map sheet is up and what its overlay marks, and the
terrain set piece shown.
`tools/stage_geography.py` turns that into shot staging: each place's terrain
fades in, drifts slowly sideways (one way for a whole scene, the other way in the next) and
cross-fades into the next. Projectors O1 and O2 stand either side of the
centred key lamp, both aimed at the screen centre and wide enough to fill it;
they take turns, so each new sheet is loaded on the dark projector and
dissolves in as the other fades, with the named rivers traced in blue (in the
tributary litany, earlier rivers stay traced in a lighter marker). Times are written relative to narration lines. The basin map in
`maps/basin.json` is hand traced and approximate, like a classroom sketch map.

Measurements (`measure_shadow`, `measure_parallax`) rasterise the shadow at
10 px/cm and read its extent, like a ruler on the cloth, and compare against
the closed-form optics.

## Dependency injection

`ShadowmasterConfig` binds the filesystem (pyiv `RealFilesystem`), FFmpeg
(pyiv `RealProcessRunner`), randomness (`SeededNoise`), the render profile,
the frame renderer, the shot stager, and the soundtrack renderer
(`SubmediantSoundtrack`). Verbs are registered in a pyiv map multibinder keyed
by verb name, and `VerbRegistry` receives `Dict[str, Verb]`. Adding a verb means
adding a class and one line in `config.VERBS`; tests swap any binding by
subclassing the config (`PreviewConfig` uses 320×180 frames).

## Sound

`compile_score` renders a submediant song (`submediant.performance` JSON),
binding and equipment studio. The headwaters score uses a xylophone and a drum
kit. Long scenes go through submediant's spooled export. The scene master
muxes the authored window of that render as ALAC; `render_scene` decodes it
back from the MP4 to prove it is sample-identical. `export_playback` makes the
AAC browser copy with the picture stream copied.

Known gap: submediant's marimba is pinned to macOS float64 kernels and refuses
to render on Linux, so the studio uses the xylophone for now.
