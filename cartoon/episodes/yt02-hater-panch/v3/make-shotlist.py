#!/usr/bin/env python3
"""Generate v3 shot-list.json from per-line durations (auto timeline)."""
import json, os
EP=os.path.dirname(os.path.abspath(__file__))
dur=json.load(open(f'{EP}/audio/durations.json'))
lines=json.load(open(f'{EP}/../lines.json'))
# map dialogue entries to wav files sequentially
counters={}; entries=[]
for l in lines:
    sp=l['speaker']
    if sp=='both': files=['puchu-7.wav','arif-6.wav']
    else:
        counters[sp]=counters.get(sp,0)+1; files=[f"{sp}-{counters[sp]}.wav"]
    entries.append(dict(speaker=sp,text=l['text'],files=files,dur=max(dur[f] for f in files)))
D={i:e for i,e in enumerate(entries)}
def A(img,x,y=640,h=440,anim='idle',flip=0,emotion='idle',speaking=False):
    return dict(img=img,x=x,y=y,h=h,anim=anim,flip=flip,emotion=emotion,speaking=speaking)
def P(img,x,y,h,anim='idle',flip=0,layer='mid'):
    return dict(img=img,x=x,y=y,h=h,anim=anim,flip=flip,layer=layer)
shots=[]
def S(bg,actors,dur=None,dlg=None,cam=(1.0,1.05,640,360),hook=None,props=None,fx=None,sfx=None,pad=0.35):
    d=dur if dur else D[dlg]['dur']+pad
    shots.append(dict(bg=bg,actors=actors,dur=round(d,3),dialogue=(dict(**D[dlg],index=dlg) if dlg is not None else None),
        camera=dict(zoomFrom=cam[0],zoomTo=cam[1],cx=cam[2],cy=cam[3]),hook=hook,props=props or [],fx=fx or [],sfx=sfx or []))
# INTRO
S('bg-uthan',[A('arif-front',470,650,460,'wave'),A('puchu-front',760,650,330,'kabil'),A('mini-front',980,650,220,'hop')],
  dur=2.6,cam=(1.15,1.0,640,360),hook='পুচুর উল্টা বুঝ',fx=['sparkle'],sfx=[dict(file='sparkle.wav',at=0.2,vol=0.5),dict(file='pop.wav',at=0.6,vol=0.6)])
# HOOK punch zoom
S('bg-uthan',[A('rasel-front',880,650,480,'fist'),A('arif-front',330,650,450,'shake',emotion='shocked'),A('puchu-front',600,650,320,'hop',emotion='excited')],
  dur=1.4,cam=(1.0,1.45,760,330),hook='রাসেলের হাতে কী লুকানো?!',fx=['speed'],sfx=[dict(file='whoosh.wav',at=0.1,vol=0.7),dict(file='pop.wav',at=0.9,vol=0.7)])
S('bg-uthan',[A('rasel-front',880,650,480,'talk',emotion='teasing',speaking=True),A('arif-front',330,650,450,'shake',emotion='shocked'),A('puchu-front',600,650,320,'idle',emotion='excited')],
  dlg=0,cam=(1.25,1.35,760,340),hook='রাসেলের হাতে কী লুকানো?!')
# puchu close-up via camera
S('bg-uthan',[A('puchu-front',640,660,340,'talk',emotion='excited',speaking=True),A('arif-left',300,650,450),A('rasel-front',980,650,460,'fist')],
  dlg=1,cam=(1.3,1.7,640,430),props=[P('props/prop-fish-plate-1.png',900,300,150,'float')],fx=['sparkle','thought'])
# marbles action
S('bg-uthan',[A('arif-right',300,650,450,'walk:480'),A('puchu-move-1',520,650,240,'run:760'),A('rasel-front',980,650,470,'fist')],
  dur=2.2,cam=(1.0,1.08,640,380),props=[P('props/prop-marbles.png',700,665,90)],fx=['dust'],
  sfx=[dict(file='whoosh.wav',at=0.3,vol=0.5),dict(file='pop.wav',at=1.6,vol=0.6)])
S('bg-uthan',[A('arif-front',430,650,470,'talk',emotion='planning',speaking=True),A('puchu-front',760,650,330,'idle'),A('rasel-front',1050,650,440,'fist')],
  dlg=2,cam=(1.15,1.3,560,360))
S('bg-uthan',[A('puchu-front',640,660,350,'kabil',emotion='confident',speaking=True),A('arif-front',320,650,450,'shake'),A('rasel-front',980,650,450,'fist')],
  dlg=3,cam=(1.25,1.55,640,430),fx=['sparkle'])
S('bg-uthan',[A('arif-front',500,650,480,'talk',emotion='angry',speaking=True),A('puchu-front',820,650,320,'shake',emotion='confused')],
  dlg=4,cam=(1.2,1.45,540,350),fx=['steam:500'],sfx=[dict(file='pop.wav',at=0.2,vol=0.5)])
# TRY1 sneak
S('bg-uthan',[A('rasel-left',920,650,470,'crouch'),A('puchu-move-3',260,650,230,'sneak:700'),A('arif-front',180,650,430,'shake')],
  dur=3.0,cam=(1.05,1.25,700,400),props=[P('props/prop-marbles.png',820,665,80)],fx=['speed'],
  sfx=[dict(file='whoosh.wav',at=1.8,vol=0.6)])
S('bg-uthan',[A('puchu-move-2',760,600,260,'jump:880'),A('rasel-front',980,650,470,'fall',emotion='shocked'),A('arif-front',300,650,440,'shake')],
  dur=1.6,cam=(1.2,1.4,860,380),fx=['stars','dust'],sfx=[dict(file='boing.wav',at=0.1,vol=0.7),dict(file='crash.wav',at=0.8,vol=0.6),dict(file='thud.wav',at=0.85,vol=0.7)])
S('bg-uthan',[A('rasel-front',820,650,480,'talk',emotion='shocked',speaking=True),A('puchu-front',520,650,320,'idle'),A('arif-front',240,650,430,'shake')],
  dlg=5,cam=(1.25,1.45,760,350),fx=['question:820'])
S('bg-uthan',[A('puchu-front',640,660,350,'talk',emotion='disappointed',speaking=True),A('rasel-front',960,650,450,'laugh',emotion='laughing'),A('arif-front',300,650,440,'facepalm',emotion='frustrated')],
  dlg=6,cam=(1.3,1.6,640,430),fx=['question:640'],sfx=[dict(file='slide-whistle.wav',at=2.0,vol=0.4)])
# TRY2 tea stall, 3-layer: karim behind fg counter props
S('bg-chadokan',[A('karim-chacha-front',880,610,470,'idle'),A('arif-right',240,650,450,'walk:420'),A('puchu-move-1',420,650,230,'run:600')],
  dur=2.0,cam=(1.0,1.12,640,380),props=[P('props/prop-bench.png',880,680,190,'idle',0,'fg'),P('props/prop-kettle.png',760,560,130,'idle',0,'fg'),P('props/prop-biscuit-jar.png',1010,545,170,'idle',0,'fg')],
  fx=['paw:1010,500'],sfx=[dict(file='whoosh.wav',at=0.4,vol=0.4),dict(file='pop.wav',at=1.5,vol=0.5)])
S('bg-chadokan',[A('karim-chacha-front',880,610,480,'talk',emotion='teasing',speaking=True),A('arif-front',400,650,460,'shake'),A('puchu-front',640,650,310,'idle',emotion='excited')],
  dlg=7,cam=(1.1,1.3,780,350),props=[P('props/prop-bench.png',880,680,190,'idle',0,'fg'),P('props/prop-kettle.png',740,565,120,'idle',0,'fg'),P('props/prop-biscuit-jar.png',1030,540,180,'idle',0,'fg')],fx=['paw:1030,495'])
S('bg-chadokan',[A('puchu-front',640,660,350,'hop',emotion='excited',speaking=True),A('arif-front',330,650,450,'shake'),A('karim-chacha-front',980,610,450,'idle')],
  dlg=8,cam=(1.25,1.55,640,420),props=[P('props/prop-biscuit-jar.png',1030,540,180,'idle',0,'fg'),P('props/prop-bench.png',900,680,180,'idle',0,'fg')],fx=['sparkle','paw:1030,495'])
S('bg-chadokan',[A('puchu-move-2',600,560,270,'jump:960'),A('arif-front',300,650,450,'shake',emotion='shocked'),A('karim-chacha-front',1080,610,440,'shake')],
  dur=2.4,cam=(1.15,1.35,800,400),props=[P('props/prop-biscuit-jar.png',1030,540,180,'idle',0,'fg'),P('props/prop-kolshi-basket.png',960,665,200,'idle',0,'fg')],
  fx=['dust','stars'],sfx=[dict(file='whoosh.wav',at=0.1,vol=0.7),dict(file='crash.wav',at=1.0,vol=0.8),dict(file='boing.wav',at=1.05,vol=0.6)])
S('bg-chadokan',[A('arif-front',520,650,490,'talk',emotion='angry',speaking=True),A('puchu-front',850,650,300,'shake',emotion='confused')],
  dlg=9,cam=(1.25,1.55,560,350),fx=['steam:520'],sfx=[dict(file='record-scratch.wav',at=0.1,vol=0.35)])
# TRY3 road
S('bg-rasta',[A('arif-front',450,650,470,'talk',emotion='planning',speaking=True),A('puchu-front',780,650,330,'idle')],
  dlg=10,cam=(1.1,1.3,580,360),props=[P('props/prop-kolshi-basket.png',1020,660,190)])
S('bg-rasta',[A('puchu-front',640,660,350,'kabil',emotion='confident',speaking=True),A('arif-front',320,650,450,'idle')],
  dlg=11,cam=(1.3,1.6,640,430),props=[P('props/prop-kolshi-basket.png',1020,660,190)],fx=['sparkle'])
S('bg-rasta',[A('rasel-right',180,650,470,'walk:640'),A('puchu-move-3',900,650,240,'sneak:700'),A('arif-left',1120,650,430,'shake')],
  dur=3.0,cam=(1.0,1.15,640,390),props=[P('props/prop-kolshi-basket.png',1020,660,190)],fx=['speed'],
  sfx=[dict(file='birds-chirp.wav',at=0.2,vol=0.25),dict(file='whoosh.wav',at=2.0,vol=0.5)])
S('bg-rasta',[A('rasel-front',700,650,470,'fall',emotion='shocked'),A('puchu-front',520,660,300,'shake'),A('arif-front',1020,650,450,'shake',emotion='shocked')],
  dur=2.2,cam=(1.15,1.4,760,400),fx=['mud','stars'],sfx=[dict(file='slide-whistle.wav',at=0.1,vol=0.5),dict(file='splash.wav',at=0.9,vol=0.9),dict(file='thud.wav',at=0.95,vol=0.7)])
# PUNCH
S('bg-rasta',[A('rasel-front',420,650,480,'laugh',emotion='laughing',speaking=True),A('arif-front',820,650,460,'shake',emotion='dizzy'),A('puchu-front',1080,650,300,'kabil')],
  dlg=12,cam=(1.1,1.3,600,360),props=[P('props/prop-marbles.png',560,430,80,'float')],fx=['birds:820','mudface:820'])
S('bg-rasta',[A('arif-front',640,650,490,'talk',emotion='crying',speaking=True),A('puchu-front',980,650,310,'idle')],
  dlg=13,cam=(1.3,1.6,640,350),fx=['birds:640','mudface:640','tears:640'])
S('bg-rasta',[A('puchu-front',640,660,360,'kabil',emotion='confident',speaking=True),A('arif-front',300,650,450,'facepalm',emotion='frustrated'),A('rasel-front',980,650,450,'laugh',emotion='laughing')],
  dlg=14,cam=(1.25,1.6,640,430),fx=['sparkle','mudface:300'],sfx=[dict(file='record-scratch.wav',at=3.4,vol=0.5),dict(file='pop.wav',at=4.2,vol=0.6)])
# OUTRO
S('bg-uthan',[A('arif-front',470,650,470,'wave',speaking=True),A('puchu-front',760,650,340,'hop',speaking=True),A('mini-front',1020,650,230,'hop')],
  dlg=15,cam=(1.1,1.0,640,380),hook='আবার দেখা হবে!',fx=['sparkle'],sfx=[dict(file='sparkle.wav',at=3.2,vol=0.5)])
S('bg-uthan',[A('arif-front',470,650,460,'wave'),A('puchu-front',760,650,330,'kabil'),A('mini-front',980,650,220,'hop')],
  dur=2.2,cam=(1.0,1.08,640,380),hook='পুচুর উল্টা বুঝ',fx=['sparkle'],sfx=[dict(file='bgm-comedy-sting.wav',at=0.1,vol=0.5)])
t=0
for s in shots:
    s['start']=round(t,3); t+=s['dur']
out=dict(fps=30,width=1280,height=720,totalDur=round(t,3),shots=shots)
json.dump(out,open(f'{EP}/shot-list.json','w'),ensure_ascii=False,indent=1)
print('shots',len(shots),'total',round(t,2))
for s in shots: print(s['start'],s['dur'],s['dialogue']['files'] if s['dialogue'] else s['hook'] or 'action')
