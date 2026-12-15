# Acting beats → shot timeline (+ Synfig compositing)

Intent-level direction instead of hand-writing shot-list mechanics.
A beat says *how to act*; the compiler lowers it to the engine timeline.

```
episode.acting.json ──validate-acting.py──► ok?
                    └─compile-acting.py──► engine/episodes/<ep>/shot-list.json
                                            └─ render.mjs (Remotion) as usual
```

```sh
python3 tools/validate-acting.py acting/example.acting.json
python3 tools/compile-acting.py acting/example.acting.json \
    -o engine/episodes/<ep>/shot-list.json --validate-shotlist
```

Schema: `acting-beats.schema.json` (enums mirror `tools/acting.py`;
`tools/tests/test_acting.py` asserts they stay in sync).
Example: `example.acting.json` (its Synfig frames must be rendered
first — see below — so `--validate-shotlist` on the raw example
reports the missing `clips/puchu-chase/` frames; that is expected).

## Beat fields

Required: `id`, `dur`, `actor`, `intent`, `emotion{primary,intensity}`.
Top level: `version:1`, `bg` (default), `cast{id:{img,x,y,h,…}}`,
optional `fps/width/height` (24/1280/720).

| Field | Values (see schema) | Compiles to |
|---|---|---|
| `intent` | establish explain ask tease boast warn plead realize react punchline chase celebrate apologize scheme comfort refuse | camera preset (establish/celebrate→wide, chase→pan, punchline/realize→closeup, react→medium on listener, else medium on actor) |
| `emotion` | engine emotions + `intensity` 0–1, optional `secondary` | actor `emotion`, auto FX (shocked→stars, angry/scared→steam, laughing/excited→sparkle, confused→question, dizzy→stars, crying→tears; explicit `fx:[]` = none), `expressionTemplate` sprite |
| `body` | `action` (engine anim), `posture`, `facing`, `energy`, `toX` | `anim` (`walk/run/sneak/jump:toX`), flip, position continuity into later beats |
| `upper` | `gesture`, `hand`, `intensity` | `bodyPose` joint angles when cast/beat `bodyRig:true` |
| `head` | `tiltDeg/pitchDeg/turnDeg`, `motion`, `lookAt` | `bodyPose.head` (tilt); rest preserved in `acting` metadata |
| `face` | `brow`, `mouth`, `cheeks` | preserved in `acting` metadata (Synfig/QA) |
| `eyes` | `gaze`, `eyelids`, `blink` | preserved in `acting` metadata |
| `listener` | `actor`, `reaction`, `emotion`, `intensity`, `delaySec`, `toX` | reaction anim/emotion; beat **split at delaySec** so reaction starts late |
| `dialogue` | `speaker,text,files,dur` | shot dialogue; across a split it continues via `startOffset`/`continues` (envelope + karaoke do not restart) |
| `camera/fx/sfx/props/hook/bg/actors` | as shot-list | explicit values always win over auto |

Continuity: cast positions persist across beats; `body.toX` /
`listener.toX` move them. A split mid-walk interpolates the start x
(no teleport). Every compiled shot carries `beatId` + `acting`
(intent/emotion/listener) and the primary actor carries the full
`acting` direction — renderer ignores it, Synfig generation and QA
read it. Validator warnings (non-blocking): beat > 6s, intensity
≥ 0.9 with neutral eyes.

## Synfig compositing (Remotion)

Per beat (or per hand-written shot): `synfig` with exactly one of
`sequence` (transparent PNGs, preferred) or `videoClip` (alpha
webm/mov). Files live under `engine/public/` (staticFile root),
convention `engine/public/clips/<name>/frame-0001.png…`:

```json
"synfig": {"mode": "overlay",
  "sequence": {"pattern": "clips/puchu-chase/frame-{frame}.png",
               "fps": 24, "frames": 72, "startFrame": 1, "loop": false},
  "x": 640, "y": 360, "w": 1280, "h": 720, "opacity": 1}
```

`pattern` accepts `{frame}` (→ `0001`) or `%04d`/`%d`. Past the last
frame the layer holds it unless `loop:true`. Render Synfig with alpha
(e.g. PNG sequence target) at stage size; place/scale via `x/y/w/h`
(centre-based stage px).

Modes — layer order is always **camera → … → FX → hook → subtitles**:

- `overlay` (default): bg → props/FX → actors → **Synfig** → fg props
  → flower FX, all inside the camera transform; hook/subtitles over.
- `replace-actors`: bg → **Synfig** → FX (mid actors/props hidden),
  fg props over, inside camera.
- `full-frame`: **Synfig** fills the frame inside camera, FX over;
  no bg/fg.

A listener split does not restart the sequence: the compiler adds
`startFrom` to the second span. `validate-shotlist.py` checks the
first/last sequence frames (or clip) exist in `engine/public/` or
`assets-library/`.

Plain `videoClip` shots: FX/hook/subtitles now render over the clip;
set `videoClip.applyCamera:true` (compiler does) to also apply the
shot camera. Legacy clips without it keep full-frame behaviour.

Proof still (synthetic transparent sequence over stage, speed FX +
hook + karaoke over it, camera pan applied): `proof-synfig-overlay.jpg`.
