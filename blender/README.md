# blender/ — 3D পুচুর উল্টা বুঝ

Blender 4.5 LTS (tested on 4.5.9), Eevee, run headless. No network, no telemetry.
**Renders run on the Home PC or InstaBox. The coding laptop is code-only.**

| File | What it does |
|---|---|
| `common.py` | Scene setup: Eevee 720x1280 @ 24 fps, toon materials with ink outline, sun + fill, ground, contact shadow, mesh helpers, frame renderer |
| `puchu_model.py` | Procedural Puchu: model, rig, expressions, mouth shapes. Run it to get approval stills |
| `sheets.py` | Labelled review sheets. Bangla labels go through headless Edge/Chrome; English-only ffmpeg fallback |
| `../kaggle/run_all_tests.sh` | Kaggle: runs every test below in one session; writes SUMMARY.md, ERRORS.md and outputs_<style>.zip. `STYLE=soft` renders the smooth look |
| `render_test.py` | 5 s test clip (walk-in with real travel → turn → look → happy wave), MP4, frame strip and seconds-per-frame report |
| `rigkit.py` | Shared rig and face kit for the cast: armature builder, eyes and lids, brows, mouth shapes, drivers |
| `cast/` | Cast registry (`cast.build(name)`), specs for all 8 other characters, `humanoid.py` (people), `critter.py` (Bhulu, Mini) |
| `cast_sheet.py` | Turnaround, expression and mouth approval sheets for one character or for all |
| `sets/shimulpara.py` | Shimulpara village set: yard house (uthan), pond (pukur), tea stall (chadokan), path (rasta), plus 6 approval stills |
| `animate.py` | Timeline JSON → keyed scene: walks with real ground travel, gestures, faces, lip-sync, eye look, camera cuts and push-ins, hit-stop. Schema: `pipeline/TIMELINE.md` |
| `render_episode.py` | Renders one cut from its timeline: resumable frames, ETA log, `video_only.mp4`, per-frame mouth-on-screen data for QC |

## Commands (from the repo root)
```
B=blender   # or the full path to blender.exe
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/common.py      -- --out renders/common_test.png
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/puchu_model.py -- --out renders/puchu
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/render_test.py -- --out renders/puchu_test
# Phase 2: approval sheets for each character (--who arif | ... | all) and set stills
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/cast_sheet.py -- --who all --out renders/cast
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/sets/shimulpara.py -- --out renders/set
# Phase 2.3 / 3: whole episodes go through the pipeline (calls Blender itself)
python pipeline/make_episode_3d.py episodes/test-dialogue --cuts yt --blender "$B"
python pipeline/make_episode_3d.py episodes/pilot-3d --blender "$B"
```
Render one cut by hand, from a timeline the pipeline already built:
```
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/render_episode.py -- \
   --timeline episodes/pilot-3d/build/v001/reel/timeline.json --aspect vertical \
   --out episodes/pilot-3d/build/v001/reel/render --samples 16 --qc-tracks
```
Order on the server: run `render_test.py` first, then check that sec/frame is acceptable.
Next run the cast sheets and set stills and send them to Tanvir. Only then do the episodes.
`render_test.py` options: `--samples 16`, `--percent 50` (quick speed probe),
`--frames 1-24`, `--save-blend renders/puchu_test.blend`, `--no-video`.
Frames are resumable: re-running skips frames that already exist. Delete
`frames/` to force a full re-render.

Outputs go to `renders/`, which is gitignored. PNG and MP4 are never committed.

## Hand-made models (smooth film look): IKri models in Blender
The rules are in [MODEL-SPEC.md](MODEL-SPEC.md). Once `assets3d/<id>/<id>.blend` exists, that
model replaces the procedural one everywhere (sheets, clip, episodes); nothing else changes.
```
$B -b ... -P blender/make_model_template.py -- --who arif   # start file with joint markers
$B -b ... -P blender/validate_model.py      -- --who arif   # PASS/FAIL list for the model
$B -b ... -P blender/cast_sheet.py          -- --who arif --out renders/cast_v2
```
`cast/imported.py` does the following:
- builds our armature from the markers (same bone names and axes, so animate.py is unchanged);
- skins the meshes, using bone heat or the artist's own vertex groups;
- drives the face shape keys from the rig controls;
- rotates the eyeballs for looking.

## Speed presets (`--quality` / `CARTOON_QUALITY`)
Add `--quality draft|normal|final` after `--` on any Blender command, or set
`CARTOON_QUALITY` (e.g. `!CARTOON_QUALITY=draft bash kaggle/run_all_tests.sh`).

| preset | samples | resolution | soft ray tracing / GI | soft shadows | use for |
|---|---|---|---|---|---|
| draft | at most 6 | at most 50% | half / quarter res | 1 ray, half-size maps | speed probes, blocking |
| normal (default) | as asked (16) | as asked | half res, denoised | 2 rays | episodes |
| final | at least 32 | as asked | full res | 3 rays | approval sheets, thumbnails |

Frame sequences (clip test, episodes) now render each run of consecutive frames as one
animation job instead of one still render per frame, which avoids restarting the render
engine every frame. Still resumable: finished PNGs are kept and skipped on the next run.
Reports (`render_report.json`, `report.json`) record the real samples, resolution,
preset and style. Speed gains are not measured yet: compare sec/frame on the next run.

Ground cover (grass, flowers, pebbles) follows the preset too: draft builds 35% of it,
normal/final 100%. `CARTOON_DENSITY=0.5` overrides. Episode reports and
`set/set_stats.txt` record the polygon count (budget guard, UPGRADE-SOFT P6: a 50 s
episode should render in about 15 minutes). A frame PNG cut off by a killed run is
detected (no PNG end marker) and rendered again on resume.

## Time of day: `"mood"` in the episode script
`"mood": "day"` (default), `"golden"` (late afternoon) or `"evening"` at the top level of
`episodes/<ep>/script.json`. It sets the sky, the sun/rim tint and strength, and turns on
the fireflies (evening only; in day scenes they stay hidden). The set stills also render
the courtyard at golden hour and in the evening (`set_hero_sheet.png`).

## Puchu builds: `chibi` (default) and `anatomy` (draft, UPGRADE-SOFT P7)
`--puchu anatomy` after `--`, or `CARTOON_PUCHU=anatomy` (episodes: set it before
`make_episode_3d.py`). Anatomy: longer body with back curve and belly tuck, a neck,
longer striped legs with elbow/knee/wrist and toe beans, the same face slightly smaller
(84%) on the neck, ears 25% bigger, a longer curved tail with five stripe rings. Same
bones and controls, so walks, lip-sync and expressions work unchanged; height, hip
height and gait come from `puchu_model.rig_meta()`. `kaggle/run_all_tests.sh` renders it
as stage `anatomy` (`out/puchu_anatomy/`, `out/puchu_anatomy_test/`). Chibi stays the
default until Tanvir approves the anatomy sheet.

## Two looks: `soft` (default since 2026-12-17) and `toon` (option)
Tanvir approved `soft` as the default for new work (UPGRADE-SOFT.md). Add `--style toon`
after `--` on any Blender command, or set `CARTOON_STYLE=toon`
(`make_episode_3d.py --style toon`, `STYLE=toon bash kaggle/run_all_tests.sh`) for the old look.

| | soft | toon |
|---|---|---|
| Shading | Principled: soft light, AgX Punchy, screen-space GI | 2 cel bands + highlight |
| Fur | velvet sheen, slight subsurface, fuzz bump, patchy colour, +20% saturation | flat colour |
| Hair / cloth | strand bands / weave bump | flat colour |
| Eyes, nose | glossy coat | flat |
| Outline | none | ink hull |
| Light | warm wide sun + cool fill + warm rim | sharp sun + fill |
| Sky, depth | sky gradient, mist-pass fog on distant scenery | flat sky |
| Grade | warm highlights, teal shadows (compositor) | none |
| Set | textured grass, dirt, wood grain, tin, bamboo, stone; faint sun shafts | flat colours |

Geometry upgrades from UPGRADE-SOFT.md apply to both looks:
- **Arif** (`'detail': True` in `cast/specs.py`; outfit stays as on the locked sheet):
  bigger head and eyes, chubby cheeks, curly clump hair with a warm highlight, ribbed collar,
  real short sleeves and shorts legs with hems, pocket seams, cloth folds, hands with
  fingers, sneakers with sole, toe cap and laces, thicker limbs, nose bridge, inner ears.
  Other humans get the same by adding `'detail': True` once Tanvir approves Arif.
- **Puchu**: flatter cheek tufts (no bump in profile). Soft only: deeper orange, bigger
  muzzle, glossy pink nose, thinner and lighter whiskers.
- **Set**: lumpy many-clump trees, bushes with flowers, grass tufts, flowers, pebbles and
  dry leaves, clay pots, a distant tree line.
- **Sheets** frame the character bigger; **animation** adds idle head drift and a chin lift
  on open vowels while talking.

Fallback for everything before this upgrade: git tag `cast-v0` (Puchu also `puchu-v1`).
The models are still built from separate parts, not one sculpted mesh; hand-made models
(MODEL-SPEC.md) are the route to a fully continuous film character.

## Puchu rig controls (custom properties on the `Puchu` armature, keyframe these)
- `happy`, `sad`, `scared`, `surprised`: 0..1 (face shape keys, eyelids, ears)
- `blink`: 0..1
- `mouth_A` … `mouth_H`: Rhubarb lip-sync shapes. X (rest) = all zero.
- `look_x`, `look_z`: −1..1 eye direction

Bones: `root, body, head, ear_L/R, eyeS_L/R` (constant depth scale, don't key), `eye_L/R, lid_L/R, lidlo_L/R, tail_1..4, leg_FL/FR/BL/BR, shin_*`.
Every bone's local X = world X at rest, so `rotation_euler.x` is a side-view
pitch (+ = leg swings backwards). See `render_test.animate()` for the conventions.
All drivers are simple expressions, so they work headless without Python auto-run.

## Status (2026-12-17)
Verified means a render was checked by eye. Everything else is code only: py_compile passed,
plus pure-Python smoke tests of the timeline and subtitles.
- 1.2 common.py: **verified.** Test frame rendered on the laptop, before the code-only rule.
- 1.3 puchu_model.py: second pass **rendered on Kaggle** (2026-12-17, commit 527b393, tag
  `puchu-v1`): cute, reads as Puchu; this is the fallback version. Third pass **coded, not rendered**:
  - blink no longer puffy: lower lid rises to meet the upper lid, with a dark lash line on the seam;
    no shine on the lids;
  - eyes flattened front-to-back (eyeS bones, depth 0.70) so they no longer stick out in side view;
  - wider ground (no horizon step in back and 3/4 views).
- 1.4 render_test.py: **rendered on Kaggle**, but on the CPU (llvmpipe, about 25 s/frame), not the T4.
  Fixes are **coded, not rendered**: the camera starts wider and trucks with Puchu (he's in frame
  from frame 1), then pushes in at the turn. The wave paw now rises beside the cheek instead of
  stopping at the chest. The Kaggle setup now installs NVIDIA EGL, and the test script reports
  which renderer it used.
- 1.1 kaggle/setup_blender.sh (+ Node, Bangla font) and kaggle/run_all_tests.sh: **coded, not run on Kaggle.**
- 2.1 cast (rigkit, cast/, cast_sheet.py): **coded, never rendered.** Every character is a draft
  until Tanvir approves its sheet.
- 2.2 sets/shimulpara.py: **coded, never rendered.**
- 2.3 animate.py: **coded, never run in Blender.** Test: `episodes/test-dialogue`.
- 3.1–3.3 pipeline/ + render_episode.py: timeline and subtitle steps **smoke-tested without
  audio**. Render, mix, mux and QC have **not run.**
- 3.4 pilot: script written (`episodes/pilot-3d`). No audio and no render yet.

The first server run will likely hit bugs, since Blender has never executed any of this code.
Send the error text back and it will be fixed here.
