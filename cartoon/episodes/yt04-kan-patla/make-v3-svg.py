#!/usr/bin/env python3
"""v3: SVG rig Arif/Puchu/Rasel (Karim/Mini PNG fallback) + silent reaction
beats after each dialogue shot -> ~95s, no new TTS."""
import copy, json
from pathlib import Path
EP=Path(__file__).parent; ROOT=EP.parents[1]
d=json.loads((EP/'shot-list.json').read_text())
REACTIONS=[('laugh','boing.wav'),('facepalm','pop.wav'),('shake','gasp.wav'),
 ('kabil','ding.wav'),('hop','spring.wav'),('laugh','pop.wav')]
shots=[]; beats=0
for s in d['shots']:
    for a in s['actors']:
        if a['img'].split('-')[0] in ('arif','puchu','rasel'): a['svg']=True
    shots.append(s)
    if s.get('dialogue'):
        b=copy.deepcopy(s); b['dialogue']=None; b['hook']=None; b['dur']=1.0
        anim,sfx=REACTIONS[beats%len(REACTIONS)]; beats+=1
        for a in b['actors']:
            a['speaking']=False
            # settle travel anims at target, react in place
            if ':' in (a.get('anim') or ''):
                a['x']=float(a['anim'].split(':')[1])
            a['anim']=anim if a['img'].split('-')[0] in ('arif','puchu','rasel') else 'shake'
        b['sfx']=[{'file':sfx,'at':0.12,'vol':0.5}]
        b['fx']=[f for f in b.get('fx',[]) if f in ('sparkle','stars')] or ['sparkle']
        shots.append(b)
t=0
for s in shots: s['start']=round(t,3); t+=s['dur']
d['shots']=shots; d['totalDur']=round(t,3)
out=ROOT/'engine/episodes/yt04-kan-patla-v3'; out.mkdir(parents=True,exist_ok=True)
for p in (EP/'shot-list-v3.json', out/'shot-list.json'):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=1))
(out/'envelopes.json').write_text((EP/'envelopes.json').read_text())
print('total',d['totalDur'],'shots',len(shots),'beats',beats)
