# Kaggle notebook steps — 3D Puchu experiments

**Experiments only.** Kaggle's terms are personal, non-commercial, and treat
server farming as abuse. Never run regular Page production renders here. Main
render route = Home PC (Windows, never-sleep) / InstaBox, Blender Eevee.

## Session facts
- Accelerator: **GPU T4 x2**. TPU cannot run Blender.
- Quota is about 30 GPU hours a week. Stop the session as soon as the run is done.
- `/kaggle/working` is temporary: it is wiped when the session closes, apart from
  what you explicitly save as notebook output. **Never leave the only copy here.**
- Internet must be ON in notebook settings, for the Blender download and git.

## Steps
1. New notebook → Settings → Accelerator: GPU T4 x2, Internet: On.
2. Get the code (public repo, no token needed to read):
   ```
   !git clone --depth 1 -b main https://github.com/tanvirnextzen-web/ai-3d-cartoon-tools.git /kaggle/temp/repo
   %cd /kaggle/temp/repo
   ```
   (For an experiment branch, use `-b <branch>`.)
3. Install Blender (about 1–2 min) and check it:
   ```
   !bash kaggle/setup_blender.sh
   !blender --version          # acceptance test for plan step 1.1
   ```
4. One test frame (plan 1.2). Try plain background first. If Eevee cannot
   create a GPU context, use the xvfb line instead:
   ```
   !blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/common.py -- --out /kaggle/working/test_frame.png
   !xvfb-run -a -s "-screen 0 1280x1280x24" blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/common.py -- --out /kaggle/working/test_frame.png
   ```
5. Puchu approval stills (plan 1.3) and the 5 s clip with speed report (plan 1.4):
   ```
   !blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/puchu_model.py -- --out /kaggle/working/puchu
   !blender -b --factory-startup --offline-mode --python-exit-code 1 -P blender/render_test.py -- --out /kaggle/working/puchu_test
   ```
   Kaggle has no Edge/Chrome, so the review sheets fall back to English-only labels.
6. **Before stopping, back up (rule 3):**
   ```
   !cd /kaggle/working && zip -qr outputs.zip puchu puchu_test test_frame.png
   ```
   Download `outputs.zip` from the Output panel to the IKri computer, then copy it
   to the Home PC. Push any code changes to GitHub from your own machine. Never
   put a GitHub token in a Kaggle notebook: the repo is public.
7. Stop the session.

## What to report back
- `blender --version` output (verified or failed).
- Whether Eevee rendered without xvfb, with xvfb, or not at all. If not at all,
  give the error lines.
- `puchu_test/report.md` (seconds per frame), compared with the Home PC numbers.
