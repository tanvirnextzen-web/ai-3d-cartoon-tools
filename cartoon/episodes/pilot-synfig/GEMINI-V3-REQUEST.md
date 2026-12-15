# Gemini feedback request — pilot v3 (visual only)

Upload: `pilot-v3.mp4` via Tanvir's given Google account (cloud),
NOT Home Laptop. Audio intentionally NOT added yet — fix video
first, audio later. Score VISUAL ONLY, ignore voice/audio.

## Message to send with the video

> This is v3 of the same 60s pilot (v1 46/100, v2 61/100 visual).
> Audio/voice intentionally not added yet — score VISUAL ONLY.
>
> Fixes from your v2 feedback:
> 1. Background continuity: courtyard bg now stays for the whole
>    pilot; the 9–11s road-bg flip is gone. Actor positions also
>    travel smoothly across beats (dx ramp) instead of teleporting.
> 2. Biscuit jar slides fully in/out from offscreen with tilt and
>    settle (26.3–30.9s), no edge pop, with ground shadow.
> 3. Stone handoff arc: arcs from ground into Arif's hand
>    (16.8–17.55s), held, tossed in an arc to Puchu with bounce and
>    roll to rest (21.55–24.4s), stays on ground after.
> 4. Fall 39–41s rebuilt: slip, airborne bent elbows/knees, impact
>    squash (sy 0.82 / sx 1.14), settle wobble over 2.6s instead of
>    a stiff plank hold.
> 5. Arm/leg articulation: secondary elbow/knee/hand/foot lag
>    (follow-through from upper-joint velocity) on every motion;
>    walk/run/idle elbows now swing instead of constant angles.
> 6. Expression timing: neutral lead-in before reactions (listener
>    ~0.8s, speaker ~0.35s) and neutral lead-out; Puchu rests
>    neutral instead of holding big faces to the cut.
> 7. Keep-alive: breathing, weight sway, head micro-motion, ear and
>    tail secondary, arm micro-motion on all holds.
> 8. Dynamic shadows: actor shadows lean with body mass, widen/
>    darken under crouch/fall press, shrink/fade airborne; stone,
>    jar and ball have ground shadows tracking their arcs.
> 9. Ball continuity: hidden whole search, rolls/bounces in from
>    the right after the fall (40.7s), arcs to Puchu on the throw,
>    bounce/roll to rest and stays to the end (no hand teleport).
>
> Pipeline unchanged: scene JSON -> Python FK rig (synfig/rig.py,
> motions.py 30 motions, generate.py) -> Synfig .sif -> Synfig CLI
> transparent PNG 1280x720 24fps on InstaBox -> Remotion composite
> (bg, FX, Bangla karaoke subtitles).
>
> Please: (1) score visual only /100 with breakdown, (2) verify the
> v2 flaws at timestamps (bg flip 9–11, jar pop, stone, stiff fall
> 39–41, stiff arms, Puchu expression timing, dead holds, shadows),
> (3) remaining flaws by severity with timestamps, (4) what is
> still needed for 90+ visual, priority order, Synfig/Remotion
> specific. Be strict; validate at 2fps and retract uncertain claims.
