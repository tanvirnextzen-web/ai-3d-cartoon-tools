# Gemini feedback request — pilot v9 (visual only)

Upload: `pilot-v9.mp4` via Tanvir's given Google account (cloud,
same logged-in Gemini tab — do not close/relogin), NOT Home Laptop.
Audio intentionally NOT added yet — fix video first, audio later.
Score VISUAL ONLY, ignore voice/audio.

## Message to send with the video

> This is v9 of the same 60s pilot (v1 46, v2 61, v3 66, v4 73,
> v5 71, v6 74, v7 75 visual). Audio/voice intentionally not added
> yet — score VISUAL ONLY.
>
> Exaggerated fixes (shared engine/motion/assets, future episodes
> inherit them):
> 1. Fall BOTH arms down low beside hips, hands on ground in
>    FRONT, enlarged 1.7–2.05× so fingers reach ground plane,
>    40.5–41.5s (handL pivot y~640, handR x~465 beside hip).
> 2. Ball slower edge entry: half-visible at right edge 38.2s,
>    gentle hops (max 5px/frame), lands 42.6s, throw arc after.
> 3. Puchu mouth pixel audit: face overlays had zero white; root
>    cause was near-white baked muzzle (255,240,218) reading as
>    teeth — tinted warm cream, composite mouth-zone near-white
>    pixel count = 0 for all expressions.
> 4. Frown capped 0.45s, then neutral (no confused echo).
> 5. Walk/run displacement bigger + stride 46/58, alternating
>    feet clearly lift in turn, chase 9–12s.
>
> Pipeline unchanged: scene JSON -> Python FK rig -> Synfig .sif ->
> Synfig CLI transparent PNG 1280x720 24fps on InstaBox -> Remotion
> composite (bg, FX, Bangla karaoke subtitles).
>
> Please: (1) score visual only /100 with breakdown, (2) verify
> fall both arms 40.5–41.5, ball entry 38.2–42.6, Puchu mouth,
> frown holds, walk displacement/alternating feet 9–12,
> (3) remaining flaws by severity with timestamps, (4) what is
> still needed for 90+ visual, priority order, Synfig/Remotion
> specific. Be strict; validate at 2fps and retract uncertain claims.
