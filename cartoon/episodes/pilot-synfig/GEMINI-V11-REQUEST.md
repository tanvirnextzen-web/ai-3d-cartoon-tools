# Gemini feedback request — pilot v11 (visual only, BIG UPGRADE)

Upload: `pilot-v11.mp4` via Tanvir's given Google account (cloud,
same logged-in Gemini tab — do not close/relogin), NOT Home Laptop.
Audio intentionally NOT added yet — score VISUAL ONLY.

## Message to send with the video

> This is v11 of the same 60s pilot (v1 46, v2 61, v3 66, v4 73,
> v5 71, v6 74, v7 75, v8 76, v9 77 visual). Scores rose +1/round
> with micro-fixes, so this is a BIG ENGINE UPGRADE, not micro-fixes:
>
> 1. BakedSceneTimeline single source: actor poses, FK joints, faces,
>    props and shadows baked ONCE sequentially at 24fps (1441 frames);
>    Synfig, Remotion, preview and validators read the same frames.
> 2. Damped-spring solver (semi-implicit, 240Hz substeps) drives
>    2-segment limbs (elbow/knee/paw), spine and head — physical
>    lag/overshoot and momentum across segment cuts, replacing
>    hand-tuned lead/lag deltas.
> 3. Prop lifecycle state machine: hidden -> trajectory -> attached
>    -> trajectory -> resting declared per prop (stone/jar/ball);
>    illegal transitions and visibility flicker fail at bake time.
> 4. Acting beats carry lookTarget: head turn solved from the other
>    actor's live position each frame.
> 5. One grounding-shadow model (lift/lying/press) for actor, joint
>    and prop shadows.
>
> Please be strict and premium: (1) visual-only score /100 with
> breakdown, (2) does motion now read as physical follow-through
> (limbs/spine/head) vs stiff pose-to-pose? timestamps, (3) any
> remaining pops/flicker/continuity breaks, (4) what is the NEXT
> big upgrade (not micro-fix) for 90+, ranked by impact, with
> concrete Synfig/Remotion implementation. Validate at 2fps,
> retract uncertain claims.
