#!/usr/bin/env python3
"""rhubarb.py — Phase 3.3: Rhubarb Lip Sync mouth cues per dialogue WAV.

Usage:
  python3 tools/rhubarb.py <wav-or-dir> [more wavs...]
          [--out-dir DIR] [--bin PATH] [--recognizer pocketSphinx|phonetic]
          [--extended-shapes G,H]

For each input WAV writes <name>.rhubarb.json (next to the WAV, or in
--out-dir) in Rhubarb's own JSON format:
  {"metadata": {"soundFile": ..., "duration": ...},
   "mouthCues": [{"start": ..., "end": ..., "value": "A".."H"|"X"}, ...]}
by running the bundled binary (tools/bin/rhubarb-1.14.0/rhubarb, override
with --bin or $RHUBARB_BIN) as:  rhubarb -f json --machineReadable -o OUT IN
(--machineReadable only structures its stderr log; stdout/file stay plain.)

FALLBACK: if the binary is missing, fails, or returns invalid JSON, cues are
derived from the RMS amplitude envelope instead (same output format, values
X/B/C/D using the engine's thresholds: X<0.08<=B<0.35<=C<0.7<=D on the
per-file normalised RMS). Every fallback is announced on stderr and in the
summary — check there, the JSON itself keeps Rhubarb's exact shape either way.

Bangla note: Rhubarb's pocketSphinx recognizer is an English phoneme model
(cmudict-en-us). On Bangla dialogue its cues are approximate — timing of
mouth open/close is usable, exact shapes are not. The phonetic recognizer
(--recognizer phonetic) is language-agnostic and may track Bangla better;
compare cue counts/output before trusting either for a final render.
"""
import argparse
import json
import math
import os
import struct
import subprocess
import sys

# Telemetry opt-out (Tanvir 2026-12-13: deny microsoft.com telemetry cards)
os.environ.update({
    'ORT_DISABLE_TELEMETRY':'1', 'DOTNET_CLI_TELEMETRY_OPTOUT': '1', 'POWERSHELL_TELEMETRY_OPTOUT': '1',
    'POWERSHELL_UPDATECHECK': 'Off', 'AZURE_CORE_COLLECT_TELEMETRY': '0',
    'VSCODE_TELEMETRY_DISABLED': '1', 'DO_NOT_TRACK': '1',
    'REMOTION_TELEMETRY_DISABLED': '1', 'HYPERFRAMES_TELEMETRY_DISABLED': '1',
})

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BIN = os.path.join(HERE, 'bin', 'rhubarb-1.14.0', 'rhubarb')
VALID_VALUES = set('ABCDEFGHX')


def probe_duration(path):
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
         '-of', 'csv=p=0', path],
        capture_output=True, text=True, env=os.environ)
    return float(out.stdout.strip())


def run_rhubarb(binary, wav, out_path, recognizer, extended_shapes):
    cmd = [binary, '-f', 'json', '--machineReadable', '-r', recognizer]
    if extended_shapes:
        cmd += ['--extendedShapes', extended_shapes]
    cmd += ['-o', out_path, wav]
    r = subprocess.run(cmd, capture_output=True, text=True, env=os.environ)
    if r.returncode != 0:
        raise RuntimeError(f'exit {r.returncode}: {(r.stderr or r.stdout).strip()[-500:]}')
    with open(out_path, encoding='utf-8') as fh:
        data = json.load(fh)
    cues = data.get('mouthCues')
    if not isinstance(cues, list) or not cues:
        raise RuntimeError('no mouthCues in rhubarb output')
    for cue in cues:
        if cue.get('value') not in VALID_VALUES or not (
                isinstance(cue.get('start'), (int, float))
                and isinstance(cue.get('end'), (int, float))
                and cue['end'] >= cue['start']):
            raise RuntimeError(f'invalid cue {cue!r}')
    return data


def rms_fallback_cues(wav, duration, fps=24):
    """Amplitude -> X/B/C/D cues, merged, covering [0, duration]."""
    pcm = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '44100',
         '-f', 's16le', '-'],
        capture_output=True, env=os.environ, check=True).stdout
    n = len(pcm) // 2
    samples = struct.unpack(f'<{n}h', pcm[:n * 2]) if n else ()
    per_frame = 44100 / fps
    frames = max(1, math.ceil(n / per_frame)) if n else 1
    rms = []
    for f in range(frames):
        chunk = samples[int(f * per_frame):int((f + 1) * per_frame)]
        rms.append(math.sqrt(sum((s / 32768) ** 2 for s in chunk) / len(chunk))
                   if chunk else 0.0)
    peak = max(rms) if rms else 0.0
    values = []
    for v in rms:
        a = v / peak if peak > 0 else 0.0
        values.append('X' if a < 0.08 else 'B' if a < 0.35 else 'C' if a < 0.7 else 'D')
    cues = []
    for i, value in enumerate(values):
        start = round(i / fps, 3)
        if cues and cues[-1]['value'] == value:
            cues[-1]['end'] = round((i + 1) / fps, 3)
        else:
            cues.append({'start': start, 'end': round((i + 1) / fps, 3), 'value': value})
    if cues:
        cues[-1]['end'] = round(duration, 3)
    else:
        cues = [{'start': 0.0, 'end': round(duration, 3), 'value': 'X'}]
    return {'metadata': {'soundFile': os.path.basename(wav),
                         'duration': round(duration, 3)},
            'mouthCues': cues}


def main():
    ap = argparse.ArgumentParser(description='Rhubarb lip-sync cues per WAV (RMS fallback).')
    ap.add_argument('inputs', nargs='+', help='WAV file(s) and/or directory of WAVs')
    ap.add_argument('--out-dir', help='write .rhubarb.json here (default: next to each WAV)')
    ap.add_argument('--bin', default=os.environ.get('RHUBARB_BIN', DEFAULT_BIN),
                    help=f'rhubarb binary (default {DEFAULT_BIN})')
    ap.add_argument('--recognizer', default='pocketSphinx',
                    choices=['pocketSphinx', 'phonetic'])
    ap.add_argument('--extended-shapes', default=None,
                    help='passed to rhubarb --extendedShapes, e.g. G,H')
    args = ap.parse_args()

    wavs = []
    for inp in args.inputs:
        if os.path.isdir(inp):
            wavs += [os.path.join(inp, f) for f in sorted(os.listdir(inp))
                     if f.lower().endswith('.wav')]
        elif os.path.isfile(inp):
            wavs.append(inp)
        else:
            print(f'ERROR input not found: {inp}', file=sys.stderr)
            return 2
    if not wavs:
        print('ERROR no .wav inputs found', file=sys.stderr)
        return 2
    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
    binary_ok = os.path.isfile(args.bin) and os.access(args.bin, os.X_OK)
    if not binary_ok:
        print(f'WARN rhubarb binary missing/not executable: {args.bin} '
              f'— RMS fallback for every file', file=sys.stderr)

    fallbacks = 0
    for wav in wavs:
        stem = os.path.splitext(os.path.basename(wav))[0]
        out_path = os.path.join(args.out_dir or os.path.dirname(os.path.abspath(wav)),
                                f'{stem}.rhubarb.json')
        duration = probe_duration(wav)
        source = 'rhubarb'
        if binary_ok:
            try:
                data = run_rhubarb(args.bin, wav, out_path,
                                   args.recognizer, args.extended_shapes)
            except Exception as exc:  # binary failed/invalid -> documented fallback
                print(f'WARN {os.path.basename(wav)}: rhubarb failed ({exc}) '
                      f'— RMS fallback', file=sys.stderr)
                data = None
        else:
            data = None
        if data is None:
            source = 'rms-fallback'
            fallbacks += 1
            data = rms_fallback_cues(wav, duration)
            with open(out_path, 'w', encoding='utf-8') as fh:
                json.dump(data, fh, indent=1)
                fh.write('\n')
        cues = data['mouthCues']
        print(f"{os.path.basename(wav)} -> {out_path}  cues={len(cues)}  "
              f"duration={data['metadata'].get('duration', round(duration, 3))}s  via={source}")
    print(f'rhubarb: {len(wavs)} file(s), {fallbacks} RMS fallback(s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
