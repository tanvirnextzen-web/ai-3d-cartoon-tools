# Director tools — auto-shotlist, validation, one-command pipeline

ROADMAP Phase 4 (auto-director) + 5.1/5.2 (render benchmark, one-command
CLI). Phase 3 audio tools (`gen-audio.mjs`, `rhubarb.py`, `mix-audio.py`)
are documented in their own headers; this file covers the director layer
that sits on top of them. All scripts set telemetry opt-out env vars.

## The short version

```bash
cd cartoon/engine
npm run make-episode -- yt03 --script ../episodes/yt03/script.json \
    --src-audio ../episodes/yt03/wavs --mode preview --seconds 12
# check engine/episodes/yt03/preview.mp4 + thumbnail.png, then:
npm run make-episode -- yt03 --mode full
npm run benchmark            # 12s yt02 preview, timed -> preview/benchmark.md
```

## script.json (input)

```jsonc
{ "title": "হাতের পাঁচ", "fps": 24, "width": 1280, "height": 720,
  "bg": "bg-uthan",                       // default scene background
  "lines": [
    {"speaker": "rasel", "text": "...", "emotion": "teasing",
     "hook": "রাসেলের হাতে কী লুকানো?!"},
    {"speaker": "puchu", "text": "...", "emotion": "shocked",
     "punchline": true},
    {"speaker": "karim", "text": "...", "bg": "bg-chadokan",
     "sceneStart": true}
  ]}
```

Per line, all optional except `speaker`/`text`: `emotion`, `bg` (sticky —
stays until another line changes it), `sceneStart`, `punchline`, `hook`,
`actionDur` (minimum shot length; a text-less line is a pure action beat
of this length), `files`/`file` (explicit WAV names), and full overrides
`actors`, `camera`, `props`, `fx`, `sfx` — explicit values are preserved
verbatim, the auto-director only fills what is missing. A bare JSON array
of lines also works. Speakers: arif, puchu, rasel, karim(-chacha), ma,
mitu, mini, bhulu, rahim-dadu, both (duet outro).

## tools/make-shotlist.py (4.1)

```bash
python3 tools/make-shotlist.py script.json --audio-dir DIR \
    --out engine/episodes/yt03/shot-list.json [--pad 0.25] \
    [--establishing 1.5] [--allow-missing-audio]
```

Audio per line, first hit wins: explicit `files` → `manifest.json`
(gen-audio output) → numbered `001_<speaker>.wav` → per-speaker counter
`rasel-1.wav` (yt02 v3 style; `both` takes the next puchu+arif pair).
Durations are ffprobe-exact; shot = dialogue + 0.25s pad. Missing WAV
with `--audio-dir` is a hard error unless `--allow-missing-audio`
(estimates from text length). No `--audio-dir` = estimate everything.

Auto-director rules:

| situation | camera | extras |
|---|---|---|
| scene start / bg change | wide establishing, 1.5s, no dialogue | whoosh.wav |
| normal dialogue | medium, centred near speaker | — |
| punchline | closeup | boing.wav + stars fx |
| angry / frustrated | closeup + shakeAmp 6 | record-scratch.wav + steam fx |
| shocked / scared | closeup + shakeAmp 6 | gasp.wav + question fx |
| confused | medium | pop.wav + question fx |
| laughing | medium | boing.wav + sparkle fx |
| happy / excited | medium | sparkle.wav + sparkle fx |
| sad / crying | medium | sad-trombone.wav + tears fx |
| dizzy | medium | slide-whistle-updown.wav + birds fx |

SFX cues are only injected if the file exists in `assets-library/sfx/`
(verified at runtime). Default staging: arif left, puchu middle, guest
speaker right, sprites checked against `assets-library/characters/`;
listeners react `shocked` to angry/shocked speakers. Camera moves are
presets (`wide|medium|closeup|pan|shake`, see `engine/src/Camera.tsx`) —
zoom, never character scaling.

## tools/validate-shotlist.py (4.2)

```bash
python3 tools/validate-shotlist.py engine/episodes/yt03/shot-list.json \
    --audio-dir engine/episodes/yt03/audio [--strict] [--json]
```

Errors (exit 1): missing/wrong-typed required fields, overlapping or
non-monotonic starts, `totalDur` ≠ sum of shot durations, unknown camera
preset, missing bg/sprite/prop/sfx/dialogue files, dialogue longer than
its shot. Warnings (exit 0 unless `--strict`): unknown anim/emotion/fx/
speaker, off-stage coordinates, zoom outside 0.4–3.0, gaps between
shots, fps ≠ 24. Run it before every render — make-episode does.

## tools/make-episode.mjs (5.2)

```bash
node tools/make-episode.mjs <episode> [--script PATH] [--src-audio DIR]
    [--mode preview|full|audio-only|dry-run] [--seconds N]
    [--skip gen-audio,rhubarb,shotlist,validate,mix,render,thumbnail]
    [--keep-shotlist] [--benchmark]
```

Pipeline: gen-audio → rhubarb → make-shotlist → validate → mix-audio →
render → thumbnail, all inside `engine/episodes/<episode>/`
(`audio/`, `shot-list.json`, `envelopes.json`, `audio-mix.wav`,
`preview.mp4` or `video-only.mp4` + `<episode>-final.mp4` muxed,
`thumbnail.png` via ffmpeg frame, engine-still fallback). Script is
auto-found at `engine/episodes/<ep>/script.json` or
`episodes/<ep>/script.json`; with no script it reuses the existing
shot-list/audio (yt02 works as-is). A missing tool = that step is
skipped with a clear message; a failing step stops the pipeline.
`--mode dry-run` prints the exact commands and writes nothing.
Measured on yt02 audio: gen-audio 15s, **rhubarb 485s for 17 lines**
(~28s/line — use `--skip rhubarb` for previews; envelope lip-sync is
the default anyway), mix 19s, 4s preview render 61s.
Note: with a script present the shot-list is regenerated — pass
`--keep-shotlist` to preserve hand-tuned shots.

## tools/benchmark.mjs (5.1)

```bash
node tools/benchmark.mjs [--episode yt02] [--seconds 12] [--scale 0.5]
```

Times a preview slice through `engine/render.mjs` (concurrency 50% of
cores, `--gl=angle`, crf 20) and writes `engine/preview/benchmark.json`
+ `benchmark.md`: wall/render time, sec-per-frame, extrapolated
full-episode time at preview scale and full res, next to the prior v3
figure (51 min / 106s @30fps, labelled prior/unverified). Never renders
a full episode. Latest measured numbers live in `benchmark.md`.
