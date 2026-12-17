# AGENT PLAN — ai-3d-cartoon-tools (3D পুচুর উল্টা বুঝ)

Give this file to any coding agent. It is the full task list for this repo.
Owner: Tanvir Ahmmed (instruction + approval only). IKri coordinates, reviews, renders, reports.

## 0. Context
- Repo: https://github.com/tanvirnextzen-web/ai-3d-cartoon-tools (PUBLIC — never commit
  secrets, tokens, passwords, customer data, or private assets)
- Cloned 2026-12-17 from tanvirnextzen-web/ai-video-tools (2D pipeline, commit 5bdd8cb).
  The 2D code in `cartoon/` is reference/reuse material, not to be broken.
- Series: পুচুর উল্টা বুঝ, শিমুলপাড়া village, Puchu the orange cat literally misunderstands
  Bangla idioms. Comedy first, everything in Bangladeshi Bangla inside videos.
- Locked cast (do not redesign): আরিফ, পুচু, রহিম দাদু, মিতু, মা, রাসেল, করিম চাচা, ভুলু,
  মিনি (chubby white rabbit, surprise only). Puchu: orange tabby, white chest, green eyes.
  Model sheets under `cartoon/characters/` are the identity reference.
- Format: Facebook Reel 50–55s vertical 720x1280, cold open; YouTube landscape 1280x720
  longer cut. 24fps. No A/B vote endings. Karaoke Bangla subtitles, compact, bottom safe area.
- Cartoon POSTING IS PAUSED. Build and test only; never publish/schedule anything.

## 1. Hard rules
1. No secrets in repo or code. No telemetry/tracking/phone-home in any code.
2. Kaggle is experiment-only: its terms are personal non-commercial and treat server
   farming as abuse. No regular Page production renders on Kaggle. TPU cannot run Blender;
   Kaggle GPU session = 2x T4, ~30 h/week quota, session wipes on close.
3. Backup rule: Kaggle `/kaggle/working` is temporary. Every session ends with outputs
   downloaded and code/models pushed to GitHub. Never leave the only copy on Kaggle.
4. Main render route: Home PC (Windows, never-sleep) / InstaBox CPU, Blender Eevee.
5. Show every new character model to Tanvir and get approval before locking it.
   Change only what he names; keep the best version as fallback, never overwrite it
   to test a bolder change.
6. Step by step, verify each step. Report verified / failed / unverifiable plainly.
   Never claim a render or test passed without the output file/frame check to prove it.
7. Git: small commits, clear messages, push to `main` only working code; experiments on
   a branch. Pull before push (Tanvir and IKri also push here).

## 2. Target architecture
```
blender/
  common.py          # scene setup, materials, camera, lights, Eevee settings
  puchu_model.py     # procedural Puchu: mesh, rig, shape keys, mouth shapes
  arif_model.py      # same for Arif (after Puchu approval)
  cast/              # one module per remaining character
  animate.py         # timeline JSON -> keyframes, lip-sync, camera, walk cycles
  render_test.py     # 5s test render + seconds-per-frame report
  render_episode.py  # shot-by-shot episode render, resumable
kaggle/
  setup_blender.sh   # headless Blender install for a Kaggle session
  notebook_notes.md  # exact notebook steps, GPU choice, output download
pipeline/
  timeline schema    # reuse 2D tool timeline/TTS/subtitle code from cartoon/
episodes/
  pilot-3d/          # script, timeline, frames, final mp4 (mp4 gitignored)
```
Reuse from 2D tool: per-line Bangla TTS, timeline from real audio durations,
karaoke subtitles (Whisper timings + known script), FFmpeg mix/loudness (-16 LUFS),
frame-check QC. Voices: Puchu=Zephyr, Arif=Puck, Ma=Sulafat (Google AI Studio TTS).

## 3. Tasks in order (each with acceptance test)
### Phase 1 — Puchu test (first)
- [ ] 1.1 `kaggle/setup_blender.sh`: installs Blender headless on Kaggle, prints version.
      Accept: `blender --version` runs in a fresh Kaggle GPU session.
- [ ] 1.2 `blender/common.py`: empty scene, Eevee, 720x1280, camera, sun+fill light,
      ground with contact shadow. Accept: one test frame PNG renders.
- [ ] 1.3 `blender/puchu_model.py`: procedural Puchu matching locked sheet (orange tabby,
      white chest, green eyes, stripes), rig: root/head/ears/tail/legs, shape keys:
      happy, sad, scared, surprised; mouth shapes for lip-sync.
      Accept: front/side/back stills + expression sheet PNGs for Tanvir approval.
- [ ] 1.4 `blender/render_test.py`: 5s clip — Puchu walks in (real travel, no
      walk-in-place), looks at camera, happy wave, tail move. MP4 + frame strip +
      seconds-per-frame report. Accept: Tanvir sees clip, look approved or fix list given.

### Phase 2 — Cast + animation system
- [ ] 2.1 Arif model+rig+expressions, same approval loop. Then Rahim Dadu, Mitu, Ma,
      Rasel, Karim Chacha, Bhulu, Mini — one at a time, approval before lock.
- [ ] 2.2 Shimulpara background set: village path, house, pond, tea stall (low-poly,
      reusable). Accept: 3 angle stills approved.
- [ ] 2.3 `blender/animate.py`: reads timeline JSON (line, speaker, start, duration,
      emotion, action), keyframes poses, mouth shapes from audio envelope, camera cuts/
      zooms, walk cycles with ground travel. Accept: 15s two-character dialogue test,
      mouth anchored on speaking face in every frame.

### Phase 3 — Episode pipeline
- [ ] 3.1 Wire 2D timeline/TTS/subtitle code to 3D animate+render; one command builds
      an episode from script. Accept: pilot script -> final MP4 without manual steps.
- [ ] 3.2 `render_episode.py`: shot list, resumable, Home PC/InstaBox CPU Eevee,
      progress + ETA log. Accept: 50s pilot renders end to end, time measured.
- [ ] 3.3 QC: frame extract vs shot list, identity/expression/shadow/subtitle checks,
      muted pass (what is each character doing), Gemini feedback, fix loop keeping
      best version as fallback. Accept: pilot passes QC checklist, defects named plainly.
- [ ] 3.4 Pilot episode 50–55s vertical + landscape cut + thumbnail. Tanvir approval.
      Posting still paused — deliver file only.

### Phase 4 — Speed + quality (ongoing)
- [ ] Render speed: Eevee settings, sample count, resolution scaling; report sec/frame.
- [ ] Acting: anticipation, squash/stretch, smear frames, hit-stop on punchlines.
- [ ] IMPROVEMENTS.md updated after every episode/test with lessons.

## 4. Working agreement
- Tanvir: instruction + approval (MCQ/tap options, minimal typing).
- Coding agent (whoever runs this): code in this repo, small verified steps, push,
  report what was verified with file/frame evidence.
- IKri: Kaggle/Home PC/InstaBox runs, backup, QC, Gemini feedback, progress reports.
- Exam/blackout periods: no heavy runs when Tanvir says pause; stop means stop.
