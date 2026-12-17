# 3D Cartoon Plan — পুচুর উল্টা বুঝ

Cloned 2026-12-17 from the 2D pipeline (tanvirnextzen-web/ai-video-tools, commit 5bdd8cb).
Tanvir gives instruction + approval only; IKri does the work. Cartoon posting stays PAUSED until Tanvir says otherwise.

## Goal
Same series, same locked cast (আরিফ, পুচু, রহিম দাদু, মিতু, মা, রাসেল, করিম চাচা, ভুলু, মিনি),
same format (FB Reel 50–55s vertical, YouTube landscape), but real 3D characters and movement.

## Pipeline
1. **Character model + rig (the real work):** Blender Python procedural stylized models,
   one character at a time, shown to Tanvir for approval before locking. Rig + shape-key
   expressions + mouth shapes for lip-sync.
2. **Animation:** script/timeline driven like the 2D tool (per-line Bangla TTS, timeline
   from real audio durations), poses keyframed in code.
3. **Render:** Blender Eevee (cartoon look, fast). Main render on Home PC / InstaBox CPU.
   Kaggle GPU only for personal ML/render experiments — Kaggle terms are personal
   non-commercial and treat server farming as abuse, so no regular Page production there.
   TPU does not run Blender; Kaggle GPU session is 2x T4, ~30 h/week quota.
4. **Finish:** Remotion/FFmpeg composite, karaoke Bangla subtitles, SFX/music, loudness,
   frame check vs shot list before showing Tanvir.

## Backup rule (fixed)
Kaggle is never the only copy. Every session ends with outputs pushed/downloaded:
1. GitHub (this repo) — code + .blend models
2. IKri computer + Home PC/InstaBox — render outputs
3. Kaggle /kaggle/working — temporary only, wiped when the session closes

## First steps (after 17 Dec exam)
- [ ] Puchu simple 3D model test + 5s clip, Tanvir approval on look
- [ ] Arif model, same approval loop
- [ ] Eevee render speed test on InstaBox/Home PC, seconds-per-frame measured
- [ ] One 50s pilot episode, frame-checked, Gemini feedback, iterate
