# Gemini feedback request — pilot v2 (visual only)

Upload: `pilot-v2.mp4` to chat https://gemini.google.com/app/9f98041f67eaa4dd
(Home Laptop, Windows B). Audio is intentionally NOT added yet —
Tanvir said fix video first, audio later. Ask Gemini to score
VISUAL ONLY and ignore audio/voice/lip-sync-to-voice.

## Message to send with the video

> This is v2 of the same 60s pilot you scored 46/100. Audio/voice is
> intentionally not added yet (owner's instruction: fix video first,
> audio later) — please score VISUAL ONLY, do not penalize missing
> voice/audio.
>
> What we changed based on your feedback:
> 1. Root cause of ghost limbs found in our part art: Puchu's body
>    layer had both front legs+paws baked in, Arif's torso had sleeve/
>    arm stubs and shorts baked in, upperArm was only a sleeve
>    triangle, Puchu's head had chest+a paw baked in, ears duplicated.
>    We recut clean part art v2 (tools/make-parts-v2.py): legless belly
>    body, sleeveless torso, full arm/leg parts, rotation-invariant
>    joint caps centred on pivots.
> 2. Ball is now HIDDEN for the whole search; it rolls in at 40.2s
>    after the fall, Arif picks it up at 42.2s.
> 3. Stone prop is in Arif's hand 15–22.2s, then drops.
> 4. Frozen face fixed: mouthless head base + expression overlays
>    (happy/talk/talk2/laugh/shocked/confused/sad/angry/sleep/wince/
>    blink) switched instantly with constant interpolation (no
>    crossfade ghosting); speaker mouth cycles talk/talk2; blink
>    every ~2.9s.
> 5. Joint clamps per joint (no backward forearm, no scissoring),
>    intensity 1.05 -> 0.92, segment blend 0.15 -> 0.22s,
>    anticipation squash before jump/fall/throw/kick, landing squash.
> 6. Keep-alive: breathing, head micro-motion, Puchu tail sway.
> 7. Contact shadows follow each actor, shrink/fade when airborne.
> 8. Biscuit jar slides in/out instead of popping.
> 9. Camera locked wide (no punch-in/pan/shake scale jumps).
>
> Pipeline (unchanged structure): scene JSON -> Python FK rig
> (synfig/rig.py, motions.py 30 motions, generate.py) -> waypoint-
> baked Synfig .sif -> Synfig CLI transparent PNG sequence 1280x720
> 24fps on InstaBox -> Remotion composite (bg, FX, Bangla karaoke
> subtitles) -> ffmpeg mux with placeholder BGM/SFX only.
>
> Please: (1) score visual only /100 with breakdown, (2) verify each
> of your previous must-fixes at timestamps (ghost limbs 0:36/0:42,
> ball visibility, frozen face, stone, shadows, jar pop), (3) list
> remaining flaws by severity with timestamps, (4) what specifically
> is still needed to reach 90+ visual, in priority order with
> Synfig/Remotion-specific fixes. Be strict; validate your own
> claims at 2fps like last time and retract anything uncertain.

## Code structure to share if Gemini asks

- `synfig/rig.py` FK, `synfig/motions.py`+`motions.json` 30 motions,
  `synfig/generate.py` scene->.sif (clamps, keep-alive, anticipation,
  face amount switches, prop visible/path/attach/follow_actor),
  `synfig/preview.py` PIL frame-check renderer (same math).
- `tools/make-parts-v2.py` clean parts + face overlays + stone/shadow.
- `episodes/pilot-synfig/make_pilot.py` beat table -> acting+scene.
- Engine: `engine/src/Episode.tsx`, `SynfigLayer.tsx`, `Subtitle.tsx`.
