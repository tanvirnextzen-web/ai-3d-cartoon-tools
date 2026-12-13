# Cartoon pipeline — daily improvement log
Rule (Tanvir, 2026-12-13): improve the video-making code a little every day, make it more dynamic/reusable. One small verified improvement per day during episode prep; log it here; never break the day's episode for a refactor.

## Backlog (pick top feasible each day)
1. Shared character/action library: extract Arif/Puchu/Mini/Ma rigs + walk/run/jump/laugh/surprise actions into reusable module with props (position, facing, emotion, mouth).
2. Side-profile walk cycle (3/4 view) so travel reads better than front-facing.
3. Head-only dip/bend rig (neck pivot) — Ep1 flaw.
4. Elbow/knee bends for arms/legs; pointing, carrying, holding props.
5. Scene library: pond bank, courtyard done; add tea stall (banyan), school field, haat, river ghat, mango grove; day/sunset/night/rain variants.
6. Remaining cast rigs: Rahim Dadu, Mitu, Rasel, Karim Chacha, Bhulu.
7. Camera: pan following character, punch zoom, shake on splash/fall.
8. Particles: splash droplets, dust puffs on landing, leaves, rain.
9. Expression set: angry, cry-laugh, dizzy stars, heart eyes, sweat drop, question mark pop.
10. Faster render: cache static background layers, reduce overdraw; measure before/after.
11. Script-to-scene config: episode defined in JSON (lines, staging, actions) so new episodes need less new code.
12. Audio: more SFX synth presets (boing, slide whistle, drum sting), music variation per mood.

## Log
- 2026-12-13: Ep2 — real-travel walk tracks (no walking-in-place), Ma rig + courtyard scene added, ear-to-belly/trap/splash actions. Backlog created.

## Self-review loop (Tanvir, 2026-12-13)
Review every finished episode myself before making the next; learn from mistakes; grow the learning log. Tanvir's feedback counts as review findings too.
Checklist per episode (extract frames at hook, each action, punchline, intro; listen/check audio):
- Hook in first 3s clear and funny? On-screen text correct Bangla, not clipped?
- Walking/running really travels, feet contact ground, no sliding/in-place?
- Every action reads correctly (contact points: ear/hand/prop/water)? No whole-body substitutes?
- Expressions match dialogue; lip-sync timing; subtitle karaoke timing + spelling?
- Character design matches locked sheet; sizes consistent; no overlap/clipping through props?
- Scene depth/parallax, lighting/time-of-day consistent; hidden paw-print visible but subtle?
- Music/SFX levels vs dialogue; loudnorm; no clipping; intro identical branding?
- Comedy beat every 10-15s; moral light, not lectured; duration 50-55s?
Write findings under Lessons with episode + fix applied in next episode. A repeated mistake = top priority fix.

## Lessons
- Ep1 (2026-12-13): Puchu walking-in-place; head dunk was whole-body tilt. Fix in Ep2: constant-speed travel tracks + displacement frame-check; head-dip neck pivot still backlog.
- Ep2 (2026-12-13): travel verified; Ma walk path short (~96px) — stage longer entry paths; basket trap reads as dome — draw trap clearer (visible rim/string) next use.

## UI roadmap (Tanvir 2026-12-13: "aste aste etar UI o make korio")
- v1: dashboard — episode list, script view, cast library, render status
- v2: script editor (dialogue lines, character/voice pick), preview stills
- v3: render queue + progress, publish buttons (FB/YouTube)
- v4: scene/action picker from library, timeline staging

## Comedy lessons (2026-12-13 research, full: COMEDY-RESEARCH.md)
- Tanvir: hasi asche na. Root cause: ekta joke, escalation nai, Arif teacher/moral lecture, stakes nai, predictable.
- Formula: chaoa-vs-badha engine, rule of three escalation, gag every 5-7s (50s e 7-9 joke, 3min e 25-35), tag punch ending, moral bad/ek line.
- Puchu flaw: petuk+overconfident; Arif flaw: buddhiman sajte giye fese; Rasel protipokkho, Bhulu chase.
- Voice emotion + SFX prottek action e; title proshno+stakes, thumbnail boro mukh 3 word.
- FB intro 5s -> 2s/logo; hook e result na dekhiye bipod dekhao.

## YT01 মায়ের মাছ, পুচুর যুদ্ধ! self-review (2026-12-13)
- Applied COMEDY-RESEARCH formula: chaoa-vs-badha engine, rule-of-three escalation, 30 beats, no moral, tag punch, hook text মাছটা পাবে?!, punch zooms, SFX every action, chase-tempo music, Bhulu first rig (brown dog, red collar), leaf disguise, bucket-head, fish-bounce set piece.
- Frame check: hook camera crop cut stove/fish -> fixed camX/scale; victory fish piece overlapped Puchu face -> moved piece right.
- Limits: front-facing rigs, TTS voice still not true acting (speed variation 96-122 only), render slow on CPU swiftshader.

## Ep3 prep (2026-12-13, for 2026-12-15; Ep2 already scheduled 2026-12-14)
- Self-review Ep2 frames (1.5/8/15/24/30/38/45/49s): hook text small top-left, characters small with large empty sky, one joke stretched, moral card, Arif smiling during surprise lines, trap reads as dome. Tanvir feedback: hasi asche na.
- Fixes applied in Ep3: chaoa-vs-badha (marble), rule-of-three dust gags, punch zooms, big hook text "গুলিটা পাবে?!", no moral card, tag punch, expressions matched.
- Daily code improvement: Rasel rig (Boy variant: green shirt + backwards cap, unique gradient ids per variant), reusable DustCloud particle component, dust-face overlay prop. Frame-check caught broken gradient url() template (transparent boys) — fixed and re-verified in stills.
- Lesson: when templating SVG gradient ids, verify stills before full render; dust overlay opacity 0.62 so eyes stay readable.

## Tools installed (2026-12-13, Tanvir approved)
- FFmpeg 8.1.2, Remotion 4.0.549, Three.js (existing)
- GSAP 3.15.1 (npm, video-tools)
- HyperFrames 0.10.40 (npm, telemetry disabled) — HTML->MP4
- Remotion skills: 14 skills in video-tools/.agents/skills (best-practices, captions, create, docs, elements, interactivity, license, maps, markup, multimedia, render, saas, studio, upgrade)
- Faster Whisper 1.2.1 (whisper-venv) — faster Bangla timing than openai-whisper
- Auto Editor 31.12.0 (whisper-venv, ~/.local/bin/auto-editor) — silence/dead-space cutting
- Ep3 self-review (2026-12-13): 50.87s, 720x1280, loudnorm -15.3 LUFS. Hook big text + marble in Rasel hand reads; 3 dust gags escalate; dust faces readable; tag marble arc + outro branding ok; hidden paw on pot. Weak: hook text touches cloud; sky still large in wide shots — next ep lower camera / taller staging. Render took ~97min competing with YT01 render — schedule renders serially or use InstaBox worker next time.

## YT01 V2 (Tanvir rejected V1: slow, unrealistic movement)
- Rebuilt with HyperFrames 0.10.40 + GSAP 3.15.1 HTML composition (seekable timeline), 132s vs V1 174s, 24fps native 1280x720.
- Side-view Puchu/Bhulu quadruped rigs (Tom&Jerry style chase), anticipation crouch, squash&stretch, overshoot elastic settle, tail follow-through, speed lines, dust clouds, impact stars, camera shake/punch zoom, skid stops, arc jumps, fish spin-bounce.
- Gag every 3-5s, dialogue 23 short lines, placeholder TTS swap-ready for Google AI Studio WAVs (tts-lines.md + mix-audio.py).
- HyperFrames render needs TMPDIR on disk (not 512M /tmp) + HYPERFRAMES_BROWSER_PATH=chrome-webgl.sh; screenshot capture ~9min for 132s@24fps.
- Limits: still 2D SVG, mouth flap not true lip-sync, placeholder voice not acting.

## Pipeline upgrades (Tanvir critique 2026-12-13 18:41)
1. Asset prep: rembg clean transparent PNG library one-time, no runtime rough cutout, no PIL-drawn props — props/effects cut from locked sheets.
2. Expression/pose swapping per emotion, mouth anchor + 4 mouth shapes, RMS/Rhubarb lip-sync, blink 3-4s, squash breathing.
3. Remotion permanent (not PIL): 3-layer depth, contact ground shadow, camera zoom close-up not character scaling, wide/medium/reaction mix.
4. Per-line TTS WAV, silenceremove, ffprobe duration auto timeline, 0.2-0.4s gap; real SFX/BGM library.
5. Subtitle compact bottom safe area, never cover faces.
Note: Karim Chacha voice missing ~01:40 in yt02 final per critique — verify/fix.
