# Daily Pro-Motion TV Cartoon Engine — Full Milestone Roadmap
Source: Tanvir, 2026-12-13 20:39 (full text preserved; file structure from ai-video-tools-main.zip, no fake line numbers)

## Verified File-by-File Change Map

| Target File / Folder | Ki Change Korte Hobe | Verified Impact |
|---|---|---|
| `cartoon/episodes/*/gen-music.mjs` | Delete / Deprecate. Code diye synth music/SFX bondho, `assets/audio/sfx/` ar `bgm/` theke real WAV load. | Robotic/cheap sound chole giye TV cartoon-er moto crisp Foley ar comedic timing. |
| `cartoon/episodes/yt02-hater-panch/v3/mix-audio.py` | Whisper slicing bad, per-line WAV, FFmpeg `silenceremove` + `loudnorm=-16`, auto-ducking `sidechaincompress`. | Silent dialogue gap (Karim Chacha missing audio) 100% bondho; dialogue crystal clear. |
| `cartoon/episodes/yt02-hater-panch/v3/make-shotlist.py` | Hardcoded timing bad, `ffprobe` per-line duration + Rhubarb Lip Sync JSON merge + auto camera framing (wide/medium/closeup). | Exact frame-accurate timing, automatic TV-style camera cut. |
| `cartoon/episodes/yt02-hater-panch/v3/remotion/src/Yt02V3.tsx` | Monolithic file bhenge `engine/` folder-e 4 reusable component: Stage.tsx, Camera.tsx, CharacterRig.tsx, Subtitle.tsx. | Notun episode-e React code na, shudhu shot-list.json dilei render. |
| `cartoon/episodes/yt02-hater-panch/v3/remotion/src/Root.tsx` | FPS 12 theke 24, dynamic `calculateMetadata` shot-list theke duration auto. | Camera pan/zoom/movement TV-standard smooth. |
| `cartoon/episodes/yt02-hater-panch/v3/render.mjs` | `--concurrency=50%`, `--gl=angle`, `--codec=h264` crf=20, `--hardware-acceleration=if-possible`. | Render 2x-4x fast, daily video 3-5 minute export. |
| `cartoon/characters/profile/*/v3/*.svg` & Locked images zip | Runtime PIL crop/remove bondho, pre-cleaned transparent PNG / Rive rig `assets/rigs/` + modular mouth/eye layers. | Rasel white box, Puchu mukher brown patch, edge glitch permanent fix. |

Status Legend: [x] Done | [~] In Progress | [ ] To Do

## Phase 1: Master Asset & Rig Library (One-Time Setup)
Goal: Runtime cutout glitch ar style clash permanent bondho.
- [x] 1.1 Lock Character & World Model Sheets — Locked images zip-e character, background, props, effects, branding locked.
- [x] 1.2 Clean Transparent Asset Extraction — rembg (BiRefNet) + manual edge cleanup, `assets/characters/`, `assets/props/`, `assets/effects/` permanent PNG (no runtime cropping).
- [~] 1.3 (arif/puchu 6 real poses + blink; rasel/karim FX-overlay only, true expression sheet baki) Expression & Pose Pack per Character — main character (arif, puchu, rasel, karim-chacha) 6 locked expression (idle, happy, angry, shocked, confused, laughing) + 2 eye state (open, blink).
- [x] 1.4 Modular Mouth Pack (Lip-Sync Ready) — 6 phoneme mouth PNG (A, B, C, D, E, X) + exact (x,y) anchor JSON.
- [~] 1.5 (6 fg plates; counter transparent cutout fail, alpha bottom-strip) Layered Backgrounds (Depth) — shimulpara sheet theke cha dokan, rasta, uthan Background + Foreground (counter, gach, railing) alada PNG.
- [x] 1.6 (34 WAV: 32 SFX/ambience + 2 BGM; BGM target 4, ekhon 2) Real SFX & BGM Library — 30+ real cartoon SFX (boing, whoosh, pop, gasp, record_scratch, tea_pour, footsteps) + 4 quirky BGM WAV `assets/audio/`.

## Phase 2: Shared Remotion Pro-Motion Engine
Goal: Yt02V3.tsx refactor kore TV-grade reusable animation engine.
- [x] 2.1 Create Shared `engine/` Folder — duplicate episode code (ep01, ep02, yt01) archive, single engine codebase.
- [x] 2.2 Build `Stage.tsx` (3-Layer Depth) — Background -> Character/Prop -> Foreground z-index + parallax pan.
- [x] 2.3 Build `CharacterRig.tsx` (Pro Motion) — spring squash & stretch on talk/jump/walk; auto eye-blink 3-4s; contact ground shadow ellipse soft blur; Rhubarb phoneme JSON mouth sprite swap.
- [x] 2.4 Build `Camera.tsx` (TV Framing) — wide, medium, closeup, pan, shake presets (character scale na, camera zoom).
- [x] 2.5 Build `Subtitle.tsx` (Safe Area) — bottom safe-margin compact Bangla karaoke, chhoto character-er mukh dhakbe na.
- [x] 2.6 Upgrade `Root.tsx` to 24 FPS — calculateMetadata shot-list theke auto duration.

## Phase 3: Automated Audio & Lip-Sync Pipeline
Goal: Zero silent gap, exact timing, TV-style sound mix.
- [x] 3.1 (tools/gen-audio.mjs; AI Studio WAV interface + placeholder flag) Per-Line TTS Script (`gen-audio.mjs`) — protita dialogue alada WAV (001_arif.wav, 002_puchu.wav).
- [x] 3.2 (silenceremove in gen-audio) Auto Silence Trim — FFmpeg silenceremove, 0.25s snappy gap.
- [x] 3.3 (Rhubarb 1.14.0 tools/bin + tools/rhubarb.py RMS fallback; Bangla shapes approximate, ~28s/line) Integrate Rhubarb Lip Sync CLI — `rhubarb -f json` frame-accurate mouth shape JSON.
- [x] 3.4 (tools/mix-audio.py sidechain + loudnorm -16 verified -16.07 LUFS) Upgrade `mix-audio.py` — dialogue + event-triggered real SFX + auto-ducked BGM (sidechaincompress) + -16 LUFS loudnorm master WAV.

## Phase 4: Auto-Director Shotlist Generator
Goal: Shudhu script.json dilei pura animation timeline auto-build.
- [x] 4.1 (tools/make-shotlist.py auto-director) Upgrade `make-shotlist.py` — ffprobe exact duration timeline; auto camera rules: scene start wide 1.5s, dialogue medium, punchline/angry closeup+shake; automatic SFX tag injection (emotion shocked -> gasp.wav + sweat drop).
- [x] 4.2 (tools/validate-shotlist.py) Schema Validation — SHOT-LIST-SCHEMA.md onujayi JSON validator, render-er age missing asset/wrong emotion catch.

## Phase 5: Super-Fast Render & Daily Production Workflow
Goal: Protidin 30-45 minute-e full TV-quality episode publish.
- [x] 5.1 (concurrency 50%, gl=angle, crf20; benchmark tools/benchmark.mjs) Optimize `render.mjs` — multi-core concurrency, Chromium ANGLE GPU, fast H.264 preset.
- [x] 5.2 (tools/make-episode.mjs, npm run make-episode) One-Command CLI (`npm run make-episode -- yt03`) — gen-audio -> rhubarb -> make-shotlist -> mix-audio -> remotion render -> thumbnail.
- [x] 5.3 (preview scale 0.5) QA Preview Mode — final 1080p age `--scale=0.5` 30-second draft preview.
- [~] 5.4 (yt02 benchmark done: 12s preview 204.9s wall; yt03 pilot story baki — code ready) Pilot Episode Test (`yt03`) — notun engine-e 2-minute funny episode, yt02 sathe side-by-side quality & render-time benchmark.

Next suggested: Phase 1 & 2 theke shuru; Yt02V3.tsx + make-shotlist.py exact code-e verified refactor.
