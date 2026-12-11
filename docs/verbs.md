# Verb catalog

The verb layer is the programmatic interface for producing shows. Each verb is a typed, dependency-injected class (pyiv) with a params model and a `run` that returns a result dict, the same shape as MechaHarness `CliVerb`s. Stories call verbs through `steps: - do: {verb: params}` and assert on the returned keys in `expect`. A production is just a sequence of verb calls, so the stories that test the verbs are also the first scripts that build the show.

| Status | Verb | Params | Does | Returns |
| --- | --- | --- | --- | --- |
| built | `load_production` | production (path) | Load the production directory: narration index (ids only), shot-plan.json, scene-props.json, stage config. | production_id, scene_count, shot_count, prop_count, errors |
| built | `validate_plan` | scope (all, scene, shot) | Check every shot, prop, depth band, light and line id resolves; refuse ambiguous or dangling references. | valid, errors[], warnings[] |
| built | `define_figure` | id, parts[], joints[], rods[], material | Create a puppet or prop from silhouettes, joints, rod points and hide material. | figure_id, part_count, joint_count |
| built | `rig_light` | id, kind (flame, electric, colored, wash, overhead), position_cm, radius_cm, back (black, spherical, parabolic), reflector_radius_cm, reflectivity, focal_cm, color, flicker_seed, bands[] | Place a light rig and the depth bands it casts. | light_id, bands |
| built | `move_light` | id, move (dolly, truck, pedestal, pan, tilt, intensity; orbit planned), from, to, start, end, easing | Animate a light rig like a camera. | light_id, keyframes |
| built | `place_prop` | id, figure, band, x_cm, y_cm, scale (a smaller or larger cut-out of the figure), lights[] | Put a figure on stage at a depth band. | prop_id, depth_cm |
| built | `move_prop` | id, path, start, end, easing | rod_tip paths | Move a prop, or drive an articulated figure by its rods. | prop_id, keyframes |
| planned | `draw_laser` | id, path or map, color, start, end, sync | Draw front-laser paths or the growing basin map (never lettering: text is captions only). | laser_id, strokes |
| planned | `cue_sound` | line_id | beat, kind, part | Compile a sound cue into a submediant note. | note_id, frame |
| built | `compile_score` | score, binding, studio | Render the music and cue parts through submediant. | pcm_frames, sample_rate, sha256 |
| planned | `align_narration` | audio, lines[] | Place each narration line on the 24 kHz clock. | line_frames{}, unaligned[] |
| built | `render_frame` | shot_id, frame | Render one frame (for checks and stills). | image_sha256, width, height |
| built | `measure_shadow` | prop_id, frame, light_id | Measure a prop's shadow on the screen. | scale, x_cm, y_cm, penumbra_cm, tint |
| planned | `inspect_sync` | shot_id | Report cue, note and frame alignment for a shot. | cues[{id, intended_frame, actual_frame, offset}] |
| built | `render_shot` | shot_id, out, fps | Render a shot to video with its audio. | path, frames, audio_sha256, video_frames |
| built | `render_scene` | scene_id, out | Render every shot of a scene in order. | path, shots, duration_s |
| built | `export_playback` | source, codec | Make a browser playback copy (AAC) from the lossless master. | path, codec |
| planned | `estimate_render` | scope | Estimate render time and memory before running. | seconds, peak_mb, cached_shots |
| built | `explain_geometry` | shot_id, prop_id | Produce a side-view diagram of lamp, prop and screen for teaching. | svg_path, values{} |

Time values are integer frames on the 24 kHz audio clock unless a key ends in `_s`. Depth bands are D0 to D4 from `scene-props.md`.

## Added while building milestone 1

| Status | Verb | Params | Does | Returns |
| --- | --- | --- | --- | --- |
| built | `measure_parallax` | props[], light_id, from_frame, to_frame | How far each prop's shadow moves between two times. | shift_cm{} |
| built | `fork_scene` | scene_id, as | Copy a scene, its shots and staging under a new id. | scene_id, source_digest, fork_digest |
| built | `plan_digest` | scene_id | Content digest of one scene's plan. | digest |
| built | `lock_scene` | scene_id | Lock a scene; refuses while a claim lacks a source. | locked, unsourced_lines[] |
| built | `attach_source` | line_id, source | Source every unsourced claim on a line. | claims |
| built | `caption_scene` | scene_id, out | Plan narration captions (estimated timing until alignment) and write WebVTT + SRT. | cue_count, lines_in_order, overlaps, cues[] |
| built | `fade_prop` | id, to, start, end, easing | Fade a prop's shadow in or out (opacity 0 to 1). | prop_id, keyframes |
| built | `mark_slide` | id (overhead projector), slide (sheet name; default the one on the glass at start), rivers[] or all, places[], color, start, end | Lay a pre-traced overlay acetate (rivers and place rings in marker) on the projector from start to end. A sheet of plastic cannot animate, so a mark is on or off. | light_id, marks |
| built | `change_slide` | id (overhead projector), show (sheet name), start | Swap the sheet on the glass (stage it while the projector is dark). | light_id, sequence |
| built | `inspect_edges` | scene_id or shot_id, every_s | Check no full-bleed set piece shows an end or bottom edge at any sampled time. | exposed_edges, checks, examples[] |
| built | `inspect_map` | scene_id | Check every place a line names is traced on the acetate while it is spoken. | lines_naming_places, untraced_lines[] |
| planned | `explain_frame`, `load_figure`, `sample_joint`, `archive_scene`, `restore_archive` | | Named by stories in `stories/pending.yaml`. | |

`render_scene` takes `captions: off | track | burn` (default `track`: a toggleable mov_text caption track plus `.srt`/`.vtt` sidecars; `burn` also draws them into the picture).

`rig_light`, `move_light`, `place_prop` and `move_prop` accept `scene:` to write the step into every shot of a scene (that is how a fork is re-staged). Shot staging files under `productions/<id>/staging/` are lists of these same four verbs. Run `shadowmaster verbs` for the live list.

### Times in staging

`start` and `end` take samples or a narration-relative time such as `s02.l03.start-1.2s` or `s03.l09.end+0.5s`.
These follow the line's caption cue today and its aligned narration later, so staging never needs re-timing by hand.

### Lamp inventory

`scene-props.json` lists the stage's lamps; `rig_light` ids must come from it:
K key flame, E cool electric, C coloured rig, W back wash, O1 and O2 overhead projectors, F front laser (milestone 2).
`rig_light` takes `kind: overhead` with `slide` (a map JSON), `slides: {name: {center: [lon, lat], span_deg}}`
(the sheets in its tray, cut from that map), `show` (the sheet on the glass), `aim_cm: [x, y]` (where on the
screen the projector points) and `throw_width_cm` (image width at the aim point). The image is projected
from the projector's real position: off centre it keystones (larger and dimmer on the far side). Sheets are
stylized: bare city dots as landmarks and rivers in ink, no outline, so they can be cropped hard.
Nothing on the screen is lettered: words reach the audience only through the closed captions.
`inspect_map` reports lines whose traced features land off screen and each projector's screen coverage.
Any lamp can take
`top_cut: {y_cm, soft_cm, floor}` (a barn door that dims the beam above a height).

### Lamp sources and backs

Every lamp has a source `radius_cm` (the old `size_cm` is still accepted as a diameter). A bigger
source gives a wider penumbra: `penumbra = 2·radius · d / (L − d)` for a puppet `d` cm from the cloth
with the lamp `L` cm away. What sits behind the source is `back`:

- `black` (default): a fully absorbing back. Only direct light, the crispest shadows, an even wide field.
- `spherical`: a mirror centred on the source returns rear light through it; the source and its image read
  as one source 1.25× larger. A little softer, same wide field.
- `parabolic`: the source sits at the focus (`focal_cm`) of a dish `reflector_radius_cm` in radius, with
  `reflectivity` 0..1. The rear light leaves the whole dish mouth as a beam, so the screen gets a hot spot
  and every shadow gets a hard core (from the source) inside a soft halo (from the dish mouth).

`intensity` is the brightness at the hot spot, so changing the back changes beam shape and softness, not exposure.
### No incidental shadows

A lamp only shadows props standing between it and the screen. Overhead projectors stand in front of
the puppets (closer to the screen), so their beams never cross a puppet and never cast a second,
offset shadow. In scenes 02-03 the key K is a tight spotlight 750 cm back (`radius_cm: 0.6`,
`beam_deg: 36`, a cone that just covers the screen), the near terrain stands at D5 (340 cm, behind
the projector line) and the far range at D6 (450 cm). The wash W stands beside the key at 750 cm: lamps at the same
place magnify a puppet equally, so W only adds a soft halo around the key's shadow, never a second offset one. The cut-outs are made
smaller (`place_prop scale`) so they print the same size as before. Projectors get
`slide_mask_bottom` (an opaque card held over the bottom of the glass, soft edge `slide_mask_soft_cm`)
so the map stays off the near terrain.

### Three layers and rod puppets (scenes 02-03)

- Foreground (D5, 330 cm): a fixed ground ledge along the bottom of the screen and rod puppets carried along it
  (cattle, bison, deer, turkeys, heron; pines, fences, barns, windmills, reeds). They block K, W and the
  cool fill E, so they print black and sharp, and drift furthest.
- Near background (D6, 390 cm): each place's terrain. It blocks K and W but not the foreground-only fill
  E, so E alone lights its shadow: mid grey.
- Far background (D7, 480 cm): the distant range, cast by the soft wash W: pale and blurred, slowest.

A figure's `rods: [{part, at: [x, y], length, width}]` draws the operator's stick straight down from
`at`; it shows wherever nothing else covers it, e.g. between an animal's legs. Rods are not counted in a
shadow's measured extent.

### Layered shadows

Depth alone puts the blurriest layer next to the lamp, where it is also the biggest and moves most when the
lamp moves, so it reads as foreground. For a dull, blurred background behind a sharp, dark foreground, give
each layer its own lamp: cast the background only by a big, dim source (e.g. W, `radius_cm: 10` at 350 cm,
the background props listing only `W`), and let the foreground block every lamp. The background's shadow is
then filled by the other lamps' light (grey) and spread by the big source (blurred), while the foreground,
just off the cloth, stays black and crisp. Parallax comes from moving the layers at different speeds
(scenes 02 and 03: the far range drifts a third as far as the near terrain).

Overhead projectors also take `focus_blur_cm` (projector focus on the ink and marker), `slide_edge_cm`
(softness of the lit patch's border) and `slide_vignette` (how much darker its corners are).
