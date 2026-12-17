#!/usr/bin/env python3
"""make_episode_3d.py — one command: episode script -> final 3D MP4s (plan 3.1 / 3.4).

    python pipeline/make_episode_3d.py episodes/pilot-3d \
        [--cuts reel,yt] [--blender PATH] [--samples 16] [--percent 100] \
        [--whisper] [--fonts-dir DIR] [--skip-render] [--promote vNNN]

Episode folder: script.json (+ audio-src/ with the real AI Studio WAVs:
Puchu=Zephyr, Arif=Puck, Ma=Sulafat). Each run builds a NEW version folder
episodes/<ep>/build/vNNN/ (never overwrites an older one — fallback rule):
  audio/                     gen-audio WAVs + manifest + envelopes (+ rhubarb cues)
  reel/  (720x1280, FB Reel)  yt/ (1280x720, YouTube cut)
     script.json shot-list.json timeline.json subs.ass master.wav
     render/ (frames, video_only.mp4, render.log, qc_tracks.json)
     final.mp4 thumbnail.png qc-report.md contact-sheet.png muted-pass.md GEMINI-REQUEST.md
  BUILD.md                   what ran, what failed, timings
Lines with "only": "yt" appear only in the YouTube cut ("only": "reel" the
opposite), so the landscape cut can be longer.

Steps reuse the 2D tools unchanged: gen-audio.mjs, rhubarb.py, make-shotlist.py,
mix-audio.py (-16 LUFS). Render: Blender Eevee on the Home PC / InstaBox.
POSTING IS PAUSED: this only writes files; it never uploads or schedules.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

for _k, _v in {'DO_NOT_TRACK': '1', 'DOTNET_CLI_TELEMETRY_OPTOUT': '1',
               'POWERSHELL_TELEMETRY_OPTOUT': '1', 'AZURE_CORE_COLLECT_TELEMETRY': '0',
               'HF_HUB_DISABLE_TELEMETRY': '1', 'REMOTION_TELEMETRY_DISABLED': '1'}.items():
    os.environ.setdefault(_k, _v)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, 'cartoon', 'tools')
sys.path.insert(0, HERE)
import build_timeline  # noqa: E402
import subtitles_3d  # noqa: E402

CUTS = {'reel': 'vertical', 'yt': 'landscape'}
LOG = []


def say(msg):
    line = time.strftime('%H:%M:%S ') + msg
    print(line, flush=True)
    LOG.append(line)


def run(cmd, cwd=None, check=True):
    say('$ ' + ' '.join(f'"{c}"' if ' ' in str(c) else str(c) for c in cmd))
    r = subprocess.run([str(c) for c in cmd], cwd=cwd)
    if check and r.returncode != 0:
        raise SystemExit(f'step failed ({r.returncode}): {cmd[0]} {cmd[1] if len(cmd) > 1 else ""}')
    return r.returncode


def next_version(build_root):
    os.makedirs(build_root, exist_ok=True)
    nums = [int(d[1:]) for d in os.listdir(build_root) if d.startswith('v') and d[1:].isdigit()]
    return f'v{(max(nums) + 1) if nums else 1:03d}'


def find_blender(arg):
    for c in (arg, os.environ.get('BLENDER'), shutil.which('blender'),
              r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe', '/opt/blender/blender'):
        if c and os.path.exists(c):
            return c
    return None


def ffsub_path(p):
    """Path escaped for ffmpeg's subtitles filter (Windows drive colon)."""
    p = os.path.abspath(p).replace('\\', '/')
    return p.replace(':', '\\:').replace("'", "\\'")


def main():
    ap = argparse.ArgumentParser(description='Build a 3D episode from its script (files only, never posts).')
    ap.add_argument('episode_dir')
    ap.add_argument('--cuts', default='reel,yt')
    ap.add_argument('--blender')
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--percent', type=int, default=100)
    ap.add_argument('--whisper', action='store_true', help='word timings via faster-whisper (optional)')
    ap.add_argument('--fonts-dir', help='folder with a Bangla font (Noto Sans Bengali) for libass')
    ap.add_argument('--font', default='Noto Sans Bengali' if os.name != 'nt' else 'Nirmala UI')
    ap.add_argument('--skip-render', action='store_true', help='stop after timeline + subtitles (dry run)')
    ap.add_argument('--style', choices=('toon', 'soft'), default=None,
                    help='render look: toon (approved cel + ink) or soft (smooth film look); default toon')
    ap.add_argument('--version', help='resume an existing version folder instead of a new one')
    ap.add_argument('--promote', help='mark build/vNNN as best (fallback) and exit')
    a = ap.parse_args()
    if a.style:
        os.environ['CARTOON_STYLE'] = a.style   # read by blender/common.py in the render step

    ep = os.path.abspath(a.episode_dir)
    build_root = os.path.join(ep, 'build')
    if a.promote:
        if not os.path.isdir(os.path.join(build_root, a.promote)):
            raise SystemExit(f'no such version {a.promote}')
        with open(os.path.join(build_root, 'best.txt'), 'w', encoding='utf-8') as fh:
            fh.write(a.promote + '\n')
        print(f'best = {a.promote}')
        return 0
    script_path = os.path.join(ep, 'script.json')
    script = json.load(open(script_path, encoding='utf-8'))
    ver = a.version or next_version(build_root)
    vdir = os.path.join(build_root, ver)
    os.makedirs(vdir, exist_ok=True)
    say(f'episode {os.path.basename(ep)} -> {vdir}')
    t_start = time.time()

    # 1. per-line audio (whole script once; cuts reference the same WAVs) ----------
    audio = os.path.join(vdir, 'audio')
    src = os.path.join(ep, 'audio-src')
    if not os.path.exists(os.path.join(audio, 'manifest.json')):
        cmd = ['node', os.path.join(TOOLS, 'gen-audio.mjs'), script_path, '--out', audio]
        if os.path.isdir(src):
            cmd += ['--src', src]
        run(cmd)
        run([sys.executable, os.path.join(TOOLS, 'rhubarb.py'), audio], check=False)
    manifest = json.load(open(os.path.join(audio, 'manifest.json'), encoding='utf-8'))['lines']
    ph = sum(1 for m in manifest if m.get('placeholder') and str(m.get('text') or '').strip())
    if ph:
        say(f'WARNING: {ph} placeholder line(s) — build is for testing only, not publishable')

    lines = script['lines']
    blender = None if a.skip_render else find_blender(a.blender)
    if not a.skip_render and not blender:
        raise SystemExit('Blender not found: pass --blender or set BLENDER (render on Home PC / InstaBox)')
    results = {}
    for cut in [c.strip() for c in a.cuts.split(',') if c.strip()]:
        aspect = CUTS[cut]
        cdir = os.path.join(vdir, cut)
        os.makedirs(cdir, exist_ok=True)
        say(f'--- cut {cut} ({aspect}) ---')
        # 2. filtered script with explicit WAV names --------------------------------
        keep = []
        for i, ln in enumerate(lines):
            only = ln.get('only')
            if only and only != cut:
                continue
            ln2 = dict(ln)
            if i < len(manifest):
                ln2['file'] = manifest[i]['file']
            keep.append(ln2)
        cut_script = dict(script, lines=keep)
        cs_path = os.path.join(cdir, 'script.json')
        json.dump(cut_script, open(cs_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        # 3. shot list from real audio durations (2D auto-director) ------------------
        sl = os.path.join(cdir, 'shot-list.json')
        run([sys.executable, os.path.join(TOOLS, 'make-shotlist.py'), cs_path, '--audio-dir', audio,
             '--out', sl])
        # 4. timeline ---------------------------------------------------------------
        tl = build_timeline.build(cut_script, json.load(open(sl, encoding='utf-8')), audio, cut)
        tl_path = os.path.join(cdir, 'timeline.json')
        json.dump(tl, open(tl_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        say(f'timeline {tl["duration"]:.2f}s, {len(tl["shots"])} shots; warnings: {len(tl["warnings"])}')
        for w in tl['warnings']:
            say('  WARNING ' + w)
        # 5. subtitles --------------------------------------------------------------
        ass = os.path.join(cdir, 'subs.ass')
        with open(ass, 'w', encoding='utf-8-sig') as fh:
            fh.write(subtitles_3d.build_ass(tl, aspect, a.font, audio, a.whisper))
        if a.skip_render:
            results[cut] = 'timeline + subtitles only (--skip-render)'
            continue
        # 6. render (resumable) -----------------------------------------------------
        rdir = os.path.join(cdir, 'render')
        run([blender, '-b', '--factory-startup', '--offline-mode', '--python-exit-code', '1',
             '-P', os.path.join(ROOT, 'blender', 'render_episode.py'), '--',
             '--timeline', tl_path, '--aspect', aspect, '--out', rdir,
             '--samples', str(a.samples), '--percent', str(a.percent), '--qc-tracks'])
        video = os.path.join(rdir, 'video_only.mp4')
        if not os.path.exists(video):
            raise SystemExit(f'render incomplete: {video} missing (re-run with --version {ver} to resume)')
        # 7. audio mix (-16 LUFS) ---------------------------------------------------
        master = os.path.join(cdir, 'master.wav')
        run([sys.executable, os.path.join(TOOLS, 'mix-audio.py'), '--shot-list', sl, '--audio-dir', audio,
             '--out', master])
        # 8. final: video + master (padded to the outro tail) + burned karaoke subs --
        final = os.path.join(cdir, 'final.mp4')
        vf = f"subtitles='{ffsub_path(ass)}'"
        if a.fonts_dir:
            vf += f":fontsdir='{ffsub_path(a.fonts_dir)}'"
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-i', master,
             '-filter_complex', f'[0:v]{vf}[v];[1:a]apad[a]', '-map', '[v]', '-map', '[a]',
             '-t', f'{tl["duration"]:.3f}', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
             '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', final])
        # 9. thumbnail: punchline frame (or the middle) + series title ------------------
        pl = next((l for l in tl['lines'] if l.get('punchline')), None)
        t_thumb = (pl['start'] + min(0.8, pl['duration'] / 2)) if pl else tl['duration'] / 2
        thumb_ass = os.path.join(cdir, 'thumb.ass')
        head, (W, H) = subtitles_3d.header(aspect, a.font)
        with open(thumb_ass, 'w', encoding='utf-8-sig') as fh:
            fh.write(head + f'Dialogue: 0,0:00:00.00,0:00:10.00,Title,,0,0,0,,'
                     f'{{\\pos({W // 2},{int(H * 0.14)})}}{subtitles_3d.esc(tl.get("title") or tl["series"])}\n')
        vf2 = f"subtitles='{ffsub_path(thumb_ass)}'" + (f":fontsdir='{ffsub_path(a.fonts_dir)}'" if a.fonts_dir else '')
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t_thumb:.3f}', '-i', video,
             '-frames:v', '1', '-vf', vf2, os.path.join(cdir, 'thumbnail.png')])
        # 10. QC ----------------------------------------------------------------------
        rc = run([sys.executable, os.path.join(HERE, 'qc_3d.py'), '--cut-dir', cdir, '--aspect', aspect],
                 check=False)
        results[cut] = 'QC PASS (manual items still to check)' if rc == 0 else 'QC has FAIL items — see qc-report.md'

    with open(os.path.join(vdir, 'BUILD.md'), 'w', encoding='utf-8') as fh:
        fh.write(f'# Build {ver}\n\n' + '\n'.join(f'- {k}: {v}' for k, v in results.items())
                 + f'\n- total {time.time() - t_start:.0f}s\n- placeholders: {ph}\n'
                 + '- posting: PAUSED (files only)\n\n```\n' + '\n'.join(LOG) + '\n```\n')
    say(f'done {ver}: ' + json.dumps(results, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
