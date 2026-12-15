#!/usr/bin/env python3
"""mix-audio.py — Phase 3.4: dialogue + SFX + ducked BGM -> loudnorm master.

Generalised from episodes/yt02-hater-panch/v3/mix-audio.py (same gains,
sidechain settings and simultaneous multi-file dialogue as v3).

Usage:
  python3 tools/mix-audio.py --shot-list engine/episodes/yt02/shot-list.json \
      --audio-dir episodes/yt02-hater-panch/v3/audio --out /tmp/yt02-mix.wav
      [--sfx-dir assets-library/sfx] [--bgm FILE|--no-bgm]
      [--ambience FILE|--no-ambience]
      [--video in.mp4 --mux-out out.mp4]
      [--dialogue-vol 1.3] [--bgm-vol 0.16] [--ambience-vol 0.05]

Dialogue: each shot's dialogue.files placed at the shot start (all files of
a shot start together — v3's "both" outro voices overlap; volume 1.3 for a
single file, 1.05 when several share a shot). Files resolve in --audio-dir
by name; failing that, via --audio-dir/manifest.json (gen-audio.mjs output:
matched on sourceFile, then speaker+text, then dialogue.index), so a
numbered 001_rasel.wav directory mixes against an old shot-list unchanged.
SFX: each shot's sfx[] events at start+at with their vol, from --sfx-dir.
BGM/ambience: looped to the episode length; defaults are
<sfx-dir>/bgm-quirky-loop.wav and <sfx-dir>/village-ambience.wav when they
exist. BGM is ducked under dialogue with sidechaincompress
(threshold=0.03 ratio=8 attack=20 release=350, as v3).

Master: two-pass loudnorm I=-16 LUFS, TP=-1.5, LRA=11 (pass 1 measures the
premaster, pass 2 applies with measured_* and linear=true when ffmpeg
accepts it, else dynamic), then alimiter at 0.84 (~-1.5dBFS,
level=false — its default auto-level would boost by 1/limit and undo TP) and 44.1kHz
stereo pcm_s16le. Missing dialogue/SFX files are a hard error listing every
missing file — no silent gaps.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

# Telemetry opt-out (Tanvir 2026-12-13: deny microsoft.com telemetry cards)
os.environ.update({
    'ORT_DISABLE_TELEMETRY':'1', 'DOTNET_CLI_TELEMETRY_OPTOUT': '1', 'POWERSHELL_TELEMETRY_OPTOUT': '1',
    'POWERSHELL_UPDATECHECK': 'Off', 'AZURE_CORE_COLLECT_TELEMETRY': '0',
    'VSCODE_TELEMETRY_DISABLED': '1', 'DO_NOT_TRACK': '1',
    'REMOTION_TELEMETRY_DISABLED': '1', 'HYPERFRAMES_TELEMETRY_DISABLED': '1',
})

HERE = os.path.dirname(os.path.abspath(__file__))
CARTOON = os.path.dirname(HERE)
LOUDNORM = 'loudnorm=I=-16:TP=-1.5:LRA=11'


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, env=os.environ)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:3])}... exited {r.returncode}\n"
                           f"{(r.stderr or '')[-2000:]}")
    return r


def resolve(name, *dirs):
    """name as given, else inside each dir (full name, then basename)."""
    candidates = [name]
    for d in dirs:
        if d:
            candidates += [os.path.join(d, name),
                           os.path.join(d, os.path.basename(name))]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def main():
    ap = argparse.ArgumentParser(description='Mix dialogue+SFX+ducked BGM, loudnorm -16 LUFS.')
    ap.add_argument('--shot-list', required=True)
    ap.add_argument('--audio-dir', required=True, help='dialogue WAV directory')
    ap.add_argument('--sfx-dir', default=os.path.join(CARTOON, 'assets-library', 'sfx'))
    ap.add_argument('--out', required=True, help='master WAV output')
    ap.add_argument('--video', help='video to mux the master onto')
    ap.add_argument('--mux-out', help='muxed mp4 output (requires --video)')
    ap.add_argument('--bgm', help='BGM file (default <sfx-dir>/bgm-quirky-loop.wav if present)')
    ap.add_argument('--no-bgm', action='store_true')
    ap.add_argument('--ambience', help='ambience file (default <sfx-dir>/village-ambience.wav if present)')
    ap.add_argument('--no-ambience', action='store_true')
    ap.add_argument('--dialogue-vol', type=float, default=1.3)
    ap.add_argument('--bgm-vol', type=float, default=0.16)
    ap.add_argument('--ambience-vol', type=float, default=0.05)
    args = ap.parse_args()
    if bool(args.video) != bool(args.mux_out):
        ap.error('--video and --mux-out must be given together')

    with open(args.shot_list, encoding='utf-8') as fh:
        data = json.load(fh)
    shots = data['shots']
    # Shot starts: explicit `start`, else cumulative durations.
    starts, t = [], 0.0
    for s in shots:
        starts.append(float(s.get('start', t)))
        t = starts[-1] + float(s.get('dur', 0))
    total = float(data.get('totalDur') or t)

    # gen-audio manifest mapping (numbered outputs vs old shot-list names).
    manifest = []
    manifest_path = os.path.join(args.audio_dir, 'manifest.json')
    if os.path.isfile(manifest_path):
        with open(manifest_path, encoding='utf-8') as fh:
            manifest = json.load(fh).get('lines', [])

    def dialogue_path(fname, dialogue):
        hit = resolve(fname, args.audio_dir)
        if hit:
            return hit
        for line in manifest:
            if line.get('sourceFile') == os.path.basename(fname):
                return resolve(line['file'], args.audio_dir)
        for line in manifest:
            if (line.get('speaker') == dialogue.get('speaker')
                    and line.get('text') == dialogue.get('text')):
                return resolve(line['file'], args.audio_dir)
        idx = dialogue.get('index')
        if isinstance(idx, int) and 0 <= idx < len(manifest):
            return resolve(manifest[idx]['file'], args.audio_dir)
        return None

    # --- collect inputs -------------------------------------------------------
    inputs, filters = [], []
    dialogue_labels, sfx_labels = [], []
    missing = []

    def add(path, delay, vol, tag):
        i = len(inputs)
        inputs.append((path, False))
        ms = int(round(delay * 1000))
        filters.append(f'[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,'
                       f'volume={vol},adelay={ms}|{ms}[{tag}]')
        return tag

    for si, shot in enumerate(shots):
        dialogue = shot.get('dialogue')
        if dialogue:
            files = dialogue.get('files') or []
            vol = args.dialogue_vol if len(files) <= 1 else 1.05
            for fi, fname in enumerate(files):
                path = dialogue_path(fname, dialogue)
                if path is None:
                    missing.append(f'dialogue shot {si}: {fname} '
                                   f'(not in {args.audio_dir}, no manifest match)')
                else:
                    dialogue_labels.append(
                        add(path, starts[si], vol, f'd{si}_{fi}'))
        for ei, event in enumerate(shot.get('sfx') or []):
            path = resolve(event['file'], args.sfx_dir, args.audio_dir)
            if path is None:
                missing.append(f"sfx shot {si}: {event['file']} (not in {args.sfx_dir})")
            else:
                sfx_labels.append(add(
                    path, starts[si] + float(event.get('at', 0)),
                    float(event.get('vol', event.get('volume', 1.0))), f's{si}_{ei}'))

    def loop_track(explicit, disabled, default_name, vol, tag, duck=False):
        if disabled:
            return None
        path = (resolve(explicit, args.sfx_dir, args.audio_dir) if explicit
                else resolve(default_name, args.sfx_dir))
        if path is None:
            if explicit:
                missing.append(f'{tag}: {explicit} not found')
            return None
        i = len(inputs)
        inputs.append((path, True))  # -stream_loop -1
        filters.append(f'[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,'
                       f'atrim=0:{total},volume={vol}[{tag}raw]')
        return tag

    bgm = loop_track(args.bgm, args.no_bgm, 'bgm-quirky-loop.wav', args.bgm_vol, 'bgm')
    amb = loop_track(args.ambience, args.no_ambience, 'village-ambience.wav',
                     args.ambience_vol, 'amb')

    if missing:
        print('ERROR missing audio files — refusing to mix with silent gaps:',
              file=sys.stderr)
        for m in missing:
            print(f'  {m}', file=sys.stderr)
        return 2
    if not dialogue_labels and not sfx_labels and not bgm and not amb:
        print('ERROR shot-list has no dialogue, sfx, bgm or ambience', file=sys.stderr)
        return 2

    # --- filter graph (v3 topology) ------------------------------------------
    components = []
    if dialogue_labels:
        joined = ''.join(f'[{l}]' for l in dialogue_labels)
        if bgm:
            filters.append(f'{joined}amix=inputs={len(dialogue_labels)}:duration=longest:'
                           f'normalize=0,acompressor=threshold=0.25:ratio=3,'
                           f'asplit=2[dlg][dlgside]')
            filters.append('[bgmraw][dlgside]sidechaincompress=threshold=0.03:'
                           'ratio=8:attack=20:release=350[bgm]')
            components.append('bgm')
        else:
            filters.append(f'{joined}amix=inputs={len(dialogue_labels)}:duration=longest:'
                           f'normalize=0,acompressor=threshold=0.25:ratio=3[dlg]')
        components.insert(0, 'dlg')
    elif bgm:
        filters.append('[bgmraw]anull[bgm]')
        components.append('bgm')
    if sfx_labels:
        joined = ''.join(f'[{l}]' for l in sfx_labels)
        filters.append(f'{joined}amix=inputs={len(sfx_labels)}:duration=longest:'
                       f'normalize=0[sfx]')
        components.append('sfx')
    if amb:
        filters.append('[ambraw]anull[amb]')
        components.append('amb')
    joined = ''.join(f'[{c}]' for c in components)
    filters.append(f'{joined}amix=inputs={len(components)}:duration=longest:normalize=0,'
                   f'atrim=0:{total}[premaster]')

    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='mix-audio-') as tmp:
        premaster = os.path.join(tmp, 'premaster.wav')
        cmd = ['ffmpeg', '-y', '-v', 'error']
        for path, loop in inputs:
            if loop:
                cmd += ['-stream_loop', '-1']
            cmd += ['-i', path]
        cmd += ['-filter_complex', ';'.join(filters), '-map', '[premaster]',
                '-c:a', 'pcm_s16le', premaster]
        run(cmd)

        # Loudnorm pass 1: measure.
        measure = subprocess.run(
            ['ffmpeg', '-i', premaster, '-af', f'{LOUDNORM}:print_format=json',
             '-f', 'null', '-'],
            capture_output=True, text=True, env=os.environ)
        stats = None
        match = re.search(r'\{\s*"input_i".*?\}', measure.stderr, re.S)
        if match:
            try:
                stats = json.loads(match.group(0))
            except json.JSONDecodeError:
                stats = None
        if stats:
            print(f"loudnorm measure: input_i={stats['input_i']} LUFS "
                  f"input_tp={stats['input_tp']} dBTP input_lra={stats['input_lra']}")

        # Pass 2: apply (linear with measured values when possible).
        applied = None
        attempts = []
        if stats:
            attempts.append(
                f"{LOUDNORM}:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
                f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
                f":offset={stats['target_offset']}:linear=true")
        attempts.append(f'{LOUDNORM}:linear=false')
        for af in attempts:
            try:
                run(['ffmpeg', '-y', '-v', 'error', '-i', premaster, '-af',
                     f'{af},aresample=44100,alimiter=limit=0.84:level=false',
                     '-ac', '2', '-c:a', 'pcm_s16le', args.out])
                applied = 'linear (measured)' if 'linear=true' in af else 'dynamic'
                break
            except RuntimeError as exc:
                print(f'WARN loudnorm attempt failed ({af.split(":")[-1]}): {exc}',
                      file=sys.stderr)
        if applied is None:
            print('ERROR loudnorm failed', file=sys.stderr)
            return 1

    print(f'mix-audio: {len(dialogue_labels)} dialogue + {len(sfx_labels)} sfx'
          f'{" + bgm(ducked)" if bgm else ""}{" + ambience" if amb else ""} '
          f'-> {args.out} ({total:.3f}s, loudnorm I=-16 TP=-1.5 {applied}, alimiter 0.84)')

    if args.video:
        mux_dir = os.path.dirname(os.path.abspath(args.mux_out))
        os.makedirs(mux_dir, exist_ok=True)
        run(['ffmpeg', '-y', '-v', 'error', '-i', args.video, '-i', args.out,
             '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
             '-c:a', 'aac', '-b:a', '160k', '-shortest', args.mux_out])
        print(f'mix-audio: muxed {args.video} + {args.out} -> {args.mux_out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
