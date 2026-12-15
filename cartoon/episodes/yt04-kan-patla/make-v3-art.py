#!/usr/bin/env python3
"""yt04 v3: abandon SVG redraw + cut-part bodyRig + mouthless skin patch.
Restore locked illustrated art: expression/action poses per emotion,
walk frames for travel, mouth overlay ONLY on clean per-pose anchors
(anchors.json), no canned wave. Keeps v2 scale/prop fixes (shot-list
positions/heights/props unchanged except pose-aspect compensation)."""
import json, copy
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
EP = Path(__file__).parent
AL = ROOT / 'assets-library'
anchors = json.loads((AL/'characters/anchors.json').read_text())['poses']
data = json.loads((EP/'shot-list.json').read_text())  # v2 base

WALK = {
 'arif': [f'candidates/poses/arif-walk-{i}.png' for i in (1,2,3)],
 'rasel': [f'candidates/poses/rasel-walk-{i}.png' for i in (1,2,3)],
 'karim-chacha': [f'candidates/poses/karim-chacha-walk-{i}.png' for i in (1,2,3)],
 'puchu': [f'characters/puchu-move-{i}.png' for i in (1,2,3,4)],
}
# canned wave -> story action
WAVE_FIX = {'arif':'kabil', 'puchu':'kabil', 'rasel':'fist', 'karim-chacha':'fist'}
# emotion -> pose key overrides (real action poses)
POSE_OVERRIDE = {('rasel','laughing'):'rasel-teasing'}

def char_of(img):
    return 'karim-chacha' if img.startswith('karim') else img.split('-')[0]

def pose_src(char, emotion):
    key = POSE_OVERRIDE.get((char, emotion), f'{char}-{emotion}')
    if key in anchors and anchors[key].get('source'):
        return key, anchors[key]['source']
    return f'{char}-front', f'characters/{char}-front.png'

def fit_anchor(a, src, key):
    """objectFit:contain letterbox compensation: adjust h/y so rendered
    art height = original h and feet stay on ground; remap mouth/eye
    anchors (image fractions) to box fractions. Returns clean anchor
    or None."""
    p = AL/src
    if not p.exists(): return None
    iw, ih = Image.open(p).size
    aspect = iw/ih
    box_ratio = 0.72 if ('puchu' in a['img'] or 'mini' in a['img']) else 0.52
    target_h = a['h']
    if aspect > box_ratio:  # wide art: widen box height so art fills width at target height
        a['h'] = round(target_h * aspect / box_ratio)
        a['y'] = round(a['y'] + (a['h'] - target_h)/2)  # feet back on ground
        if a.get('groundY'): a['groundY'] = a['y']
    w, h = a['h']*box_ratio, a['h']
    rw, rh = min(w, h*aspect), min(h, w/aspect)
    ox, oy = (w-rw)/2, (h-rh)/2
    anc = anchors.get(key)
    if not anc: return None
    a['mouthAnchor'] = {'mouthX': round((ox + anc['mouthX']*rw)/w, 4),
                        'mouthY': round((oy + anc['mouthY']*rh)/h, 4),
                        'scale': anc.get('scale', 1.0), 'rot': anc.get('rot', 0)}
    if anc.get('eyeX'):
        a['eyeAnchor'] = {'eyeX': [round((ox + e*rw)/w, 4) for e in anc['eyeX']],
                          'eyeY': round((oy + anc['eyeY']*rh)/h, 4)}
    return a['mouthAnchor']

stats = {'expression':0,'walk':0,'front':0,'mouth_overlay':0,'wave_removed':0}
for s in data['shots']:
    for a in s['actors']:
        char = char_of(a['img'])
        for k in ('svg','bodyRig','bodyPose','mouthless','expressionImgs'):
            a.pop(k, None)
        if a.get('anim') == 'wave':
            a['anim'] = WAVE_FIX.get(char, 'idle'); stats['wave_removed'] += 1
        anim = a.get('anim','idle'); emotion = a.get('emotion','idle')
        a.pop('expressionImg', None)
        if anim.split(':')[0] in ('walk','run','sneak') and char in WALK:
            a['walkFrames'] = WALK[char]; stats['walk'] += 1
            # walk art is side-profile: front anchor is NOT clean -> no mouth/eye overlay
            a.pop('mouthAnchor', None); a.pop('eyeAnchor', None)
        elif emotion and emotion != 'idle' and char in ('arif','puchu','rasel','karim-chacha'):
            key, src = pose_src(char, emotion)
            a['expressionImg'] = src; a['pose'] = key; stats['expression'] += 1
            # bust/action poses read bigger: trim height a touch for arif/puchu
            if char in ('arif','puchu'): a['h'] = round(a['h']*0.92)
            fit_anchor(a, src, key)
        else:
            stats['front'] += 1
            fit_anchor(a, f'characters/{char}-front.png', f'{char}-front')
        # mouth overlay only when speaking AND clean anchor exists
        if a.get('speaking') and a.get('mouthAnchor'):
            stats['mouth_overlay'] += 1
        elif not a.get('speaking'):
            pass  # anchor kept for blink; Mouth renders only when speaking

# sanity: no svg/bodyRig/mouthless/wave anywhere
blob = json.dumps(data)
for bad in ('"svg"', '"bodyRig"', '"mouthless"', '"wave"'):
    assert bad not in blob, bad

out_ep = ROOT/'engine/episodes/yt04-kan-patla-v3art'
out_ep.mkdir(parents=True, exist_ok=True)
for d in (out_ep,):
    (d/'shot-list.json').write_text(json.dumps(data, ensure_ascii=False, indent=1))
    (d/'envelopes.json').write_text((EP/'envelopes.json').read_text())
(EP/'shot-list-v3art.json').write_text(json.dumps(data, ensure_ascii=False, indent=1))
print(stats, 'shots', len(data['shots']), 'dur', data['totalDur'])
