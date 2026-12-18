#!/usr/bin/env python3
"""build_timeline.py — script + shot-list + audio -> 3D timeline JSON (plan 2.3 / 3.1).

    python pipeline/build_timeline.py --script S.json --shot-list SL.json \
        --audio-dir DIR --out timeline.json [--cut reel|yt]

Inputs come from the 2D tools (unchanged, reused):
  cartoon/tools/gen-audio.mjs   -> DIR/001_<speaker>.wav, manifest.json, envelopes.json
  cartoon/tools/rhubarb.py      -> DIR/<name>.rhubarb.json (optional, preferred for mouths)
  cartoon/tools/make-shotlist.py-> shot-list.json (real-audio timing, establishing shots)
Schema of the output: pipeline/TIMELINE.md. Pure Python, no network.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'blender', 'sets'))
from spotmap import spot_for_bg  # noqa: E402

FPS = 24
ALIASES = {'karim': 'karim-chacha', 'chacha': 'karim-chacha', 'dadu': 'rahim-dadu',
           'rahim': 'rahim-dadu'}
ANIMALS = {'puchu', 'bhulu', 'mini'}
GESTURE_DUR = {'wave': 1.8, 'jump': 0.9, 'scared_jump': 0.9, 'happy_jump': 0.9, 'nod': 1.0,
               'shake_head': 1.2, 'laugh': 1.6, 'bark': 1.0, 'point': 1.4, 'shrug': 1.2,
               'think': 2.0, 'facepalm': 1.5, 'clap': 1.5, 'hands_up': 1.5, 'wag': 1.5,
               'shiver': 1.2, 'look_around': 2.0, 'hold_ears': None, 'talk': None}
AUTO_GESTURE = {   # emotion -> (biped gesture, animal gesture), only if the line has none
    'laughing': ('laugh', 'laugh'), 'scared': ('scared_jump', 'scared_jump'),
    'shocked': ('jump', 'jump'), 'excited': ('happy_jump', 'happy_jump'),
    'angry': ('shake_head', 'shake_head'), 'confused': ('think', 'look_around'),
    'happy': (None, 'wag'), 'proud': (None, 'wag'), 'sad': (None, None),
}
ENV_THRESHOLDS = ((0.08, 'X'), (0.35, 'B'), (0.70, 'C'), (9.0, 'D'))


def canon(name):
    n = (name or '').strip().lower().replace('_', '-')
    return ALIASES.get(n, n)


def load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


# --------------------------------------------------------------------------
# mouths
# --------------------------------------------------------------------------
def visemes_for(file_name, audio_dir, envelopes, n_frames, text=''):
    """Per-frame viseme letters. Rhubarb cues > RMS envelope > text estimate."""
    stem = os.path.splitext(file_name or '')[0]
    rh = os.path.join(audio_dir, stem + '.rhubarb.json') if audio_dir else ''
    if rh and os.path.exists(rh):
        cues = load_json(rh).get('mouthCues', [])
        out = []
        for k in range(n_frames):
            t = (k + 0.5) / FPS
            ch = next((c['value'] for c in cues if c['start'] <= t < c['end']), 'X')
            out.append(ch if ch in 'ABCDEFGHX' else 'X')
        return ''.join(out), 'rhubarb'
    env = (envelopes or {}).get(file_name)
    if env:
        out = []
        for k in range(n_frames):
            v = env[k] if k < len(env) else 0.0
            out.append(next(ch for th, ch in ENV_THRESHOLDS if v < th))
        return hold_min(''.join(out)), 'envelope'
    # no audio data: open/close rhythm from syllable estimate (placeholder audio)
    out = []
    for k in range(n_frames):
        ph = (k % 5)
        out.append('X' if k < 2 or k > n_frames - 3 else 'BCDCB'[ph])
    return ''.join(out), 'estimate'


def hold_min(s, k=2):
    """Avoid 1-frame mouth flicker."""
    s = list(s)
    i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        if j - i < k and i > 0:
            for m in range(i, j):
                s[m] = s[i - 1]
        i = j
    return ''.join(s)


# --------------------------------------------------------------------------
# blocking
# --------------------------------------------------------------------------
def auto_blocking(cast):
    """Puchu centred when present; others alternate left/right, turned inward."""
    order = sorted(cast, key=lambda c: (c != 'puchu', c))
    slots = [0.0, -1.0, 1.0, -2.0, 2.0, -3.0]
    out = {}
    spacing = 0.95
    n = len(order)
    shift = 0.0 if 'puchu' in cast or n % 2 else 0.5
    for i, c in enumerate(order):
        x = (slots[i] + shift) * spacing
        y = 0.18 * (i % 2)
        h = max(-25.0, min(25.0, -20.0 * (1 if x > 0.01 else -1 if x < -0.01 else 0)))
        out[c] = [round(x, 3), round(y, 3), h]
    return out


# --------------------------------------------------------------------------
def map_shots(shots_in, lines):
    """Each shot -> ('dialogue'|'beat'|'establish', line index | None), plus the
    'owner' line whose bg/cast/scene flags apply (establishing shots borrow the
    next line's)."""
    kinds, nxt = [], 0
    for sh in shots_in:
        d = sh.get('dialogue')
        if d and isinstance(d.get('index'), int):
            kinds.append(('dialogue', d['index']))
            nxt = d['index'] + 1
        elif nxt < len(lines) and not str(lines[nxt].get('text') or '').strip():
            kinds.append(('beat', nxt))       # text-less action beat (actionDur)
            nxt += 1
        else:
            kinds.append(('establish', None))
    owner = []
    for i, (_k, idx) in enumerate(kinds):
        if idx is None:
            idx = next((kinds[m][1] for m in range(i + 1, len(kinds)) if kinds[m][1] is not None), None)
        owner.append(idx)
    return kinds, owner


def build(script, shotlist, audio_dir=None, cut='reel'):
    lines = script['lines'] if isinstance(script, dict) else script
    title = (script.get('title') if isinstance(script, dict) else None) or shotlist.get('title', '')
    script_bg = script.get('bg') if isinstance(script, dict) else None
    shots_in = shotlist['shots']
    envelopes, manifest = {}, {}
    if audio_dir and os.path.exists(os.path.join(audio_dir, 'envelopes.json')):
        envelopes = load_json(os.path.join(audio_dir, 'envelopes.json')).get('envelopes', {})
    if audio_dir and os.path.exists(os.path.join(audio_dir, 'manifest.json')):
        for m in load_json(os.path.join(audio_dir, 'manifest.json')).get('lines', []):
            manifest[m.get('index')] = m
    warnings = []
    kinds, owner = map_shots(shots_in, lines)
    starts, t = [], 0.0
    for sh in shots_in:
        starts.append(float(sh.get('start', t)))
        t = starts[-1] + float(sh['dur'])
    duration = float(shotlist.get('totalDur') or t)
    src_of = lambda i: lines[owner[i]] if owner[i] is not None and owner[i] < len(lines) else {}  # noqa: E731

    # ---- dialogue lines + action beats ----------------------------------------------
    tl_lines, beats = [], []
    for i, sh in enumerate(shots_in):
        kind, idx = kinds[i]
        src = src_of(i)
        if kind == 'beat':
            beats.append({'index': idx, 'start': round(starts[i], 3), 'duration': round(float(sh['dur']), 3),
                          '_src': src, '_shot': sh})
            continue
        if kind != 'dialogue':
            continue
        d = sh['dialogue']
        files = d.get('files') or []
        dur = float(d.get('dur') or sh['dur'])
        fname = os.path.basename(files[0]) if files else None
        vis, how = visemes_for(fname, audio_dir, envelopes, max(1, int(round(dur * FPS))), d.get('text', ''))
        if how == 'estimate':
            warnings.append(f'line {idx}: no rhubarb/envelope data — mouth timing estimated')
        if manifest.get(idx, {}).get('placeholder'):
            warnings.append(f'line {idx}: PLACEHOLDER audio (not publishable)')
        tl_lines.append({
            'index': idx, 'speaker': canon(d.get('speaker') or src.get('speaker')),
            'text': d.get('text') or src.get('text', ''),
            'start': round(starts[i], 3), 'duration': round(dur, 3),
            'emotion': src.get('emotion') or 'neutral', 'punchline': bool(src.get('punchline')),
            'hook': src.get('hook'), 'outro': bool(src.get('outro')), 'shout': bool(src.get('shout')),
            'to': canon(src['to']) if src.get('to') and src['to'] != 'camera' else src.get('to'),
            'reactions': {canon(k): v for k, v in (src.get('reactions') or {}).items()},
            'file': fname, 'visemes': vis, 'mouth_source': how, '_src': src, '_shot': sh,
        })

    # ---- scenes ----------------------------------------------------------------------
    def bg_of(i, fallback):
        return src_of(i).get('bg') or shots_in[i].get('bg') or fallback or script_bg

    def starts_scene(i, prev_spot, prev_cast, prev_owner):
        if i == 0:
            return True
        if owner[i] == prev_owner:
            return False
        src = src_of(i)
        return bool(spot_for_bg(bg_of(i, None)) != prev_spot or src.get('sceneStart') or src.get('outro')
                    or (src.get('cast') and [canon(c) for c in src['cast']] != prev_cast[:len(src['cast'])]))

    scenes = []
    cur_bg = None
    for i in range(len(shots_in)):
        bg = bg_of(i, cur_bg)
        spot = spot_for_bg(bg)
        prev = scenes[-1] if scenes else None
        if starts_scene(i, prev and prev['spot'], prev and prev['cast'] or [], owner[i - 1] if i else None):
            src = src_of(i)
            found = []
            for j in range(i, len(shots_in)):
                if j > i and owner[j] != owner[i] and starts_scene(j, spot, [canon(c) for c in src.get('cast', [])],
                                                                   owner[j - 1]):
                    break
                s2 = src_of(j)
                d2 = shots_in[j].get('dialogue')
                for c in ([d2['speaker']] if d2 else []) + list((s2.get('reactions') or {}).keys()) + \
                        [x.get('who') for x in s2.get('actions', []) if x.get('who')]:
                    c = canon(c)
                    if c and c != 'both' and c not in found:
                        found.append(c)
            if src.get('outro'):
                cast, spot = ['puchu', 'mini', 'arif'], 'uthan'
            else:
                cast = [canon(c) for c in src.get('cast', [])]
                cast += [c for c in found if c not in cast]
                cast = cast or ['puchu']
            block = auto_blocking(cast)
            for c, v in (src.get('blocking') or {}).items():
                block[canon(c)] = v
            if scenes:
                scenes[-1]['end'] = round(starts[i], 3)
            scenes.append({'start': round(starts[i], 3), 'end': round(duration, 3), 'spot': spot,
                           'cast': cast, 'blocking': block, 'outro': bool(src.get('outro'))})
        cur_bg = bg

    # ---- actions ---------------------------------------------------------------------
    actions = []

    def add_action(who, kind, start, dur=None, **kw):
        if kind in ('enter', 'exit', 'walk_to', 'turn'):
            actions.append({'who': who, 'type': kind, 'start': round(start, 3), **kw})
            return
        dur = dur or GESTURE_DUR.get(kind) or 1.2
        actions.append({'who': who, 'type': kind, 'start': round(start, 3), 'duration': round(dur, 3), **kw})

    def explicit_actions(entry, who):
        src = entry['_src']
        found = False
        acts = src.get('action')
        for a in ([acts] if isinstance(acts, str) else (acts or [])):
            found = True
            add_action(who, a, entry['start'] + 0.1, GESTURE_DUR.get(a) or entry['duration'])
        for a in src.get('actions', []):
            found = True
            kw = {k: v for k, v in a.items() if k not in ('who', 'type', 'at', 'duration')}
            add_action(canon(a.get('who', who)), a['type'], entry['start'] + float(a.get('at', 0.0)),
                       a.get('duration') or GESTURE_DUR.get(a['type']) or entry['duration'], **kw)
        if src.get('enter'):
            found = True
            add_action(canon(src.get('enter_who', who)), 'enter', max(0.0, entry['start'] - 1.2),
                       **{'from': src['enter']})
        if src.get('exit'):
            add_action(canon(src.get('exit_who', who)), 'exit', entry['start'] + entry['duration'] - 0.3,
                       to=src['exit'])
        return found

    for b in beats:
        explicit_actions(b, canon(b['_src'].get('speaker', 'puchu')))
    for ln in tl_lines:
        who = ln['speaker']
        if not explicit_actions(ln, who):
            pair = AUTO_GESTURE.get(ln['emotion'])
            g = pair and (pair[1] if who in ANIMALS else pair[0])
            busy = any(a['who'] == who and ln['start'] - 2.0 <= a['start'] <= ln['start'] + 0.5
                       for a in actions)
            if g and not busy:
                add_action(who, g, ln['start'] + 0.1)
        if ln['outro']:
            s = ln['start']
            add_action('mini', 'enter', s, **{'from': 'right'})
            add_action('puchu', 'happy_jump', s + 0.5)
            add_action('arif', 'wave', s + 0.3, 2.2)

    # ---- shots -----------------------------------------------------------------------
    shots, di = [], 0
    for i, sh in enumerate(shots_in):
        start = round(starts[i], 3)
        dur = round(float(sh['dur']), 3)
        kind, idx = kinds[i]
        scene = next((s for s in reversed(scenes) if s['start'] <= start + 1e-6), scenes[0])
        src = src_of(i)
        if kind == 'establish':
            shots.append({'start': start, 'duration': dur, 'type': 'wide', 'subjects': scene['cast']})
            continue
        if kind == 'beat':
            whos = [canon(a.get('who', src.get('speaker', 'puchu'))) for a in src.get('actions', [])] or \
                [canon(src.get('speaker', 'puchu'))]
            shots.append({'start': start, 'duration': dur, 'type': src.get('shot', 'wide'),
                          'subjects': [w for w in dict.fromkeys(whos) if w in scene['cast']] or scene['cast']})
            continue
        ln = next(l for l in tl_lines if l['_shot'] is sh)
        who = ln['speaker']
        if src.get('shot'):
            stype = src['shot']
        elif ln['outro'] or scene['outro']:
            stype = 'wide'
        elif ln['punchline'] or ln['emotion'] in ('shocked', 'angry', 'scared'):
            stype = 'closeup'
        elif len(scene['cast']) > 1 and di % 3 == 2:
            stype = 'two_shot'
        else:
            stype = 'medium'
        subjects = [who] if who in scene['cast'] else scene['cast'][:1]
        if stype == 'two_shot':
            other = ln['to'] if ln['to'] in scene['cast'] else next((c for c in scene['cast'] if c != who), None)
            subjects = [who] + ([other] if other else [])
        if stype == 'wide':
            subjects = scene['cast']
        shot = {'start': start, 'duration': dur, 'type': stype, 'subjects': subjects}
        if ln['punchline']:
            shot['punch'] = True
        if ln['emotion'] in ('shocked', 'scared'):
            shot['shake'] = 0.015
        shots.append(shot)
        di += 1

    outro_tail = 2.0 if any(l['outro'] for l in tl_lines) else 0.0
    if outro_tail and shots:
        shots[-1]['duration'] = round(shots[-1]['duration'] + outro_tail, 3)
        scenes[-1]['end'] = round(scenes[-1]['end'] + outro_tail, 3)
    duration = round(duration + outro_tail, 3)
    if cut == 'reel' and not (50.0 <= duration <= 55.0):
        warnings.append(f'reel duration {duration:.1f}s is outside 50–55 s')
    hitstops = [{'start': l['start'], 'frames': 3} for l in tl_lines if l['punchline']]
    hooks = [{'text': l['hook'], 'start': l['start'], 'duration': min(2.8, l['duration'] + 0.6)}
             for l in tl_lines if l['hook']]
    for entry in tl_lines + beats:
        entry.pop('_src', None)
        entry.pop('_shot', None)
    return {
        'version': 1, 'title': title, 'series': 'পুচুর উল্টা বুঝ', 'cut': cut, 'fps': FPS,
        'duration': duration, 'set': 'shimulpara', 'mood': (script.get('mood') if isinstance(script, dict) else None) or 'day', 'scenes': scenes, 'lines': tl_lines, 'beats': beats,
        'actions': sorted(actions, key=lambda a: a['start']), 'shots': shots,
        'hitstops': hitstops, 'hooks': hooks, 'outro_tail': outro_tail, 'warnings': warnings,
    }


def main():
    ap = argparse.ArgumentParser(description='script + shot-list + audio -> 3D timeline.json')
    ap.add_argument('--script', required=True)
    ap.add_argument('--shot-list', required=True)
    ap.add_argument('--audio-dir')
    ap.add_argument('--out', required=True)
    ap.add_argument('--cut', default='reel', choices=('reel', 'yt'))
    a = ap.parse_args()
    tl = build(load_json(a.script), load_json(a.shot_list), a.audio_dir, a.cut)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(tl, fh, ensure_ascii=False, indent=1)
    print(f'timeline: {len(tl["lines"])} lines, {len(tl["shots"])} shots, {len(tl["scenes"])} scenes, '
          f'{tl["duration"]:.2f}s -> {a.out}')
    for w in tl['warnings']:
        print('WARNING:', w, file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
