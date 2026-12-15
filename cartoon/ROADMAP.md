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

## TV-Quality Blueprint (Tanvir, 2026-12-14 00:17) — Verified Task Table
Rule: "Verified sob gulo task Neo" — [x] only with evidence below (file/test/command, checked 2026-12-14). Art-dependent gaps stay [ ].

| Task | Status | Evidence (path / command result) |
|---|---|---|
| 1.1 Lock model sheets | [x] | 14 model-sheet files: characters/profile/*/model-sheet.webp (9) + backgrounds/props/branding/subtitles/effects; puchur-ulta-bujh-locked-images.zip |
| 1.2 Clean cutouts | [x] | assets-library/characters 46 PNG, props+effects+backgrounds 46 PNG, transparent, no runtime crop |
| 1.3 Mouthless base + per-pose anchors.json | [x] | tools/make-mouthless.py -> assets-library/mouthless/ 24 PNG (arif/puchu/rasel/karim x front+5 expr) + assets-library/characters/anchors.json (mouthX/mouthY/scale/rot/handX/handY per pose); contact-sheet visually checked, anchors grid-verified (arif-front .335, puchu-front .43). Limit: PIL patch, not inpainted art |
| 1.4 Mouth A-E/X + eyes_closed | [x] | mouths/ 24 PNG + eyes/{arif,puchu,rasel,karim-chacha}-eyes-closed.png (tools/make-eyes-closed.py, contact-sheet-blink.jpg verified); CharacterRig Blink renders sprite on front pose, CSS fallback on expression poses |
| 1.5 Rasel expressions + 3-frame walk/run | [x] candidate, lock pending | Generated sheets from locked model sheets -> rembg cutouts assets-library/candidates/poses/ 21 PNG: rasel+karim 6 true expressions each (angry/laughing/shocked/confused/happy/teasing-or-worried, no FX overlay) + arif/rasel/karim 3-frame walk; mouthless+anchors updated (26 poses, anchor contact sheet verified). Limit: generator gave stride variants only — rasel/karim walk-2 = locked side pose (passing), no opposite-leg stride. Show/lock: candidates/README.md, locked refs untouched |
| 1.6 Layered BG + real audio | [x] | backgrounds 8 + fg plates 6; sfx 37 WAV = 32 SFX/ambience + 5 BGM (quirky-loop, comedy-sting, pizzicato-loop 28.8s CC0, chase 49.3s CC-BY credit in SOURCES.md, happy-ukulele-loop 29.4s CC0) |
| 2.1 Shared engine/ refactor | [x] | engine/src/{Stage,Camera,CharacterRig,Subtitle,Fx,Episode,Root,pure,types}.tsx/ts; episode = shot-list.json only |
| 2.2 CharacterRig pro-motion | [x] | jumpPhysics anticipation(.85/1.12)->arc(-4ht(1-t),1.12/.90)->landing(.82/1.15), walkCycleFrame+walkBounce, blinkActive, breathingScale 1.0-1.02, contactShadow opacity .25 blur4, transformOrigin 50% 100%, mouthless+mouthAnchor — pure.ts, 10 new unit tests pass |
| 2.3 Stage/Camera + safe margin + hand-anchor | [x] | Stage 3-layer parallax; Camera wide/medium/closeup/pan/shake + cx clamp 10-90%; CharacterRig clampSafeX 10-90%; Prop.handAnchor -> handAnchorPos (Episode PropView), tests pass |
| 2.4 Root 24fps + Subtitle safe-area | [x] | Root.tsx calculateMetadata fps default 24; Subtitle.tsx compact bottom pill karaoke |
| 3.1 Per-line TTS + silenceremove | [x] | tools/gen-audio.mjs (silenceremove x3 refs), per-line WAV manifest |
| 3.2 Rhubarb lip-sync | [x] | tools/rhubarb.py + tools/bin/rhubarb-1.14.0/; Bangla approximate (RMS fallback) |
| 3.3 mix-audio real SFX/BGM ducking -16 LUFS | [x] | tools/mix-audio.py sidechaincompress+loudnorm (11 refs), verified -16.07 LUFS yt02 / -16.03 yt03; gen-music.mjs engine/tools e nai |
| 4.1 Auto-director make-shotlist | [x] | tools/make-shotlist.py ffprobe timing + auto camera + emotion SFX |
| 4.2 Validator incl. anchors | [x] | tools/validate-shotlist.py: anchors.json entry, mouthless file, walkFrames, handAnchor index, safe-margin warn; yt03 PASS 27 shots 0 warn; yt02 PASS 26 shots 13 anchor warns (teasing/excited/etc pose anchor nai) |
| 5.1 Fast render.mjs | [x] | engine/render.mjs concurrency=50% cores, gl=angle, crf20 (hardware-accel incompatible w/ crf, noted in code) |
| 5.2 One-command + QA preview | [x] | tools/make-episode.mjs, npm run make-episode; --scale=0.5 preview |
| 5.3 Pilot yt04 benchmark vs yt03 | [x] | yt03 story re-rendered through completed engine (same audio, no new TTS): episodes/yt04-pilot/yt04-pilot-final.mp4 134.36s 960x540 (full-res 1280x720 render on InstaBox 303s, /data/cartoon/yt04-video-only.mp4); validator PASS 27 shots 0 warn; side-by-side stills compare-side-by-side-{1,2}.jpg @1.2/3/5/25/55/131s prove Rasel true laughing pose, walk cycle, Karim cameo, hand-anchored bat/ball. Limits: bat/ball anchor approximate, Rasel jump still crops at frame top (camera), mouthless patch visible in closeup, pilot is benchmark not new story |
| Unit tests | [x] | tools/tests pytest: 234 passed (231 + 3 blueprint asset tests: eyes/candidate poses/BGM count+sources) |

### Remaining exact needs
1. Tanvir lock decision on candidate poses (assets-library/candidates/) — on lock, install over expressions/ + walk frames.
2. True opposite-leg walk stride art (generator limitation, see 1.5).
3. New yt04 story + TTS voices (pilot was yt03-story benchmark), "ডিম পাড়বি" phonetic re-gen if wanted.

## Deform-rig engine (2026-12-15/16) — v16 78 plateau fix, code complete
Gemini v16 78 (rig 75, motion 77, expr 75, props 77, shadow 76, camera 82, polish 78). Root cause: cut-part seams + PIL-drawn faces/lids + fixed 3 s beat grid. Work on Tanvir's PC only (Synfig 1.5.3 at E:\Tools\SynfigStudio); no video rendered for the code-complete step (Tanvir: "video make korio na but code compleate kore deo").

| Task | Status | Evidence |
|---|---|---|
| Synfig skeleton_deformation + switch XML | [x] | synfig/deform.py, test_synfig_deform.py (real Synfig renders) |
| Deform actors in engine (`"rig": "deform"`, per actor or scene-level) | [x] | synfig/deform_actor.py, generate.py dispatch; README "Deform-rig actors" |
| All 30 motions on deform rigs | [x] | synfig/deform_motions.py, test_motion_library_complete |
| Auto-rig all 9 characters (views, expressions, move frames, eye boxes, mouth slots) | [x] | synfig/deform_autorig.py + `_cast` in assets-library/rigs/deform-rigs.json, test_every_cast_drawing_rigged |
| TV blink (half/shut/shut/half), lip-sync visemes, side/back views, walk/run/hop cycles | [x] | test_episode_scene_engine |
| Props attach/follow deform joints, mixed deform + cut-part scenes, vertical 1080x1920 | [x] | test_episode_scene_engine, test_mixed_cut_part_and_deform, test_vertical_and_every_character |
| Baked timeline + validators (`DeformTimeline`, "baked-deform-1") | [x] | whole pilot on deform rigs: 1441 frames, 0 errors, ~13 s |
| Cut-part engine unchanged | [x] | pilot v16 .sif identical to committed engine (per-frame waypoint compare) |
| Test videos | [x] | episodes/puchu-8s-test, episodes/deform-test (rendered locally, frame-checked) |
| Gemini round 1 | [~] | 81/100 solo Puchu (rig 84, motion 78, expr 80, shadow 82, polish 81); Arif file not yet scored |
| Unit tests | [x] | tools/tests pytest: 362 passed on Windows (cartoon/.venv) |

### Remaining exact needs (deform engine)
1. Tanvir lock: Puchu happy-with-tail candidate (assets-library/candidates/puchu-happy-tail-candidate.png).
2. Locked art, uncropped full-body: Arif happy/laughing/shocked, Puchu angry/confused/shocked/laughing (now fall back to front).
3. Human stride art (walk = side view + bob today); separately drawn arms for big gestures (front arms clamped ±5-6°).
4. Mouth sprites for ma, mitu, rahim-dadu, mini, bhulu (lip-sync only arif/puchu/rasel/karim-chacha).
5. Render a full episode on the deform rig (InstaBox), frame-check, Gemini score.

## RULE (2026-12-14, Tanvir): New engine only
All episodes from now use shared engine/ + tools/ only. Old code removed 2026-12-14: root src/ + gen-music/gen-audio/mix/render.mjs, ep01-ep04 + yt01 per-episode src/gen-music/gen-audio/mix/render, yt02 render.py/mix-audio.py + v3 duplicate remotion/render/mix/make-shotlist. Kept: engine/, tools/, assets-library, locked docs, episode script/shot-list/audio/final videos.
