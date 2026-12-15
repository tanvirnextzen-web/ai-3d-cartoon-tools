# Cartoon Engine — shared Remotion pro-motion engine

Phase 2 of `../ROADMAP.md`: the yt02 v3 monolith
(`episodes/yt02-hater-panch/v3/remotion/src/Yt02V3.tsx`) refactored into
reusable components. **A new episode is only a `shot-list.json`** (plus its
`envelopes.json`) — no React code per episode.

## Layout

```
engine/
  src/
    types.ts          shot-list schema types (Actor, Shot, CameraSpec, ...)
    Stage.tsx         3-layer depth: background -> mid -> foreground, parallax
    Camera.tsx        wide/medium/closeup/pan/shake presets + zoom interpolation
    CharacterRig.tsx  spring squash & stretch, blink, ground shadow,
                      mouth shape A-X (phoneme or envelope amp), expression swap
    Subtitle.tsx      bottom safe-area Bangla karaoke
    Fx.tsx            dust/speed/stars/sparkle/steam/birds/question/mud/tears/paw...
    Episode.tsx       generic composition: props {shotData, envelopes}
    SynfigLayer.tsx   Synfig transparent PNG sequence / alpha clip layer,
                      inside camera, under fg/FX/hook/subtitles (../acting/)
    Root.tsx          calculateMetadata: duration/fps/width/height from shot-list
    index.ts          registerRoot
  episodes/
    yt02/shot-list.json   ported from v3, fps set to 24
    yt02/envelopes.json   copied from v3 (30fps RMS arrays, see below)
  public/             characters/backgrounds/props/effects -> symlinks into
                      ../assets-library; NotoSansBengali-Bold.ttf copied
  render.mjs          CLI renderer (below)
  preview/            QA stills + preview mp4
  node_modules -> ../../node_modules (shared video-tools install)
```

Acting-level authoring: write beats (intent/emotion/body/upper/head/
face/eyes/listener) and compile to a shot-list — see `../acting/README.md`
(`tools/compile-acting.py`, schema `../acting/acting-beats.schema.json`).

## Make a new episode

1. `mkdir episodes/yt03` and drop in:
   - `shot-list.json` — schema in `src/types.ts`; working example
     `episodes/yt02/shot-list.json` (also `../episodes/yt02-hater-panch/v3/SHOT-LIST-SCHEMA.md`).
     Set `"fps": 24`, `width`, `height`, `totalDur`, and the `shots[]` timeline.
   - `envelopes.json` — `{fps, envelopes: {"<line>.wav": [rms, ...]}}` for lip-sync.
2. Make sure every referenced sprite exists under `../assets-library/`
   (`characters/<img>.png`, `backgrounds/<bg>.png`, prop paths as written).
3. Render: `node render.mjs yt03 --mode preview` → check → `node render.mjs yt03`.

No code changes. `Root.tsx` derives duration/fps/size from the shot-list
via `calculateMetadata`; `render.mjs` passes the episode JSON as inputProps.

## Render CLI

```
node render.mjs [episode] [--mode video|preview|stills]
                [--scale 0.5] [--from SEC] [--seconds SEC]
                [--stills name:sec,name:sec] [--out PATH]
                [--concurrency N] [--crf 20]
```

- Defaults: full video, h264, crf 20, `--gl=angle` (chrome-webgl.sh +
  SwiftShader on this VM), concurrency = 50% of `os.cpus()` (2 on the
  4-core VM; override with `--concurrency`). Hardware-accelerated
  encoding is not used: Remotion disables it when `crf` is set.
- `--mode preview`: first `--seconds` (default 12) at `--scale` (default
  0.5) via frameRange → `preview/<episode>-preview.mp4`. QA before final.
- `--mode stills --stills hook:3.2,chadokan:54,punch:97` → `preview/still-*.png`.
- Output is muted video-only; dialogue/BGM/SFX mixing stays in the
  mix-audio step (Phase 3), same as v3.
- npm shortcuts: `npm run preview`, `npm run stills`, `npm run render -- yt02`,
  `npm run studio` (Remotion Studio, defaults to yt02).

## Timing model (24fps, envelope resampling)

Everything is time-based, not frame-count-based, so render fps can change
without retiming animation:

- Shot/actor/fx motion uses seconds (v3's 30fps frame frequencies are
  reproduced via `tSec * 30` internally).
- Envelopes stay at their recorded rate (`envelopes.fps`, yt02 = 30).
  Amplitude lookup is `arr[floor(t * envFps)]` — **no resampling needed**
  for 24fps rendering; the mouth shape at time *t* is the same as at 30fps.
- Multiple `dialogue.files` are sequenced back-to-back (each array's
  length = its duration). v3 only lip-synced `files[0]`.

## Camera presets

Legacy `{zoomFrom, zoomTo, cx, cy}` works unchanged. Or use a preset and
override only what you need:

```jsonc
"camera": {"preset": "closeup", "cx": 760, "cy": 340}
"camera": {"preset": "pan", "panFromX": 420, "panToX": 860}
"camera": {"preset": "shake", "cx": 640, "cy": 400}   // decaying impact shake
```

wide 1.00→1.05 · medium 1.20→1.32 · closeup 1.55→1.68 · pan 1.15 ·
shake 1.30→1.38 + shake. Zoom is a camera move, never character scaling.
Mud/stars fx shots also get impact shake automatically (v3 behaviour).

## Character rig hooks (for Phase 1.3/1.4 packs)

Per actor in the shot-list, all optional:

- `expressionImg` / `expressionImgs: {angry: "characters/arif-angry.png"}`
  — expression sprite swap (falls back to `characters/<img>.png`).
- `mouthImgs: {A: "...", B: "...", ..., X: "..."}` — phoneme mouth sprite
  swap at the face anchor; without it, a CSS mouth is drawn per shape.
- `phoneme: "D"` — force a mouth shape; otherwise derived from envelope
  amplitude (X < 0.08 ≤ B < 0.35 ≤ C < 0.7 ≤ D).
- Spring squash: pop-in on the cut, landing squash on `jump:X`,
  amplitude-driven talk bounce; blink every ~3.5–5.2s; ground shadow
  shrinks/fades as the actor leaves the ground.

## Known limits

- Face anchors (mouth/eyes/skin) exist for arif, puchu, rasel,
  karim-chacha only; other characters get no CSS mouth/blink until
  anchors or sprite packs are added in `CharacterRig.tsx` (`FACE` map).
- Fx positions are tuned for the 1280×720 stage (ported as-is from v3);
  a different stage size needs fx coordinates revisited.
- Full-episode render is still CPU-bound on this VM (SwiftShader, no
  GPU): yt02 at 24fps is 2554 frames. Use preview/stills for QA and
  InstaBox/full render only for finals.
- `public/` asset dirs are symlinks into `../assets-library` — moving
  `engine/` without the library breaks asset resolution.
