#!/usr/bin/env python3
"""yt04 v4: Gemini remaining points validated against v3 stills/shot-list.
1. No walk pose during stationary dialogue (shots 1,4,11,14 speaking+walk)
2. Tea cups flush on counter (bottom 460 -> counter top ~475, was floating/on Karim)
3. Bucket raise (bottom 715 sunk below ground 650 -> 650)
4. Kolshi shift (x880 overlapped Puchu, bottom 720 -> x1030, bottom 650)
5. Mouth: CSS overlay now rotates by anchor rot (engine); suppress overlay
   on poses whose art already has an open mouth (double-mouth)
6. Rasel pose variety (was rasel-teasing in 9/11 appearances)
"""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
EP = Path(__file__).parent
AL = ROOT / 'assets-library'
anchors = json.loads((AL/'characters/anchors.json').read_text())['poses']
data = json.loads((EP/'shot-list-v3art.json').read_text())

OPEN_MOUTH = {'happy','laughing','shocked','angry','teasing'}  # art mouth already open (sheet-checked)
# puchu-confused art mouth is open wail too
OPEN_POSES = {'puchu-confused'}

def fit(a, key, target_h, ground=650):
    src = anchors[key]['source']
    iw, ih = Image.open(AL/src).size
    aspect = iw/ih
    box = 0.72 if a['img'].startswith(('puchu','mini')) else 0.52
    a['h'] = round(target_h * aspect / box) if aspect > box else target_h
    a['y'] = round(ground + (a['h'] - target_h)/2)
    a['groundY'] = a['y']
    w, h = a['h']*box, a['h']
    rw, rh = min(w, h*aspect), min(h, w/aspect)
    ox, oy = (w-rw)/2, (h-rh)/2
    anc = anchors[key]
    a['pose'] = key; a['expressionImg'] = src
    a['mouthAnchor'] = {'mouthX': round((ox+anc['mouthX']*rw)/w,4),
                        'mouthY': round((oy+anc['mouthY']*rh)/h,4),
                        'scale': anc.get('scale',1.0), 'rot': anc.get('rot',0)}
    if anc.get('eyeX'):
        a['eyeAnchor'] = {'eyeX':[round((ox+e*rw)/w,4) for e in anc['eyeX']],
                          'eyeY': round((oy+anc['eyeY']*rh)/h,4)}

stats = {'stationary':0,'rasel_variety':0,'mouth_suppressed':0,'props':0}
# Rasel variety by shot index (context-fitting, not teasing everywhere)
RASEL_POSE = {1:'rasel-laughing',2:'rasel-laughing',3:'rasel-shocked',5:'rasel-teasing',
              10:'rasel-happy',12:'rasel-laughing',14:'rasel-happy',15:'rasel-laughing',
              17:'rasel-confused',20:'rasel-happy'}
for i, s in enumerate(data['shots']):
    for a in s['actors']:
        char = 'karim-chacha' if a['img'].startswith('karim') else a['img'].split('-')[0]
        # 1. stationary dialogue: speaking actor must not be in walk cycle
        if a.get('speaking') and (a.get('anim','').split(':')[0] in ('walk','run','sneak')):
            a.pop('walkFrames', None)
            if char == 'rasel':
                fit(a, RASEL_POSE.get(i,'rasel-laughing'), 470); a['anim']='fist'
            elif char == 'arif':
                fit(a, 'arif-confused', 437); a['anim']='talk'; a['x']=480
            elif char == 'puchu':
                fit(a, 'puchu-happy', 244); a['anim']='kabil'
            stats['stationary'] += 1
        # 6. Rasel variety for non-walk appearances
        elif char == 'rasel' and i in RASEL_POSE and a.get('pose') != RASEL_POSE[i]:
            fit(a, RASEL_POSE[i], 470); stats['rasel_variety'] += 1
        # 5. suppress double mouth
        pose = a.get('pose','')
        emotion = pose.rsplit('-',1)[-1] if pose else ''
        if a.get('speaking') and (emotion in OPEN_MOUTH or pose in OPEN_POSES):
            a['noMouthOverlay'] = True; stats['mouth_suppressed'] += 1
    for p in s.get('props', []):
        if 'tea-cups' in p['img']:      # flush: bottom = counter top 475
            p['y'] = 475 - p['h']//2; stats['props'] += 1
        if 'bucket' in p['img']:        # raise: bottom = ground 650
            p['y'] = 650 - p['h']//2; stats['props'] += 1
        if 'kolshi' in p['img']:        # shift right off Puchu + bottom ground
            p['x'] = 1030; p['y'] = 650 - p['h']//2; stats['props'] += 1
        if 'hari-pot' in p['img'] and p.get('layer') != 'fg':  # same sunk-bottom bug
            p['y'] = 650 - p['h']//2; stats['props'] += 1

# validate assertions
for s in data['shots']:
    for a in s['actors']:
        assert not (a.get('speaking') and a.get('walkFrames')), 'speaking walk remains'
    for p in s.get('props', []):
        if any(k in p['img'] for k in ('bucket','kolshi')):
            assert p['y'] + p['h']//2 == 650
        if 'tea-cups' in p['img']:
            assert p['y'] + p['h']//2 == 475
rasel_poses = [a['pose'] for s in data['shots'] for a in s['actors'] if a['img'].startswith('rasel')]
print(stats, 'rasel poses:', {p: rasel_poses.count(p) for p in sorted(set(rasel_poses))})

out_ep = ROOT/'engine/episodes/yt04-kan-patla-v4'
out_ep.mkdir(parents=True, exist_ok=True)
for d in (out_ep,):
    (d/'shot-list.json').write_text(json.dumps(data, ensure_ascii=False, indent=1))
    (d/'envelopes.json').write_text((EP/'envelopes.json').read_text())
(EP/'shot-list-v4.json').write_text(json.dumps(data, ensure_ascii=False, indent=1))
print('shots', len(data['shots']), 'dur', data['totalDur'])
