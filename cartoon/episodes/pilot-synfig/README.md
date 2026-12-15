# Pilot — "বলটা কই?!" (Synfig rig + acting beats + Remotion)

1-minute pilot proving the new pipeline end to end. NOT published;
cartoon posting remains paused (Tanvir, 2026-12-14).

## Pipeline

```
make_pilot.py          one beat table -> pilot.acting.json + pilot.scene.json
tools/compile-acting.py  acting beats -> engine/episodes/pilot-synfig/shot-list.json
synfig.generate        scene -> pilot.sif (waypoint-baked FK, step 1/24)
Synfig AppImage (InstaBox /data/synfig.appimage)
                       .sif -> transparent PNG sequence 1280x720@24 (1440 frames)
engine/render.mjs      Remotion composite: bg + Synfig layer (replace-actors)
                       + FX + hook + Bangla karaoke subtitles, camera moves
make_audio.py          synth BGM + beat SFX placeholder (NO voice yet)
ffmpeg                 mux + loudnorm -> pilot-1min.mp4
```

Story: Arif hunts his red ball for 20 beats x 3s. Arif+Puchu motion
pairs cover all 30 library motions (asserted in make_pilot.py).

## v2 (2026-12-14, Gemini 46/100 feedback fix — VISUAL ONLY)

Tanvir: audio/voice later, fix video first. Gemini to score visual
only (see GEMINI-V2-REQUEST.md). Changes:
- Clean part art v2 (`tools/make-parts-v2.py`, `assets-library/parts-v2/`):
  v1 ghost limbs came from baked-in limbs (Puchu body had front legs,
  Arif torso had sleeves/shorts, upperArm was a sleeve triangle).
- Ball hidden whole search, rolls in 40.2s, picked up 42.2s; stone in
  hand 15-22.2s then drops; biscuit jar slides in/out.
- Expression face overlays (`assets-library/face-v2/`) over mouthless
  head, constant-interpolation amount switches, talk mouth cycle,
  blinking; joint clamps, anticipation/landing squash, keep-alive
  breathing/head/tail, contact shadows, locked wide camera.
- Output `pilot-v2.mp4` (placeholder BGM/SFX mux only, no voice).

## Files

- `pilot-1min.mp4` — final 1280x720, 60s
- `contact-sheet.jpg` — frame-check stills from the final render
- `preview-contact.jpg` — PIL preview (same FK math) before Synfig render
- `synfig-proof-1s.jpg` — first real Synfig frame over bg (alpha check)
- `make_pilot.py`, `make_audio.py`, `pilot.acting.json`, `pilot.scene.json`
- Engine side: `engine/episodes/pilot-synfig/{shot-list,envelopes}.json`;
  Synfig frames live on InstaBox `engine/public/clips/pilot-synfig/`
  (hardlinks into `/data/pilot/frames`), not synced back (375MB).

## Known limits

- No dialogue voice: lines are subtitle-carried; BGM/SFX are synth
  placeholders. Swap in AI Studio TTS WAVs + envelopes for real lip-sync.
- Mouths are expression overlays (talk cycle), not phoneme lip-sync.
- Front pose only; walk/run are leg swings, feet can slide.
- Validator warnings: speaking-pose mouth anchors (irrelevant here —
  Remotion actors are hidden by replace-actors mode).

## v3 (2026-12-15, Gemini 61/100 feedback fix — VISUAL ONLY)

No audio/voice added (silent track only for upload compatibility);
Gemini to score visual only (see GEMINI-V3-REQUEST.md). Changes:
same courtyard bg whole pilot (9–11s road flip gone) + dx-ramp
position continuity; jar fully-offscreen slide with tilt/settle;
stone ground->hand handoff arc, toss arc to Puchu, bounce/roll to
rest; fall rebuilt (slip, bent elbows/knees, impact squash, settle
wobble, 2.6s); secondary elbow/knee/hand/foot lag on all motions;
neutral expression lead-in/out (Puchu rests neutral); stronger
keep-alive (breathing/sway/ear/tail/arm micro); dynamic actor
shadows (lean/press/air) + ground shadows tracking stone/jar/ball
arcs; ball rolls in from right after fall, arcs to Puchu, stays.
Output `pilot-v3.mp4` 60s 1280x720 24fps, InstaBox Synfig 6m47s +
Remotion 134.8s. Frame-check `contact-v3.jpg`.

## v4 (2026-12-15, Gemini v3 66/100 feedback fix — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V4-REQUEST.md). Changes: jar slide fully visible
12 frames (26.50–27.00s) + settle, stays in scene to end;
stone/ball parabolic projectile paths (constant-velocity x,
gravity y) continuous through keyframes, both stay; stronger
secondary (breathing/weight/head glance/ear flick/tail/arm sway,
blink ~2.3s) + elbow/knee lead anticipation; fall arms relax/flop
after impact; Puchu relaxed omega neutral mouth, blink no grin;
stronger dynamic actor/prop shadows. Output `pilot-v4.mp4` 60s
1280x720 24fps 32MB, InstaBox Synfig 1441 frames + Remotion 139s.
Frame-check `contact-v4.jpg` (20 dense prop timestamps).

## v5 (2026-12-15, Gemini v4 73/100 feedback fix — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V5-REQUEST.md). Changes: ball fully offscreen bounce
entry 40.45–42.3s decreasing arcs; fall arms relax/flop to ground
+ sharp 4–6 frame impact squash (sy 0.79); expression holds capped
1.0–1.25s with neutral transitions/echo, Puchu soft omega mouth
leads early beats; true elbow bend proportional to upper-arm raise
+ torso counter-lean; lying shadow stretches wide, jump shadow
shrinks/pales harder. Output `pilot-v5.mp4` 60s 1280×720 24fps
61MB, InstaBox Synfig 1441 frames 6m50s + Remotion. Frame-check
`contact-v5.jpg`. Note: `--appimage-extract-and-run` breaks Synfig
CLI args (No input file) — run AppImage directly (FUSE).

## v6 (2026-12-15, Gemini v5 71/100 regression fix — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V6-REQUEST.md). All fixes in shared engine/motion
library so future episodes inherit them: speed-streak FX wedges
removed from chase/throw beats + shared Fx speed lines faint/thin;
spin squash floor sx>=0.55 (no smear-thin Puchu at 36s); fall arms
drop to ground ~5 frames after impact (150°->30° by 40.45s) and
stay down; ball visible slower larger hops in from right edge
39.9s (apex y455->505->560->600), lands 42.55s, throw arc to
Puchu; expression mid-beat changes every beat, Puchu soft omega
neutral leads early + mid-beat alt; stronger elbow bend
(22°+0.38×raise) and dynamic shadows. Output `pilot-v6.mp4` 60s
1280×720 24fps 61MB, InstaBox Synfig 1441 frames 6m50s + Remotion.
Frame-check `contact-v6.jpg` (20 dense timestamps 8.8–43.25s).

## v7 (2026-12-15, Gemini v6 74/100 feedback fix — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V7-REQUEST.md). Root cause found: fall arm tracks did
not scale with fall direction, so torso fell left while both arms
stayed rotated up (handR y531 raised, handL y770 buried at 41s).
Fixes in shared engine/motions: fall arms scale with $dir +
FK-solved flat-sprawl targets blend in as trunk tips (both hands
ground plane y636-685, spread >180px, 40.45-41.5s); ball offscreen
x1420 at 38.6s, longer visible bounce train before jar, lands
42.55s; Puchu confused/angry toothy grin never shown; frown split
(sad cap 0.75s -> confused -> neutral); bigger elbow delta
(30+0.5xraise, lead/lag up); jump shadow shrink/pale harder.
Output `pilot-v7.mp4` 60s 1280x720 24fps 61MB, InstaBox Synfig
1441 frames + Remotion, md5 verified. Frame-check `contact-v7.jpg`.

## v8 (2026-12-15, Gemini v7 75/100 plateau redesign — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V8-REQUEST.md). Fall redesigned as readable seated
sprawl (torso ~50°, both arms down away from torso, hands spread
>200px, no arm over torso); ball edge-visible entry 38.65s then
bounce over jar, lands 42.2s; Puchu toothy mouth assets replaced
in all non-surprise faces (open mouth+tongue, no teeth; angry/
wince frown; eye patches fur-matched); frown cap 0.6s no echo;
stride walk/run (knee lift, toe-off, opposite arm swing, swinging
leg part-scale shortening); 3/4 head turn (skull squash + feature
shift) + secondary hair/shirt scale lag. All in shared engine/
motions/assets so future episodes inherit. Output `pilot-v8.mp4`
60s 1280x720 24fps, InstaBox Synfig 1441 frames + Remotion.
Frame-check `contact-v8.jpg` (dense fall/ball/stride timestamps).

## v9 (2026-12-15, exaggerated fall/ball/mouth/walk — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V9-REQUEST.md). Fall BOTH arms down low beside hips,
hands ground/front, arm part-scale 1.7–2.05×; ball slower edge
entry 38.2s half-visible, max 5px/frame, lands 42.6s; Puchu mouth
pixel audit — overlays zero white, root cause near-white baked
muzzle tinted warm cream, composite mouth-zone near-white = 0;
frown cap 0.45s -> neutral; walk/run travel+stride 46/58 with
alternating feet. Shared engine/assets, future episodes inherit.
Output `pilot-v9.mp4` 60s 1280x720 24fps 61MB, InstaBox Synfig
1441 frames exit 0 + Remotion exit 0, md5 verified. Frame-check
`contact-v9.jpg`.

## v10 (2026-12-15, Gemini v9 77/100 feedback fix — VISUAL ONLY)

No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V10-REQUEST.md). Ball fully invisible+offscreen until
38.6s entry, monotonic bounce-in no flicker, lands 42.55s; fall
both arms planted front (handL x~334 y~639, handR x~498 fingers
to ground, elbows bent) + hand contact shadows (follow_joint);
Puchu mouth closed omega in all non-surprise faces (only shocked
open o); walk travel 150px 9–12s chase same direction, persists
after beat (dx total-displacement semantics + no blend dip);
stronger elbow bend. Shared engine/assets, future episodes
inherit. Output `pilot-v10.mp4` 60s 1280x720 24fps 61MB, InstaBox
Synfig 1441 frames + Remotion. Frame-check `contact-v10.jpg`.

## v11 (2026-12-15, BIG UPGRADE Phase 1+2 — VISUAL ONLY)
Micro-fixes plateaued (+1/round, Gemini v9 77). Engine upgrade in
shared `synfig/timeline.py`: BakedSceneTimeline single source (1441
frames baked once: poses/FK/faces/props/shadows -> Synfig, Remotion,
preview, validators; `pilot.timeline.json`), damped-spring solver
(240Hz substeps) driving 2-segment limbs/spine/head with momentum
across cuts, prop lifecycle state machine (hidden->trajectory->
attached->resting, flicker/illegal transitions fail bake), acting
lookTarget head-turn solved from live actor position, one grounding
shadow model. Output `pilot-v11.mp4` 60s 1280x720 24fps 61MB,
InstaBox Synfig 1441 frames exit 0 + Remotion exit 0, md5 verified
local=remote. Frame-check `contact-v11.jpg`. No audio added.

## v12 (2026-12-15, Phase 3 BIG UPGRADE — VISUAL ONLY)
Camera staging cuts (wide/medium/closeup/pan/shake per beat in
make_pilot CAMERA_PLAN), stronger Stage parallax + FG tree/fence
plate on every beat, pose library profile heads from locked model
sheets (`tools/make-pose-library.py`, swap |head_turn|>=0.62, face
overlay gated off in profile), ear/tail/hair/hem secondary lag
springs, anticipation + 2-frame hit-stop + weight settle,
strict offscreen prop spawn validator (stone rolls in left,
jar/ball right; on-screen pop fails bake), mouth gating validator
(talk only in speaker dialogue window). Output `pilot-v12.mp4`.

## v13 (2026-12-15, v12 regression REVERT — VISUAL ONLY)
Tanvir: v12 "aro venge geche". Reverted: profile-head swap removed
(front head only as v11, head_turn capped 0.42-0.5 subtle 3/4 squash,
no neck seam), FG parallax plate removed, camera presets safe
(wide 1.0 / medium 1.16-1.22 / closeup 1.32-1.38, centred between
actors — both actors fully in frame, cuts still distinct), Stage
parallax back to v11-safe 0.22. Kept: baked timeline, spring
secondary ear/tail/hair/hem lag, hit-stop, strict offscreen prop
spawn + mouth gating validators. Output `pilot-v13.mp4` 60s
1280x720 24fps 50MB, InstaBox Synfig 1441f exit 0 + Remotion
142s exit 0, md5 verified. Frame-check `contact-v13.jpg`,
compare `compare-v11-v13.jpg`.

## v14 (2026-12-15, target raised to 98 — VISUAL ONLY)
Tanvir: loop chalu rakho, target 90+ theke 98. Hard camera cuts that
READ: wide 0.98 / medium 1.42-1.48 / speaker closeup 1.78-1.86 centred
on speaker / pan 1.35 / shake 1.5 (Camera.tsx presets + speaker-centred
CAMERA_PLAN), bg parallax 0.38, stronger 3/4 head turn 0.68-0.78
(skull squash 0.28 + feature shift 34px, still NO profile swap/seam),
secondary spring weight 0.78 ears/tail/hands/feet/paws + hair lag x0.9,
anticipation crouch 4f before impact (timeline.py). Output
`pilot-v14.mp4` 60s 1280x720 24fps 40MB, InstaBox Synfig 1441f +
Remotion exit 0, md5 verified. Frame-check `contact-v14.jpg`:
wide/medium/closeup distinct, speaker framed. Tests timeline 7/7,
motions 11/11, parts-v2 13/13. No audio added.

## v16 (2026-12-15, deforming rig — VISUAL ONLY, loop ends)
No audio/voice (silent track only); Gemini to score visual only
(see GEMINI-V16-REQUEST.md). Deforming rig in shared timeline:
volume-preserving part warp (stretch along bone paid across it,
sx*sy=1) for limbs/torso/head from joint+dy velocity, Synfig
skew_angle mesh-warp shear per part from angular velocity, torso
squash/head counter-deform, stronger visible secondary lag
(ear/tail spring k34/28 zeta .36/.34 weight .90, hair lag x1.45),
fall-planted validator (both hands ground plane + spread during
fall hold), prop-entry enforcement (offscreen spawn + <=34px/frame
entry speed; stone rolls in slower from 15.55s, jar entry spread),
mouth gating kept + talk-mouth volume pulse in face overlay.
Output `pilot-v16.mp4`. Frame-check `contact-v16.jpg`.
