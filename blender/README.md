# blender/ — 3D পুচুর উল্টা বুঝ (Phase 1: Puchu test)

Blender 4.5 LTS (tested on 4.5.9), Eevee, run headless. No network, no telemetry.
**Renders run on the Home PC or InstaBox. The coding laptop is code-only.**

| File | What it does |
|---|---|
| `common.py` | Scene setup: Eevee 720x1280 @ 24 fps, toon materials with ink outline, sun + fill, ground, contact shadow, mesh helpers, frame renderer |
| `puchu_model.py` | Procedural Puchu: model, rig, expressions, mouth shapes. Run it to get approval stills |
| `sheets.py` | Labelled review sheets. Bangla labels go through headless Edge/Chrome; English-only ffmpeg fallback |
| `render_test.py` | 5 s test clip (walk-in with real travel → turn → look → happy wave), MP4, frame strip and seconds-per-frame report |

## Commands (from the repo root)
```
B=blender   # or the full path to blender.exe
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/common.py      -- --out renders/common_test.png
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/puchu_model.py -- --out renders/puchu
$B -b --factory-startup --offline-mode --python-exit-code 1 -P blender/render_test.py -- --out renders/puchu_test
```
`render_test.py` options: `--samples 16`, `--percent 50` (quick speed probe),
`--frames 1-24`, `--save-blend renders/puchu_test.blend`, `--no-video`.
Frames are resumable: re-running skips frames that already exist. Delete
`frames/` to force a full re-render.

Outputs go to `renders/`, which is gitignored. PNG and MP4 are never committed.

## Puchu rig controls (custom properties on the `Puchu` armature, keyframe these)
- `happy`, `sad`, `scared`, `surprised`: 0..1 (face shape keys, eyelids, ears)
- `blink`: 0..1
- `mouth_A` … `mouth_H`: Rhubarb lip-sync shapes. X (rest) = all zero.
- `look_x`, `look_z`: −1..1 eye direction

Bones: `root, body, head, ear_L/R, eye_L/R, lid_L/R, tail_1..4, leg_FL/FR/BL/BR, shin_*`.
Every bone's local X = world X at rest, so `rotation_euler.x` is a side-view
pitch (+ = leg swings backwards). See `render_test.animate()` for the conventions.
All drivers are simple expressions, so they work headless without Python auto-run.

## Status (2026-12-17)
- 1.2 common.py: **verified.** Test frame rendered (laptop, before the code-only rule).
- 1.3 puchu_model.py: model, rig, expressions and visemes **verified rendering** in a first
  pass. A second pass (stripes, chin, happy eyes, bigger mouths, shorter whiskers,
  eye protrusion, Bangla sheets) is **coded but not yet rendered.**
- 1.4 render_test.py: **coded, not yet rendered.**
- 1.1 kaggle/setup_blender.sh: **coded, not yet run on Kaggle.**
