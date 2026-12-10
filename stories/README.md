# Shadowplay: production team and user stories

User stories follow MechaHarness: one YAML stage per walk under `suites/<suite>/stages/`, each with a narrative, implementation and validation, wrapping product verbs in `environment` → `steps` → `complete` → `cleanup`. The verbs they call are drafted in `verbs.md`. Building those verbs is building the programmatic interface for producing shows.

## Production team

The cast comes from Richard's other projects: Submediant, Wiggle Token, Spiro, MechaHarness, NeoStudio, Unchartable, BiscuitBox and Socials. Each is given a shadow-puppetry hobby and a production role. NeoStudio's role-only personas (production operator, picture/sound editor, motion curator) aren't separate characters, so their duties are folded into Pete, Wiggle Mouse and Jenna.

| Persona | From | Production role | Shadow-puppetry hobby |
| --- | --- | --- | --- |
| Liz | Spiro | Director and showrunner | Spent two summers learning wayang kulit dalang technique: one puppeteer, one lamp, many voices. |
| Jack | Spiro | Executive producer | Collects antique magic lanterns and phantasmagoria slides. |
| Wiggle Mouse | Wiggle Token / Submediant | Composer and music director | Carves colored piyingxi-style figures from translucent sheet in the evenings. |
| Frank | Spiro | Lighting and laser programmer | Builds galvo laser rigs and loves weird vector art. |
| Pete | Spiro / Submediant | Technical director (render) | Builds shadow lamps out of old slide projectors and LED strips. |
| Toofer | Spiro | Continuity and shot-plan keeper | Drafts lacework patterns on graph paper with exact measurements. |
| Kenneth | Spiro | Puppet builder (apprentice) | Makes cardboard and brad-fastener shadow puppets for kids at the library. |
| Tracy | Spiro | Front-of-screen performer | Does full-body shadow dance, in the style of big projected-silhouette shows. |
| Jenna | Spiro | Lead puppeteer | Performs costumed silhouettes and studies Lotte Reiniger's cut-out films. |
| Jill McCormick | NeoStudio | Script editor and fact-checker | Performs Karagöz-style comic sketches for her station's charity night. |
| Jonah Johnson | NeoStudio | Period consultant (19th-century river life) | Grew up with magic-lantern lectures and travelling panoramas. |
| Preek | NeoStudio / Unchartable | Test audience (literal reader) | Catalogues human hand-shadow figures (ombromanie) with great seriousness. |
| Alice | Wiggle Token / Submediant | Audience member | Made paper puppets with her grandmother. |
| Bob | Wiggle Token / Submediant | Remixer | Makes silhouette stop-motion shorts on his phone. |
| Fangore | MechaHarness | Integration developer | Built a backyard shadow screen from a bedsheet and a work light. |
| Taloneth | MechaHarness | Render evaluator | Measures real puppet shadows with a ruler to check the projection math. |
| Nubble | MechaHarness | Operations | Runs the lighting board at a community theater. |
| Wayne Chung | Socials / NeoStudio | Educator (making-of) | Teaches a workshop on the optics of shadow theater. |
| Eridani Callisto Adastra Smith Morgan | NeoStudio | Future audience and preservation | Half-remembers a shadow-puppet river thing from school, decades from now. |
| Ned | NeoStudio | Creator's commentary (empty chair) | None that anyone has heard about. |

Full original profiles plus the added shadowplay backstory for each persona are in `personas.md`. Personas are writing tools for acceptance tests. The 1619 Project–style rewrite should still get real community readers; Jill's sourcing role doesn't replace them.

## Stories

| Suite | Stage | Persona | Title |
| --- | --- | --- | --- |
| plan_integrity | `010_toofer_validate_river_plan` | Toofer | Reject a production plan with a dangling reference |
| plan_integrity | `020_jill_lock_scene_needs_sources` | Jill McCormick | Refuse to lock a rewritten scene with unsourced claims |
| light_and_parallax | `010_taloneth_shadow_scale_matches_geometry` | Taloneth | Shadow scale matches lamp and prop distance |
| light_and_parallax | `020_frank_lamp_truck_parallax` | Frank | Trucking a lamp produces depth parallax |
| light_and_parallax | `030_frank_band_assignment_limits_light` | Frank | A light casts only the bands it is assigned |
| light_and_parallax | `040_taloneth_flicker_reproducible` | Taloneth | Flame flicker is reproducible from its seed |
| figures | `010_kenneth_build_jointed_figure` | Kenneth | Build a jointed figure and see its shadow |
| figures | `020_jenna_rod_drives_arm_swing` | Jenna | Moving the main rod makes the arm swing on its own |
| figures | `030_wiggle_mouse_worker_crowd_in_phase` | Wiggle Mouse | A crowd of workers steps on the beat |
| milestone_headwaters | `010_liz_render_headwaters_scene` | Liz | Render the headwaters scene from the plan |
| milestone_headwaters | `020_wiggle_mouse_litany_beats_locked` | Wiggle Mouse | Each river name, laser stroke and drum hit land together |
| milestone_headwaters | `030_preek_reads_litany_map` | Preek | A literal viewer can read the basin map |
| milestone_headwaters | `040_pete_estimate_before_render` | Pete | See an honest estimate before a long render |
| milestone_headwaters | `050_alice_watches_playback_copy` | Alice | Watch the scene in a browser |
| remix_and_teach | `010_bob_restage_with_new_lights` | Bob | Re-stage a scene with different lights without touching the original |
| remix_and_teach | `020_wayne_explain_parallax_geometry` | Wayne Chung | Generate a side-view diagram of a shot for a lesson |
| remix_and_teach | `030_eridani_rebuild_from_archive` | Eridani Callisto Adastra Smith Morgan | Rebuild a scene byte-for-byte from its archive |

## Story narratives

### Reject a production plan with a dangling reference

*Toofer, suite `plan_integrity`.* Toofer loads The River production with the static backend and runs validate_plan over everything. The full plan validates cleanly. He then loads a copy where shot s03.sh01 names a prop that no scene declares, and validate_plan refuses it, naming the shot and the missing prop.

### Refuse to lock a rewritten scene with unsourced claims

*Jill McCormick, suite `plan_integrity`.* Jill loads the production and tries to lock the rewritten levee scene. One narration line asserts a historical fact with no source attached, so lock_scene refuses and lists the line. She attaches a source and the lock succeeds.

### Shadow scale matches lamp and prop distance

*Taloneth, suite `light_and_parallax`.* Taloneth rigs one flame lamp 300 cm behind the screen and places a 20 cm test card at each depth band. He renders one frame and measures every shadow. Each scale matches L / (L - d) within 1 percent, and penumbra grows with depth.

### Trucking a lamp produces depth parallax

*Frank, suite `light_and_parallax`.* Frank rigs the key lamp and places the headwaters ridges from scene 02 at D0, D2 and D3. He trucks the lamp 60 cm to the right over two seconds and measures each ridge's shadow at start and end. The D0 ridge does not move, the D2 ridge moves 11 cm left and the D3 ridge moves 35 cm left.

### A light casts only the bands it is assigned

*Frank, suite `light_and_parallax`.* Frank rigs a dim wash that casts only D1 and a flame that casts only D2 and D3. He places one figure at D1 and one at D2, renders a frame, and measures. The D1 figure has a faint shadow from the wash and none from the flame; the D2 figure has a hard flame shadow and none from the wash.

### Flame flicker is reproducible from its seed

*Taloneth, suite `light_and_parallax`.* Taloneth renders frame 1200 of shot s02.sh01 twice with flicker seed 7 and once with seed 8. The two seed-7 frames are identical and the seed-8 frame differs.

### Build a jointed figure and see its shadow

*Kenneth, suite `figures`.* Kenneth defines a levee worker from four parts (torso, head, upper arm, forearm) with three joints and one hand rod. He places it at D1 under the key lamp and renders a frame. The figure reports three joints, and its shadow shows all four parts attached.

### Moving the main rod makes the arm swing on its own

*Jenna, suite `figures`.* Jenna moves the levee worker's main rod 40 cm to the right in half a second and then stops, without touching the hand rod. The forearm keeps swinging after the body stops and settles within two seconds, like a real rod puppet.

### A crowd of workers steps on the beat

*Wiggle Mouse, suite `figures`.* Wiggle Mouse sets the levee scene's tempo and asks for twelve workers with phase-offset haul loops. Every footfall compiles to a percussion note, and inspect_sync shows each footfall note on the same frame as its visible step.

### Render the headwaters scene from the plan

*Liz, suite `milestone_headwaters`.* Liz loads The River, validates the plan, compiles the score, and renders scene 02 to video with no manual edits. The video has the expected frame count at 24 fps and its audio matches submediant's own render sample for sample.

### Each river name, laser stroke and drum hit land together

*Wiggle Mouse, suite `milestone_headwaters`.* Wiggle Mouse aligns the tributary litany narration, then renders shot s03.sh01. inspect_sync shows that for every river name the laser stroke starts, the drum note sounds and the narration word begins within one video frame.

### A literal viewer can read the basin map

*Preek, suite `milestone_headwaters`.* Preek watches the final frame of shot s03.sh03 and asks what each line means. Every drawn tributary has its name lettered in readable size and the map has a legend, so nothing needs unstated context.

### See an honest estimate before a long render

*Pete, suite `milestone_headwaters`.* Pete asks for a render estimate of scenes 02 and 03 on his laptop profile, renders them, and then asks again. The second estimate reports both shots as cached and near-zero time, and the actual render time was within 25 percent of the first estimate.

### Watch the scene in a browser

*Alice, suite `milestone_headwaters`.* Alice opens the playback copy of the headwaters scenes in an ordinary browser. It plays with sound, and its picture matches the lossless master.

### Re-stage a scene with different lights without touching the original

*Bob, suite `remix_and_teach`.* Bob forks scene 02 into his own variant, swaps the flame key for a colored electric rig, and renders it. The original scene's plan digest and render are unchanged.

### Generate a side-view diagram of a shot for a lesson

*Wayne Chung, suite `remix_and_teach`.* Wayne asks explain_geometry for shot s02.sh01 and the foothill prop. He gets an SVG side view with the lamp, prop and screen to scale and the computed scale and shift values, which match measure_shadow on the rendered frame.

### Rebuild a scene byte-for-byte from its archive

*Eridani Callisto Adastra Smith Morgan, suite `remix_and_teach`.* Eridani archives scene 02 (plan, narration audio, score, seeds and tool versions), deletes the build, restores from the archive on a clean workspace and renders again. The video frames and audio match the original exactly.
