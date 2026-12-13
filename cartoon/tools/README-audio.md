# Audio tools — Phase 3 (gen-audio / rhubarb / mix-audio)

Per-line dialogue → lip-sync cues → loudnorm master. All paths below are
relative to `cartoon/`. Every script sets the telemetry opt-out env
(`DOTNET_CLI_TELEMETRY_OPTOUT`, `POWERSHELL_TELEMETRY_OPTOUT`,
`AZURE_CORE_COLLECT_TELEMETRY=0`, `DO_NOT_TRACK`, `REMOTION_` /
`HYPERFRAMES_TELEMETRY_DISABLED`, …) for itself and its children.

## 1. `gen-audio.mjs` — per-line WAVs (3.1 + 3.2 silence trim)

```
node tools/gen-audio.mjs <script.json> --out <dir> [--src <dir>] [--fps 24]
```

`script.json` is an array or `{lines: [{speaker, text, emotion?, file?}]}`.
Real AI Studio WAVs are taken from `--src`, matched per line by `file`
first, then numbered naming (`001.wav`, `01_arif.wav`), then speaker-n
(`arif-1.wav` = arif's 1st line), then remaining files in sorted order; a
source is never reused for two lines. Missing source (or missing explicit
`file`) → placeholder silence WAV, duration estimated from text length
(~11 non-space chars/s, clamped 0.8–12s), flagged `placeholder: true` in
`manifest.json` and warned on stderr. Drop the real WAVs into `--src` and
re-run to replace placeholders.

Outputs in `--out`: `001_<speaker>.wav` … (44.1kHz mono, head/tail silence
trimmed with ffmpeg `silenceremove` keeping ~0.05s each end),
`manifest.json` (per-line source, matchedBy, placeholder, ffprobe
duration), and `envelopes.json` (`{fps, normalization, envelopes}` — RMS
per frame at 24fps, per-line normalised by max frame RMS, engine-ready).

## 2. `rhubarb.py` — mouth cues (3.3)

```
python3 tools/rhubarb.py <wav-or-dir> [...] [--out-dir DIR]
        [--bin PATH] [--recognizer pocketSphinx|phonetic] [--extended-shapes G,H]
```

Runs the bundled `tools/bin/rhubarb-1.14.0/rhubarb -f json
--machineReadable` per WAV and writes `<name>.rhubarb.json` next to it (or
in `--out-dir`): `{metadata: {soundFile, duration}, mouthCues: [{start,
end, value}]}`. If the binary is missing/fails/returns invalid JSON, cues
fall back to the RMS envelope (same format, values X/B/C/D at the engine's
0.08/0.35/0.7 thresholds), announced on stderr and in the summary.

**Bangla caveat:** Rhubarb's pocketSphinx recognizer is an English phoneme
model, so on Bangla dialogue cue timing is usable but exact shapes are
approximate. `--recognizer phonetic` is language-agnostic and may track
Bangla better — compare before a final render.

## 3. `mix-audio.py` — master mix (3.4)

```
python3 tools/mix-audio.py --shot-list <shot-list.json> --audio-dir <dir> \
    --out <master.wav> [--sfx-dir assets-library/sfx] \
    [--bgm FILE|--no-bgm] [--ambience FILE|--no-ambience] \
    [--video in.mp4 --mux-out out.mp4]
```

Dialogue (`dialogue.files`, all files of a shot starting together as in
yt02 v3) at shot starts, SFX events at `start+at`, BGM looped and ducked
under dialogue via `sidechaincompress`, ambience looped underneath.
Defaults: BGM `bgm-quirky-loop.wav` and ambience `village-ambience.wav`
from `--sfx-dir` when present; gains as v3 (dialogue 1.3 / 1.05 shared,
BGM 0.16, ambience 0.05; `--dialogue-vol/--bgm-vol/--ambience-vol` to
override). Dialogue files resolve in `--audio-dir` by name, or via its
`manifest.json` (gen-audio numbered outputs matched by `sourceFile`), so
old shot-lists mix against new numbered audio unchanged. Missing
dialogue/SFX files are a hard error listing all of them — no silent gaps.

Master is two-pass `loudnorm` I=-16 LUFS / TP=-1.5 / LRA=11 (measure,
then apply with `measured_*`, linear when possible), `alimiter` 0.84 (`level=false`, else its auto-level undoes TP),
44.1kHz stereo WAV. `--video` + `--mux-out` additionally muxes it onto a
video (stream-copy video, AAC 160k audio).

## Typical flow

```
node tools/gen-audio.mjs episodes/yt03/script.json \
     --src episodes/yt03/audio-src --out episodes/yt03/audio
python3 tools/rhubarb.py episodes/yt03/audio
# … make-shotlist (Phase 4) builds shot-list.json from manifest durations …
python3 tools/mix-audio.py --shot-list engine/episodes/yt03/shot-list.json \
     --audio-dir episodes/yt03/audio --out episodes/yt03/audio-mix.wav \
     --video episodes/yt03/video-only.mp4 --mux-out episodes/yt03/final.mp4
```
