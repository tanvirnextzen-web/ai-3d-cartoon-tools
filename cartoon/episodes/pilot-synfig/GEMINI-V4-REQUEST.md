# Gemini feedback request — pilot v4 (visual only)

Upload: `pilot-v4.mp4` via Tanvir's given Google account (cloud,
same logged-in Gemini tab — do not close/relogin), NOT Home Laptop.
Audio intentionally NOT added yet — fix video first, audio later.
Score VISUAL ONLY, ignore voice/audio.

## Message to send with the video

> This is v4 of the same 60s pilot (v1 46, v2 61, v3 66 visual).
> Audio/voice intentionally not added yet — score VISUAL ONLY.
>
> Fixes from your v3 feedback:
> 1. Biscuit jar: slide is now fully VISIBLE on-screen over exactly
>    12 frames (26.50–27.00s, x1252→1082) with tilt + settle
>    wobble, then the jar STAYS in scene to the end (small nudge at
>    the 39s fall) — no pop-in, no vanish.
> 2. Stone/ball parabolic continuous: prop paths are now true
>    projectile segments (constant-velocity x, gravity y: ease-out
>    rising, ease-in falling) instead of smoothstep-per-keyframe,
>    so velocity never dies at keyframes. Stone arcs ground→hand
>    16.8–17.55s, toss arc to Puchu, bounce/roll to rest, stays.
>    Ball rolls/bounces in 40.7s, arcs to Puchu 42.55–43.45s,
>    bounce/roll to rest, stays to end.
> 3. Secondary motion breaks holds: stronger breathing/weight
>    shift, head glance+nod (3 sine layers), asymmetric ear flicks,
>    bigger tail lash, arm/elbow micro-sway, blink every ~2.3s.
>    Elbow/knee LEAD added: lower joints bend toward where the
>    upper joint is going (anticipation) plus existing lag.
> 4. Fall arm relax: arms flail airborne 39–40.5s, then gradually
>    relax/flop after impact instead of holding raised stiffly.
> 5. Puchu relaxed neutral mouth: small omega cat mouth, no teeth;
>    blink face no longer uses the toothy grin.
> 6. Dynamic shadows stronger: actor shadow wider/darker grounded,
>    much smaller/paler airborne, broad press under fall; prop
>    ground shadows track arcs with stronger height falloff.
>
> Pipeline unchanged: scene JSON -> Python FK rig (synfig/rig.py,
> motions.py 30 motions, generate.py) -> Synfig .sif -> Synfig CLI
> transparent PNG 1280x720 24fps on InstaBox -> Remotion composite
> (bg, FX, Bangla karaoke subtitles).
>
> Please: (1) score visual only /100 with breakdown, (2) verify v3
> flaws at timestamps (jar slide/stay 26.5–27 + later, stone/ball
> arcs, dead holds, fall arms 39–42, Puchu neutral, shadows),
> (3) remaining flaws by severity with timestamps, (4) what is
> still needed for 90+ visual, priority order, Synfig/Remotion
> specific. Be strict; validate at 2fps and retract uncertain claims.
