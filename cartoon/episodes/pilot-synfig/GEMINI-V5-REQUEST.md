# Gemini feedback request — pilot v5 (visual only)

Upload: `pilot-v5.mp4` via Tanvir's given Google account (cloud,
same logged-in Gemini tab — do not close/relogin), NOT Home Laptop.
Audio intentionally NOT added yet — fix video first, audio later.
Score VISUAL ONLY, ignore voice/audio.

## Message to send with the video

> This is v5 of the same 60s pilot (v1 46, v2 61, v3 66, v4 73
> visual). Audio/voice intentionally not added yet — score
> VISUAL ONLY.
>
> Fixes from your v4 feedback:
> 1. Ball offscreen bounce entry: fully offscreen right (x1430),
>    bounces in with decreasing arcs 40.45–42.3s, no edge pop.
> 2. Fall arms relax to the ground after impact (flop + settle
>    wobble), impact squash is now a sharp 4–6 frame hit
>    (sy 0.79 peak) instead of a long soft squash.
> 3. Expression holds capped at 1.0–1.25s with neutral transition
>    beats and a shorter echo reaction; Puchu's soft omega mouth
>    (neutral) leads from the very first beats.
> 4. True elbow bend on every pose (forearm bend proportional to
>    upper-arm raise, never a straight stick) plus torso
>    counter-lean against arm swing.
> 5. Lying shadow stretches wide along the ground under the
>    fallen body; jump shadow shrinks/pales much harder airborne.
>
> Pipeline unchanged: scene JSON -> Python FK rig (synfig/rig.py,
> motions.py 30 motions, generate.py) -> Synfig .sif -> Synfig CLI
> transparent PNG 1280x720 24fps on InstaBox -> Remotion composite
> (bg, FX, Bangla karaoke subtitles).
>
> Please: (1) score visual only /100 with breakdown, (2) verify v4
> flaws at timestamps (ball entry 40.5–42, fall arms/squash
> 39–42, expression holds, elbow bend, lying/jump shadows),
> (3) remaining flaws by severity with timestamps, (4) what is
> still needed for 90+ visual, priority order, Synfig/Remotion
> specific. Be strict; validate at 2fps and retract uncertain claims.
