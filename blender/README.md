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

## Two looks: `toon` (default, approved) and `soft` (smooth film look, experiment)
Add `--style soft` after `--` on any Blender command, or set `CARTOON_STYLE=soft`
(`make_episode_3d.py --style soft`, `STYLE=soft bash kaggle/run_all_tests.sh`).

| | toon | soft |
|---|---|---|
| Shading | 2 cel bands + highlight | Principled: soft light, AgX, screen-space GI |
| Fur | flat colour | velvet sheen + slight subsurface (warm edges) |
| Eyes | flat | glossy coat |
| Outline | ink hull | none |
| Markings | crisp edges | blended edges |
| Light | sharp sun | wide soft sun + fill + warm rim from behind |

The soft look changes only how surfaces are lit. The models are still built from separate
parts, so the joints (head on body, legs) show more without outlines. A truly smooth
film character needs one continuous sculpted mesh with skinning, and fur for the fuzzy
edge. That is a separate, bigger step. Use a different `--out` folder for each look, and
keep the toon version as the fallback.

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
