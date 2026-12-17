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

## Professional natural script rules (Gemini iteration, Tanvir 2026-12-14)
- Show, don't tell: dialogue diye explain na kore action/reaction diye bojhao; idiom meaning lecture na, visual gag diye clear koro.
- Proti line 5-8 word max; chhoto line, fast cut, bacchader jonno easy.
- Cholti Bangla (spoken Dhaka Bangla), boi-er bhasha na; natural kotha, jemon real bacchara bole.
- Rule of three: ek-i gag 3 bar escalate kore punchline; prottek bar ager cheye boro.
- Max 2 speaking character ek scene-e; 3rd character shudhu react korbe (expression/SFX), kotha bolbe na.
- Hook first 2-3s, want-vs-obstacle, no moral lecture, tag punchline ending (COMEDY-RESEARCH formula).

## Gemini feedback validation (Tanvir rule 2026-12-14: verify, don't follow blindly)
- P1 mouthless white blob: VALID. Evidence: make-pilot.py excluded Puchu from mouthless ("white blob on stills"); old make-mouthless.py flat ring-median ellipse. Fix applied, but cv2 INPAINT_TELEA claim NOT usable (no cv2 on VM, verified import fail) and pure diffusion/horizontal/vertical fills tested WORSE on contact sheet (dark mouth/shirt bleed) — final = skin-filtered ring median at rx*1.05/ry*1.15 + vertical shade gradient + feather. Contact sheet verified.
- P2 jump head crop: VALID. Evidence: jumpPhysics default 190 (pure.ts) + CharacterRig jumpPhysics(p,190); shot 10 Rasel h=470,y=650, head top 180, peak 180-190=-10px above stage, camera shake cy=380. 135 + wide/cy360 + cy clamp applied. Caution: cy clamp 0.42-0.62*height can fight intentional closeup framing — watch stills.
- P3 prop rot: VALID. Evidence: types.ts handAnchor had no rot; make-pilot offsetX70/offsetY30 floated bat/ball right-down. rot added + per-prop anchors applied.
- P4 walk/talk: VALID. Evidence: walkCycleFrame modulo 0,1,2,0 snap; rot=sin*3 no lean; speaking springSy/Sx body pulse. Ping-pong, lean 4/10, head-bob y-=amp*3 applied.
- P5 blink: VALID. Evidence: Blink returned null unless img ends -front, so expression poses never blinked. Eye anchors + curved lid all expressions applied. Limit: eyeX/eyeY derived from mouth anchor offsets, not pixel-measured per pose — verify on stills.
- Gemini missed (own review, ask Gemini next): (1) PropView handAnchor uses actor STATIC x/y, not animated transform — prop lags during walk/jump; needs animated actor pos passed through. (2) Several mouth anchors were wrong (arif-happy/laughing, puchu-laughing, rasel-angry, karim laughing/happy) — corrected from contact sheet, Gemini didn't flag. (3) Walk frames lack true opposite-leg stride (known limit). (4) Mouth sprite is CSS shape, not art-style phoneme PNG in pilot. (5) No anticipation on walk start/stop, no overlap/follow-through on ears/tail/gamchha.

## Iteration 2 (2026-12-14, Gemini-missed gaps, validated before coding)
- Claim check: PropView handAnchor used STATIC actor x/y (Episode.tsx) while rig animated via private actorTransform — VALID, prop lagged walk/jump. CSS mouth was one flat oval div (inset shadow only) — VALID. No follow-through/anticipation on walk — VALID (ease(p) only).
- Fix: shared resolveActorPose in pure.ts (incl. analytic springValue replacing Remotion spring so both sides agree); CharacterRig + PropView animatedHandAnchorPos use it; walkProgress 10% wind-up + overshoot settle; followThroughOffset 0.125s lag, clipped top-strip (hair/ears) mask, cap 7px — stills clean, no ghost face, kept; cartoon mouth teeth+tongue+dark inside, per-phoneme widths (mouthShapeStyle).
- Tests 246 pass, validator yt04 PASS 27 shots 0 warnings.
- Gemini still missed / next ask: (1) true opposite-leg stride art; (2) mouth sprite art-style phoneme pack vs CSS; (3) eye anchors derived, not pixel-measured; (4) subtitle lines >8 words in pilot (script rule not yet applied to yt03 dialogue); (5) bat handle grip still approximate in some poses; (6) no secondary motion on gamchha/tail specifically (top-strip only).

## Ep4 prep (2026-12-14, for 2026-12-16; Ep3 scheduled 2026-12-15)
- Self-review Ep3 fresh frames (1.2/8/15/22/30/38/45/49s, loudnorm -15.33 LUFS): hook text white-on-cloud low contrast; ~40% empty sky, characters small/low; Arif static same spot whole episode; dust-face overlay = ghost-white eyes; marble tiny/hidden behind Rasel head at hook; subtitle covers feet.
- Fixes applied in Ep4: tighter camera baseline (1.13-1.24, camY down), hook text on dark pill with gold border, Arif travels aside twice + Puchu pot-walk across courtyard, flower crown instead of face overlay, biscuit prop big (r34 x1.15) in foreground hand.
- Daily code improvement: Mitu rig (yellow frock, braids+ribbons, locked design; backlog #6) + reusable FlowerBurst particle (petals+sparkles; backlog #8) + Hari prop with hidden paw-print that arcs ground->head->ground.
- Script rules applied: lines 3-5 words, cholti Bangla, show-don't-tell, want-vs-obstacle (biscuit vs silence), rule-of-three, tag punch, no moral.
- Ep4 self-review (2026-12-14): 51.67s, 720x1280, loudnorm -15.05 LUFS. Stills caught hari at Puchu rear (inverted-pot origin + flip sign) and biscuit floating/cropped at right edge under camera zoom — fixed (hari origin puchuY-232, x follows flip; Mitu x548->508, biscuit in hand, hari x584) and re-rendered. Pot-walk displacement verified (19.6s centre -> 22.5s left). Weak: Mitu raised arm mostly hidden behind braid (biscuit sits at hand point, reads ok); inflate cheeks subtle; Arif flower crown stays whole episode (continuity gag, intentional).
- Render route lesson: InstaBox render 1550 frames in ~3min (concurrency 3, /usr/bin/chromium, Bengali font installed to ~/.fonts) vs local ~5%/6.5min competing. Download: helper print truncates 12k, but direct API exec returns up to ~786432 raw bytes/chunk — chunk dd+base64 at 700k via instabox.call import; md5 verified. render.mjs now CHROME_PATH/RENDER_CONCURRENCY env-portable.

## RULE (2026-12-14, Tanvir): New engine only
Ekhon theke SOB episode shared engine/ + tools/ diye hobe. Old PIL/episode-duplicate code (gen-music.mjs, per-episode src/render/mix/gen scripts) delete kora hoyeche — ar use kora jabe na, notun kore bananoo jabe na. Episode folder e shudhu script, shot-list, audio, final video thakbe.

## Render machine decision (2026-12-14, measured yt04-kan-patla)
- VM: 864 frames (36s video) = 664s render (~18.4 min per video-minute, concurrency 2, shared CPU). Full-video single render crashed EPIPE at 70% because /tmp tmpfs 97% full with stale remotion bundles — always TMPDIR=~/.cache/render-tmp + clean /tmp/remotion-* before VM renders.
- InstaBox ikri-worker: same 863 frames = 102.5s (concurrency 3, 4 vCPU), test still 13s incl bundle. Sync pruned bundle 11MB upload_par 109s (chunk 49152, conc 8; 262144 chunk = HTTP 400), part download 24MB = 44s (download_par chunk 262144 conc 8).
- DECISION (Tanvir 2026-12-14): next render theke FULL render InstaBox-e, 50/50 split na; VM QA/Whisper/prep parallel. InstaBox path ready: /data/cartoon/engine (current src+public subset synced 2026-12-14), CHROME_EXECUTABLE=/data/cartoon/chrome-webgl.sh, TMPDIR=/data/tmp.

## 2026-12-14 body-part FK rig prototype
Arif 14 + Puchu 15 masked layers (tools/make-body-parts.py), joint pivots in
anchors.json bodyParts, nested FK in engine/src/BodyPartRig.tsx, actor
bodyRig/bodyPose, procedural wave/walk/talk poses. Neutral MAE arif 0.44.
Limit: occlusion gaps at large bends (wave sleeve flap), front pose only.
Details: assets-library/parts/README.md; clip assets-library/parts/prototype/.

## yt04 Gemini feedback validation + v2 (2026-12-14)
- VALID: Puchu h320-360 vs kids 450-470 (71-80%) -> x0.78 (250-281); fall rot-72 cropped -> -34; hari y430/h190 covered face -> head-anchored h118, eyes visible; tea cups 760,560 floating -> counter 430,432; Karim 480-490 floating -> 430 beside stall; puchu-laughing quadruped + all expression poses are bust closeups (inconsistent) -> Arif/Puchu front art + bodyRig (42 actors), front anchors; speed lines 170x6 thin white -> 210x16 tapered wedges; clipPath/body-part holes: overlap caps extended to 15-20%+ in make-body-parts.py (head .39->.46 etc), neutral MAE arif 0.35/puchu 2.91, head neck pivot already in rig.
- REJECTED/nuanced: "tea cups ear anchor" - cups were at belly height (y560), not ear; counter placement is correct fix. Expression loss: front art neutral, emotion now via body pose/mouth only.
- v2 render InstaBox 151.7s, 71.92s, stills contact-v2.jpg verified.

## SVG vector rig (2026-12-14, Gemini spec validated)
Cut-PNG parts tore at joints -> SvgActor.tsx drawn vector Arif+Puchu,
joint caps fill-only (outline cap circle read as doll joints, removed),
smear ghosts, hit-stop 0.125s, overshoot ease, emotionFace brow/lid/
pupil, twoBoneIK, FK biscuit/hari props, 3/4 profile compress/flip.
Demo assets-library/svg-rig/prototype/ 8s; InstaBox render 42s vs VM
>136s. Limit: front/3-4 only, torso boxy vs locked sheet.

## 2026-12-14 yt04 v3 (Gemini verdict validated)
- Abandoned SVG redraw for episodes; restored locked illustrated art:
  expression/action poses (50 actors), walk frames (4), front (5).
- No mouthless skin patch, no bodyRig cut parts, no canned wave (8 removed).
- Mouth overlay only on clean per-pose anchors (19 speaking); walk
  side-profile speaking = no overlay (front anchor put mouth on cheek,
  caught in still check, fixed in CharacterRig walkFrames guard).
- pure.ts: jump anticipation crouch + asymmetric easeOut, fall
  anticipation lean-back + accelerating drop + hit-stop squash hold.
- v2 scale/prop fixes kept. InstaBox render 163.5s, 71.92s final.
- Known: tea-cup prop sits on Karim torso in one shot (wide pose);
  expression bust poses jump-cut between emotions.

## 2026-12-14 yt04 v4 (Gemini remaining points validated)
- Stationary dialogue: 4 speaking+walk shots (1,4,11,14) -> expression pose, no walkFrames.
- Tea cups flush counter (bottom 460->475); bucket raised bottom 715->650;
  kolshi shifted x880->1030 (off Puchu) bottom 720->650; hari same sunk fix.
- Mouth: CSS overlay now rotates by anchor rot (was sprite-only); noMouthOverlay
  suppresses overlay on open-mouth art poses (22 speaking, double-mouth).
- Rasel variety: teasing 9/11 -> laughing4/happy3/teasing1/shocked1/confused1.
- Validator PASS (1 pre-existing warn Karim y858), InstaBox render 160.3s,
  yt04-kan-patla-v4.mp4 71.92s, contact-v4.jpg frame-checked.
- Limit: open-mouth poses have no lip-sync overlay (art mouth static open);
  Rasel closeup still large vs Puchu (camera zoom, pre-existing).

## 2026-12-14 pilot-synfig 1-min pilot (Synfig+acting+Remotion, InstaBox)
- "বলটা কই?!" 20 beats x3s=60.0s, Arif+Puchu pairs cover all 30 motions
  (asserted in episodes/pilot-synfig/make_pilot.py, one table ->
  pilot.acting.json + pilot.scene.json). Ball centre-stage gag, handR
  attach 43.2s throw/kick payoff.
- First REAL Synfig render of new rig (AppImage /data/synfig.appimage):
  transparent PNG seq 1441f 1280x720, 367s, 357MB; alpha + joints verified
  vs PIL preview (benchmark origin bug fix confirmed in Synfig itself).
- Remotion replace-actors composite (bg/FX/hook/karaoke over Synfig seq,
  startFrom=beat start): 1440f in 147.6s concurrency 3. Needed pixi.js
  8.23.0 installed on InstaBox /data/video-tools (MeshActor dep).
- Final pilot-1min.mp4 60.00s 1280x720@24, -15.93 LUFS, 38.4MB.
  Audio = synth BGM/SFX placeholder, NO voice (subtitle-carried);
  mouths baked in part art. Tests 323 pass. Not published (pause stands).

## 2026-12-15 Deform-rig engine (Gemini v16 78: rig 75, expr 75, shadow 76)
- Diagnosis: v9->v16 plateau = cut-part seams (parts-v2 torso/legs read torn), code-drawn PIL faces/blink lids (blink covered half the eye), fixed 3s beat grid with hard cut every 3s + jump at +1s.
- Fix: synfig/deform_actor.py — locked drawing bent whole by Synfig skeleton_deformation (XML verified by real renders, synfig/deform.py), drawing swaps via switch layer + anticipation/overshoot, generated full-eye blink from measured eye boxes, contact + deformed cast shadow + far-side shade. Rig library assets-library/rigs/deform-rigs.json (Puchu front/happy, Arif front/angry/confused). generate.py routes "rig": "deform" scenes there.
- Verified: episodes/puchu-8s-test + episodes/deform-test (Arif+Puchu) rendered locally (Synfig 1.5.3 Windows, ~65s per 8s), frame-checked; no frame jump >0.035 (v16: 20 cuts + 50 jumps up to 0.25). Tests 355 pass (test_deform_actor.py incl. bone-capsule coverage + real render).
- Lessons: bones can't invent hidden art — Arif front arm >6deg stretches the shirt (limits clamp); coverage test caught Puchu tail bones 20px off centre (outer tail edge would drop); happy cutouts have cropped edges/background residue (cleaned non-destructively in rig-drawings/).
- Next: Gemini score of the tests; new art for full expression set + separately drawn arms (needs Tanvir lock); walk cycle + lip-sync mouths on deform rigs; props in hand.

## 2026-12-15 Gemini round 1 on the deform engine (81/100, solo Puchu only)
Gemini saw only compare-v16-vs-test.mp4 (File 1 with Arif not uploaded).
Scores: rig 84, motion 78, expr 80, shadows 82, polish 81; props/camera N/A.
Each claim checked against frames before acting:
- "No blinks" — FALSE as stated (3-frame blinks at 0.85 s and 6.9 s were
  there; Gemini's sampling missed them) but a fair point: too short and
  too rare. Fix: TV blink half/closed/closed/half from a generated
  half-lid; happy drawing got measured blink_eyes; 3 blinks in 8 s.
- Found while verifying: ENGINE BUG — waypoint times were rounded to
  3 decimals, so a constant key on frame 22 (0.91667 s) was written
  "0.917s" and fired a frame late. Every on/off switch (blinks, face
  and limb swaps) could slip one frame. Fixed with deform.wp_time
  (floor to ms) in deform.py + generate.py; regression test added.
- Lids had a thin dark ring (premultiplied RGBA resize made transparent
  pixels black, alpha blur spread them). Colour and alpha now resized
  separately.
- "Paw has no drag" — TRUE. Happy arm split into arm + paw bones; waves
  take "delay" so the paw trails the arm by 0.08 s.
- "Tail vanishes in the wave pose" — TRUE, but the locked happy drawing
  has no tail drawn. Needs approved art; not faked.
- "Return swap has no anticipation" — FALSE: the same squash/stretch
  code runs on every swap (DeformActor.squash loops all swaps).
Re-rendered: both scenes smooth (max scene score 0.025 Puchu; 0.066 at
Arif's intentional front->angry drawing swap). Tests: all pass.

## 2026-12-15 Deform engine completed (code only, no video rendered)
Tanvir: "video make korio na but code compleate kore deo".
- Episode format: deform actors now read the same scene keys as the
  cut-part episodes (segments with all 30 motions, face, speaking,
  look_target, head_turn, mirror, props). New deform_motions.py
  (motion channels) and deform_autorig.py (auto bones/joints/eye boxes
  for every listed drawing of all 9 characters; hand-tuned rigs kept).
- Lip-sync (mouthless art + visemes) on arif/puchu/rasel/karim fronts;
  side/back views on travel and look_target; walk/run/hop drawing
  cycles; sleep/blink face track; props attach/follow deform joints;
  mixed deform + cut-part scenes; vertical 1080x1920; scene-level
  "rig": "deform"; DeformTimeline with baked-timeline validators.
- Bug found by the new tests: the closing frame (t = duration) fell
  outside the last segment and popped to idle for one frame. Fixed.
- Regression: pilot v16 (cut-part) .sif is identical to the committed
  engine's output (waypoint times compared per frame). The whole pilot
  on deform rigs generates in ~13 s, 0 validator errors.
- Tests: 362 pass (Synfig 1.5.3 single-frame render checks included).
- Still art-limited (needs Tanvir-locked art): full expression set,
  separately drawn arms, human stride, more mouth sprites, Puchu happy
  tail (candidate waiting for lock).

## 2026-12-17 v38 Gemini (80/100) verified frame by frame + engine fixes
Every Gemini claim checked on pilot-deform-v38.mp4 frames first.
- TRUE: fall 39.5-41 s leg garbled + red seam. Cause is the art itself
  (candidates/poses/arif-fall.png built by redraw/arm-transplant
  scripts v30-v38, not locked art) -> needs an approved fall drawing;
  code cannot repair it.
- TRUE: shirt-hem pull on arm raises. Cause: Arif front arm limits
  raised from +-5/6 to +-28/40 deg although limits_why says >6 deg
  stretches the shirt. Restored +-5/6.
- TRUE, worse than reported: run "protruding O" = front-view viseme
  sprites on side/run drawings stick out past the cheek. Mouth slots
  are now front-facing drawings only (side views keep their baked
  mouth until side-view mouth art exists).
- MISSED by Gemini (1 fps sampling): ghost double exposure on every
  pose swap (30.04 s, 39.33 s) and a 1-frame tall open-mouth flash
  right before it. Both from the v38 2-frame crossfade: on the swap
  frame the OLD drawing carried the new drawing's overshoot stretch
  with its overlay mouth off (locked baked smile showed). Reverted to
  the switch-layer hard cut on the squash/stretch beat. Rule: never
  dissolve between drawings.
- MISSED by Gemini: Arif walk-1/2/3 hand-tuned capsules dropped
  764-1526 art cells each (back arm, front hand, toes, back of hair
  missing while running); front capsules narrowed 165->62 + 16 px leg
  capsules dropped 855 cells of the locked front. New
  deform_autorig.cover_art grows the nearest bone's radius for any
  uncovered pixel of a hand-tuned drawing (warns), so no rig can drop
  locked art again; Arif front bones restored (hair lag bone kept).
- Robustness: a hand-tuned drawing whose PNG is missing on this
  machine is dropped with a warning (cycles filtered) instead of the
  whole rig library failing to load.
- Verified: Synfig single-frame renders of pilot-v38.scene.json at
  6.5/9.5/10.0/39.292/39.333 s (no video): clean cut, both arms,
  hands, shoes, hair; no protruding mouth; no hem pull. 367 tests pass
  (5 new v38 regression tests).
- Kept VM changes that were right: Puchu move-3 faces left (my earlier
  data was wrong), walk/run cycle phase sync, listener closed mouth,
  fall face priority, cast shadow without body rotation.
