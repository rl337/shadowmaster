# Verb catalog

The verb layer is the programmatic interface for producing shows. Each verb is a typed, dependency-injected class (pyiv) with a params model and a `run` that returns a result dict, the same shape as MechaHarness `CliVerb`s. Stories call verbs through `steps: - do: {verb: params}` and assert on the returned keys in `expect`. A production is just a sequence of verb calls, so the stories that test the verbs are also the first scripts that build the show.

| Status | Verb | Params | Does | Returns |
| --- | --- | --- | --- | --- |
| built | `load_production` | production (path) | Load the production directory: narration index (ids only), shot-plan.json, scene-props.json, stage config. | production_id, scene_count, shot_count, prop_count, errors |
| built | `validate_plan` | scope (all, scene, shot) | Check every shot, prop, depth band, light and line id resolves; refuse ambiguous or dangling references. | valid, errors[], warnings[] |
| built | `define_figure` | id, parts[], joints[], rods[], material | Create a puppet or prop from silhouettes, joints, rod points and hide material. | figure_id, part_count, joint_count |
| built | `rig_light` | id, kind (flame, electric, colored, wash), position_cm, size_cm, color, flicker_seed, bands[] | Place a light rig and the depth bands it casts. | light_id, bands |
| built | `move_light` | id, move (dolly, truck, pedestal, pan, tilt, intensity; orbit planned), from, to, start, end, easing | Animate a light rig like a camera. | light_id, keyframes |
| built | `place_prop` | id, figure, band, x_cm, y_cm, lights[] | Put a figure on stage at a depth band. | prop_id, depth_cm |
| built | `move_prop` | id, path, start, end, easing | rod_tip paths | Move a prop, or drive an articulated figure by its rods. | prop_id, keyframes |
| planned | `draw_laser` | id, path, text or map, color, start, end, sync | Draw front-laser paths, lettering or the growing basin map. | laser_id, strokes |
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
| planned | `explain_frame`, `load_figure`, `sample_joint`, `archive_scene`, `restore_archive` | | Named by stories in `stories/pending.yaml`. | |

`render_scene` takes `captions: off | track | burn` (default `track`: a toggleable mov_text caption track plus `.srt`/`.vtt` sidecars; `burn` also draws them into the picture).

`rig_light`, `move_light`, `place_prop` and `move_prop` accept `scene:` to write the step into every shot of a scene (that is how a fork is re-staged). Shot staging files under `productions/<id>/staging/` are lists of these same four verbs. Run `shadowmaster verbs` for the live list.
