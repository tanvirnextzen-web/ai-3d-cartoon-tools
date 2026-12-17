# Kaggle notebook steps: run every 3D test in one session

**Experiments only.** Kaggle's terms are personal, non-commercial, and treat
server farming as abuse. Tests, speed checks and test-quality renders are fine.
Never run regular Page production renders here. Main render route = Home PC
(Windows, never-sleep) / InstaBox, Blender Eevee.

## Session facts
- Accelerator: **GPU T4 x2**. TPU cannot run Blender.
- Quota is about 30 GPU hours a week. Stop the session as soon as the run is done.
- `/kaggle/working` is wiped when the session closes. **Download `outputs_toon.zip` / `outputs_soft.zip` before stopping.**
- Internet must be ON in notebook settings. Blender and Node are downloaded with checksum checks.

## Steps
1. New notebook → Settings → Accelerator: **GPU T4 x2**, Internet: **On**.
2. Get the code. Use one of the two ways (no token in the notebook, ever):
   - **A. From GitHub** (once the branch is pushed; the repo is public):
     ```
     !git clone --depth 1 -b 3d-phase1-puchu https://github.com/tanvirnextzen-web/ai-3d-cartoon-tools.git /kaggle/temp/repo
     %cd /kaggle/temp/repo
     ```
   - **B. From a bundle** (when the push is blocked): upload `ai-3d-cartoon-tools.bundle`
     as a private Kaggle Dataset, add it to the notebook, then:
     ```
     !git clone -b 3d-phase1-puchu /kaggle/input/*/ai-3d-cartoon-tools.bundle /kaggle/temp/repo
     %cd /kaggle/temp/repo
     ```
3. Install Blender 4.5.9, Node 20, ffmpeg, xvfb and the Bangla font (about 2 min):
   ```
   !bash kaggle/setup_blender.sh
   ```
   Plan 1.1 acceptance: it prints `Blender 4.5.9`.
4. Run every test (a first full run takes roughly 30–90 min; this is a guess,
   so measure it):
   ```
   !bash kaggle/run_all_tests.sh
   ```
   In order:

   | stage | plan item | output in `/kaggle/working/out` |
   |---|---|---|
   | `gl_plain` / `gl_xvfb` | 1.2: Eevee GPU context, test frame | `test_frame.png` |
   | `puchu` | 1.3: turnaround, expression and mouth sheets | `puchu/*.png` |
   | `clip` | 1.4: 5 s walk-and-wave clip, sec/frame | `puchu_test/puchu_test.mp4`, `strip.png`, `report.md` |
   | `cast_<name>` | 2.1: one approval sheet set per character | `cast/<name>/turnaround.png`, `expressions.png`, `mouths.png` |
   | `set` | 2.2: Shimulpara stills | `set/set_sheet.png` |
   | `dialogue` | 2.3: 15 s two-character test, full pipeline + QC | `episodes/test-dialogue/yt/final.mp4`, `qc-report.md` |
   | `pilot_dry`, `pilot` | 3.1–3.4: pilot Reel at test quality (8 samples) | `episodes/pilot-3d/reel/final.mp4`, `qc-report.md`, `contact-sheet.png` |

   - A failed stage does not stop the run.
   - To re-run only some stages: `!ONLY="cast set" bash kaggle/run_all_tests.sh`.
   - To skip the pilot: `PILOT=skip`. For both pilot cuts: `PILOT=both`.
   - The episodes run on placeholder silence unless the real voice WAVs are in
     `episodes/<ep>/audio-src/`. Those WAVs are not in git; upload them as a Dataset and
     copy them there. Placeholder audio means the mouths move on estimated timing only,
     and QC reports this.
   - Kaggle has no Edge/Chrome, so sheet labels fall back to English. The video
     subtitles are burned in with libass and the Noto Bengali font, which shapes Bangla correctly.
   The default look is now **soft** (smooth film look): results go to `out_soft/` and
   `outputs_soft.zip`. For the old cel look, run `!STYLE=toon bash kaggle/run_all_tests.sh`
   (`out/`, `outputs_toon.zip`). To save quota, run a few stages first, e.g.
   `!ONLY="cast set" bash kaggle/run_all_tests.sh` for the Arif sheet and the set stills.
   **Google Colab (T4)** works the same way (`!bash kaggle/setup_blender.sh`, then
   `!bash kaggle/run_all_tests.sh`); results go under `/content/` instead of `/kaggle/working/`.
   Colab sessions are wiped too: download the zip before closing.
5. **Backup before stopping (rule 3):** download `/kaggle/working/outputs_<style>.zip` from
   the Output panel. Copy it to the Home PC. Then stop the session.

## What to send back
- `out/SUMMARY.md`: PASS/FAIL per stage, times, speed report.
- `out/ERRORS.md` and `out/logs/<stage>.log` for every FAIL. The coding agent fixes from these.
- The sheets and videos go to Tanvir for approval. PASS only means the file was made;
  look at every image and video by eye before calling anything good.
