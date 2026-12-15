# Gemini feedback request — pilot v6 (visual only)

Upload: `pilot-v6.mp4` via Tanvir's given Google account (cloud,
same logged-in Gemini tab — do not close/relogin), NOT Home Laptop.
Audio intentionally NOT added yet — fix video first, audio later.
Score VISUAL ONLY, ignore voice/audio.

## Message to send with the video

> This is v6 of the same 60s pilot (v1 46, v2 61, v3 66, v4 73,
> v5 71 visual — regression). Audio/voice intentionally not added
> yet — score VISUAL ONLY.
>
> Fixes from your v5 feedback (all in the shared engine/motion
> library, so future episodes inherit them):
> 1. Streak/smear artifacts removed: speed-line FX wedges gone from
>    chase (9s) and throw (42.5s) beats; shared Fx speed lines are
>    now faint/thin; spin squash floor raised (sx never below 0.55)
>    so Puchu never smear-thins at 36s.
> 2. Fall arms DROP to the ground within ~5 frames of impact
>    (upperArm 150° -> 30° by 40.45s) and stay down, not held raised.
> 3. Ball entry is now visible, slower, larger hops: in from right
>    edge 39.9s, apexes y455 -> 505 -> 560 -> 600, lands 42.55s,
>    then throw arc to Puchu.
> 4. Expression mid-beat changes every beat (expr -> neutral ->
>    alt/echo); Puchu's soft omega neutral mouth leads early beats
>    and is her mid-beat alt — no toothy hold.
> 5. Stronger elbow bend (22° + 0.38×upper-arm raise) and stronger
>    dynamic shadows (lying stretch, jump shrink/pale).
>
> Pipeline unchanged: scene JSON -> Python FK rig -> Synfig .sif ->
> Synfig CLI transparent PNG 1280x720 24fps on InstaBox -> Remotion
> composite (bg, FX, Bangla karaoke subtitles).
>
> Please: (1) score visual only /100 with breakdown, (2) verify v5
> flaws at timestamps (streaks 9/36/42.5, fall arm 40-42, ball
> entry 39.9-42.55, expression holds, elbow/shadow), (3) remaining
> flaws by severity with timestamps, (4) what is still needed for
> 90+ visual, priority order, Synfig/Remotion specific. Be strict;
> validate at 2fps and retract uncertain claims.
