# Gemini feedback request — pilot v10 (visual only)

Upload: `pilot-v10.mp4` via Tanvir's given Google account (cloud,
same logged-in Gemini tab — do not close/relogin), NOT Home Laptop.
Audio intentionally NOT added yet — fix video first, audio later.
Score VISUAL ONLY, ignore voice/audio.

## Message to send with the video

> This is v10 of the same 60s pilot (v1 46, v2 61, v3 66, v4 73,
> v5 71, v6 74, v7 75, v9 77 visual). Audio/voice intentionally
> not added yet — score VISUAL ONLY.
>
> Fixes (shared engine/motion/assets, future episodes inherit):
> 1. Ball NO FLICKER: fully invisible + offscreen (x1360) until
>    entry 38.6s, then one continuous monotonic bounce-in,
>    amount stays 1, x never reverses, lands 42.55s.
> 2. Fall arms PLANTED FRONT: both hands flat on ground in front
>    of torso 40.5–41.5s (handL x~334 y~639, handR x~498,
>    fingers to ground plane), elbows bent.
> 3. Puchu mouth CLOSED in every non-surprise face (happy/laugh/
>    talk/talk2 = closed omega cat mouth, no open red fill, no
>    teeth); only shocked keeps small open o.
> 4. Walk travel 150px: Arif walks +150px 9–12s (chase same
>    direction, Puchu runs +110px), displacement persists after
>    the beat, no slide-back at the cut.
> 5. Elbow + shadow: stronger elbow bend in arm swing; contact
>    shadows under both planted fall hands on the ground plane.
>
> Pipeline unchanged: scene JSON -> Python FK rig -> Synfig .sif ->
> Synfig CLI transparent PNG 1280x720 24fps on InstaBox -> Remotion
> composite (bg, FX, Bangla karaoke subtitles).
>
> Please: (1) score visual only /100 with breakdown, (2) verify
> ball invisible until 38.6 + no flicker, fall planted front
> 40.5–41.5, Puchu closed mouth, walk 150px displacement 9–12,
> elbow/shadow, (3) remaining flaws by severity with timestamps,
> (4) what is still needed for 90+ visual, priority order,
> Synfig/Remotion specific. Be strict; validate at 2fps and
> retract uncertain claims.
