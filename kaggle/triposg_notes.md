# AI image-to-3D route (TripoSG -> Blender), Colab / Kaggle T4

Experiment only (plan rule 2). Nothing here was run on the coding laptop. Every model is a
DRAFT until Tanvir approves it.

## What you need
- One picture of the character: full body, front view, neutral A-pose, plain white
  background, whole character inside the frame (Gemini "Prompt 2" picture). It must match
  the locked model sheet; Tanvir checks it first.
- A GPU session (T4, 16 GB). TripoSG needs about 8 GB for the shape.

## Licences (checked 2026-12-19)
- TripoSG code: MIT (LICENSE first line `# MIT License`). Before each new use, read the
  LICENSE in the repo again and write the commit hash you used in the report.
- BRIA RMBG-1.4 (TripoSG's background remover) is NON-commercial: we never use it.
  `prep_rgba.py` makes the transparent background ourselves, and
  `patch_triposg_no_rmbg.py` stops TripoSG from downloading or loading RMBG.

## Steps (one notebook cell per block)
Faster repeat sessions: set `CARTOON_CACHE` first (kaggle/colab_fast_setup.md).
```bash
# 0. our repo (code only) + Blender
git clone https://github.com/tanvirnextzen-web/ai-3d-cartoon-tools.git /content/cartoon
bash /content/cartoon/kaggle/setup_blender.sh

# 1. TripoSG: clone, licence check, packages, weights, RMBG off (prints the commit hash)
bash /content/cartoon/kaggle/setup_triposg.sh

# 2. picture -> transparent background (upload front.png to /content first)
python /content/cartoon/kaggle/prep_rgba.py /content/front.png /content/front_rgba.png

# 3. shape (geometry only, no colours)
cd /content/TripoSG && python -m scripts.inference_triposg \
    --image-input /content/front_rgba.png --output-path /content/arif_triposg.glb --seed 42

# 4. into our pipeline: stand up, clean, colours, eyes/lids/brows+mouth, markers
cd /content/cartoon && blender -b --factory-startup --offline-mode --python-exit-code 1 \
    -P blender/import_ai_mesh.py -- --who arif --mesh /content/arif_triposg.glb \
    --image /content/front_rgba.png

# 5. check, then approval sheets
blender -b --factory-startup --offline-mode --python-exit-code 1 \
    -P blender/validate_model.py -- --who arif
blender -b --factory-startup --offline-mode --python-exit-code 1 \
    -P blender/cast_sheet.py -- --who arif --out renders/cast_ai
```

Always give `--image` (the same picture TripoSG got): colours then follow the picture,
snapped to the locked palette, and the eyes and mouth go where the picture has them.

## Tuning (step 4 again, a few seconds each)
Read `assets3d/arif/import_report.md` and the sheets, then:
- facing the wrong way: `--yaw 0|90|180|270` (the report says what auto chose);
- eyes too high/low or too big: `--eye-dz 0.01` (metres, + is up), `--eye-scale 1.1`;
- eyes too deep or sticking out: `--eye-inset 0.3` (less deep) or `0.6` (deeper);
- mouth too high/low: `--mouth-dz -0.005`;
- surface too rough or too soft: `--faces 80000`, or `--retopo quadriflow`;
- markers reported outside the mesh: open `arif.blend` and move them inside by hand.

## Backup and privacy (plan rule 3)
- Download `assets3d/arif/` (arif.blend, import_report.md), the .glb, the pictures and
  the sheets before the session ends. Back them up on the Home PC.
- Never commit them: `assets3d/` is gitignored and the repo is public.
- The previous `arif.blend` is kept as `arif_prev.blend` on every run. Keep an approved
  model as `arif_v1_approved.blend` and never overwrite it.
