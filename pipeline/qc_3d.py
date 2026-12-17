#!/usr/bin/env python3
"""qc_3d.py — QC report for a rendered 3D cut (plan 3.3).

    python pipeline/qc_3d.py --cut-dir <build/vNNN/reel> [--aspect vertical]

Expects in --cut-dir: timeline.json, final.mp4, subs.ass, render/qc_tracks.json
(from render_episode --qc-tracks), ../audio/manifest.json.
Writes: qc-report.md, contact-sheet.png, muted-pass.md, GEMINI-REQUEST.md

Every item is reported as PASS / FAIL / MANUAL (a person must look) /
UNVERIFIABLE (input missing). Nothing is marked PASS without the file or
measurement that proves it. Gemini feedback is prepared as a request file
to paste by hand: no API calls, no keys, no network.
"""
import argparse
import json
import os
import re
import subprocess
import sys

FPS = 24


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def ffprobe(path):
    r = run(['ffprobe', '-v', 'error', '-show_entries',
             'stream=codec_type,width,height,r_frame_rate:format=duration', '-of', 'json', path])
    return json.loads(r.stdout or '{}')


def loudness(path):
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-filter_complex', 'ebur128', '-f', 'null', '-'])
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else None


def detect(path, filt, key):
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vf', filt, '-an', '-f', 'null', '-'])
    return len(re.findall(key, r.stderr))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cut-dir', required=True)
    ap.add_argument('--aspect', default='vertical')
    a = ap.parse_args()
    d = os.path.abspath(a.cut_dir)
    P = lambda *x: os.path.join(d, *x)  # noqa: E731
    res = []

    def item(status, name, detail=''):
        res.append((status, name, detail))

    tl = json.load(open(P('timeline.json'), encoding='utf-8')) if os.path.exists(P('timeline.json')) else None
    final = P('final.mp4')
    if not tl:
        item('FAIL', 'timeline.json present', 'missing')
        write(d, res, [])
        return 1
    want = (720, 1280) if a.aspect == 'vertical' else (1280, 720)

    # ---- container / format ---------------------------------------------------
    if os.path.exists(final):
        info = ffprobe(final)
        v = next((s for s in info.get('streams', []) if s['codec_type'] == 'video'), None)
        au = next((s for s in info.get('streams', []) if s['codec_type'] == 'audio'), None)
        dur = float(info.get('format', {}).get('duration', 0))
        item('PASS' if v and (v['width'], v['height']) == want else 'FAIL', f'resolution {want[0]}x{want[1]}',
             f'{v and (v["width"], v["height"])}')
        item('PASS' if v and v['r_frame_rate'] in ('24/1', '24') else 'FAIL', 'frame rate 24', v and v['r_frame_rate'])
        item('PASS' if au else 'FAIL', 'audio track present')
        if a.aspect == 'vertical':
            item('PASS' if 50.0 <= dur <= 55.0 else 'FAIL', 'Reel length 50–55 s', f'{dur:.2f}s')
        else:
            item('PASS', 'landscape length (no limit)', f'{dur:.2f}s')
        lu = loudness(final) if au else None
        item('PASS' if lu is not None and abs(lu + 16) <= 1.0 else 'FAIL' if lu is not None else 'UNVERIFIABLE',
             'loudness -16 LUFS ±1', f'{lu} LUFS')
        blacks = detect(final, 'blackdetect=d=0.15:pix_th=0.08', 'black_start')
        item('PASS' if blacks == 0 else 'FAIL', 'no black frames', f'{blacks} black segment(s)')
        frozen = detect(final, 'freezedetect=n=0.002:d=1.5', 'freeze_start')
        item('PASS' if frozen == 0 else 'MANUAL', 'no frozen picture >1.5 s',
             f'{frozen} segment(s) — check if intentional (hit-stop is only 3 frames)')
    else:
        item('UNVERIFIABLE', 'final.mp4', 'not rendered yet')

    # ---- audio placeholders --------------------------------------------------
    man = os.path.join(os.path.dirname(d), 'audio', 'manifest.json')
    if os.path.exists(man):
        ph = [l for l in json.load(open(man, encoding='utf-8')).get('lines', [])
              if l.get('placeholder') and str(l.get('text') or '').strip()]   # silent action beats are fine
        item('PASS' if not ph else 'FAIL', 'real voice audio for every line',
             f'{len(ph)} placeholder line(s) — not publishable' if ph else '')
    else:
        item('UNVERIFIABLE', 'audio manifest', 'missing')
    for w in tl.get('warnings', []):
        item('FAIL' if 'PLACEHOLDER' in w or 'outside' in w else 'MANUAL', 'timeline warning', w)

    # ---- mouth anchored on the speaking face -----------------------------------
    tr_path = P('render', 'qc_tracks.json')
    if os.path.exists(tr_path):
        tracks = json.load(open(tr_path, encoding='utf-8'))
        bad = {}
        total = ok = 0
        for row in tracks:
            sp = row.get('speaker')
            if not sp:
                continue
            total += 1
            m = row['actors'].get(sp, {}).get('mouth')
            if m and 0.03 <= m[0] <= 0.97 and 0.03 <= m[1] <= 0.97 and m[2] > 0:
                ok += 1
            else:
                bad.setdefault(sp, []).append(row['frame'])
        ratio = ok / total if total else 0
        det = '; '.join(f'{k}: frames {v[0]}–{v[-1]} ({len(v)})' for k, v in bad.items())
        item('PASS' if ratio >= 0.98 else 'FAIL', 'speaker mouth on screen while speaking',
             f'{ok}/{total} frames ({ratio:.1%}) {det}')
    else:
        item('UNVERIFIABLE', 'mouth tracking', 'render/qc_tracks.json missing (render with --qc-tracks)')

    # ---- subtitles cover every line --------------------------------------------
    if os.path.exists(P('subs.ass')):
        ass = open(P('subs.ass'), encoding='utf-8-sig').read()
        evs = [tuple(_t(x) for x in m) for m in re.findall(r'Dialogue: \d,([\d:.]+),([\d:.]+),(?:Line|Shout)', ass)]
        missing = [l['index'] for l in tl['lines'] if l['text'].strip() and not any(
            s < l['start'] + l['duration'] and e > l['start'] for s, e in evs)]
        item('PASS' if not missing else 'FAIL', 'karaoke subtitle for every line',
             f'missing lines {missing}' if missing else f'{len(evs)} word events')
    else:
        item('UNVERIFIABLE', 'subtitles', 'subs.ass missing')

    # ---- frames vs shot list ----------------------------------------------------
    stamps = []
    for i, sh in enumerate(tl['shots']):
        stamps.append((sh['start'] + min(0.4, sh['duration'] / 2), f'shot {i} {sh["type"]} '
                       f'{"+".join(sh.get("subjects", []))}'))
    if os.path.exists(final):
        shots_dir = P('qc_frames')
        os.makedirs(shots_dir, exist_ok=True)
        for i, (t, _lbl) in enumerate(stamps):
            run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t:.3f}', '-i', final,
                 '-frames:v', '1', '-vf', 'scale=-2:360', os.path.join(shots_dir, f'shot_{i:03d}.png')])
        cols = 6
        r = run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '1', '-i',
                 os.path.join(shots_dir, 'shot_%03d.png'), '-vf',
                 f'tile={cols}x{(len(stamps) + cols - 1) // cols}:padding=6:color=white', '-frames:v', '1',
                 P('contact-sheet.png')])
        item('PASS' if os.path.exists(P('contact-sheet.png')) else 'FAIL', 'contact sheet (1 frame per shot)',
             'contact-sheet.png' if not r.returncode else r.stderr[-200:])
    for name in ('identity matches the locked model sheets (every character, every shot)',
                 'expressions read correctly with sound OFF',
                 'shadows grounded: feet touch the ground, no floating',
                 'no walk-in-place: feet do not slide while travelling',
                 'subtitles readable, not covering faces or the hook',
                 'comedy beat lands: punchline hit-stop + punch-in visible'):
        item('MANUAL', name)
    muted = muted_pass(tl)
    with open(P('muted-pass.md'), 'w', encoding='utf-8') as fh:
        fh.write(muted)
    gemini(d, tl, stamps)
    write(d, res, stamps)
    fails = sum(1 for s, *_ in res if s == 'FAIL')
    print(f'qc: {fails} FAIL, {sum(1 for s, *_ in res if s == "PASS")} PASS, '
          f'{sum(1 for s, *_ in res if s == "MANUAL")} MANUAL -> {P("qc-report.md")}')
    return 1 if fails else 0


def _t(s):
    h, m, sec = s.split(':')
    return int(h) * 3600 + int(m) * 60 + float(sec)


def muted_pass(tl):
    """What is each character doing in every shot (read with sound off)."""
    out = ['# Muted pass — what is each character doing?', '',
           'Watch final.mp4 with sound OFF. Tick each row only if the picture alone shows it.', '',
           '| # | time | shot | character | doing (planned) | seen? |', '|---|---|---|---|---|---|']
    for i, sh in enumerate(tl['shots']):
        t0, t1 = sh['start'], sh['start'] + sh['duration']
        scene = next((s for s in reversed(tl['scenes']) if s['start'] <= t0 + 1e-6), tl['scenes'][0])
        for c in scene['cast']:
            doing = []
            for ln in tl['lines']:
                if ln['start'] < t1 and ln['start'] + ln['duration'] > t0:
                    if ln['speaker'] == c:
                        doing.append(f'talks ({ln["emotion"]})')
                    elif c in (ln.get('reactions') or {}):
                        doing.append(f'reacts {ln["reactions"][c]}')
                    else:
                        doing.append(f'listens to {ln["speaker"]}')
            for ac in tl.get('actions', []):
                if ac['who'] == c and ac['start'] < t1 and ac['start'] + ac.get('duration', 1.0) > t0:
                    doing.append(ac['type'].replace('_', ' '))
            out.append(f'| {i} | {t0:.1f}–{t1:.1f}s | {sh["type"]} | {c} | '
                       f'{", ".join(dict.fromkeys(doing)) or "idle"} | ☐ |')
    return '\n'.join(out) + '\n'


def gemini(d, tl, stamps):
    q = ['# Gemini feedback request (paste by hand with contact-sheet.png + final.mp4)', '',
         f'Episode: {tl.get("title")} — series পুচুর উল্টা বুঝ (Bangla kids comedy, 3D toon).',
         'Characters must match the locked model sheets. Please answer briefly, in English or Bangla:', '',
         '1. Does every character look consistent shot to shot (colours, proportions)? Name any shot that breaks.',
         '2. With sound off, is the joke understandable? Which shot is unclear?',
         '3. Do expressions match the lines (list shot numbers that feel wrong)?',
         '4. Any floating feet, sliding walks, clipping, or wrong shadows?',
         '5. Are the karaoke subtitles readable and out of the way of faces?',
         '6. One concrete change that would make the punchline funnier.', '',
         'Shots:'] + [f'- {lbl} @ {t:.1f}s' for t, lbl in stamps]
    with open(os.path.join(d, 'GEMINI-REQUEST.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(q) + '\n')


def write(d, res, stamps):
    lines = ['# QC report', '', '| status | check | detail |', '|---|---|---|']
    lines += [f'| {s} | {n} | {str(x).replace("|", "/")} |' for s, n, x in res]
    lines += ['', 'Fix loop: never overwrite a version — rebuild into a new vNNN, compare, and keep the',
              'best one in build/best.txt as the fallback (Tanvir decides what is best).']
    with open(os.path.join(d, 'qc-report.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    sys.exit(main())
