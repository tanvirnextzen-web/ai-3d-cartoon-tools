#!/usr/bin/env python3
"""yt04-kan-patla production: split TTS, retime, envelopes (offline only)."""
import copy, json, os, subprocess, wave
from pathlib import Path
import numpy as np
os.environ.update({'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','DO_NOT_TRACK':'1',
 'ORT_DISABLE_TELEMETRY':'1', 'DOTNET_CLI_TELEMETRY_OPTOUT':'1','POWERSHELL_TELEMETRY_OPTOUT':'1'})
ROOT=Path(__file__).resolve().parents[2]; EP=Path(__file__).parent
SRC=Path.home()/'workspace/browser_downloads/sess-4019620306'
FILES={'puchu':'browser-download-20261214T085504.065009623Z-0-Generated_Audio_December_14__2026_-_2_55PM.wav',
'arif':'browser-download-20261214T085649.446162565Z-1-Generated_Audio_December_14__2026_-_2_56PM.wav',
'rasel':'browser-download-20261214T085823.796887531Z-2-Generated_Audio_December_14__2026_-_2_58PM.wav',
'karim-chacha':'browser-download-20261214T085947.700132469Z-3-Generated_Audio_December_14__2026_-_2_59PM.wav'}
# Silence-gap midpoints, cross-checked with cached Whisper-tiny word times.
CUTS={'puchu':[2.8,5.2,7.25,9.1,11.37,14.27,16.17,18.45,21.3,23.97,26.12,28.55],
'arif':[1.82,4.27,6.3,8.99],'rasel':[3.0,5.95,8.22],'karim-chacha':[]}
def readwav(p):
 w=wave.open(str(p)); sr=w.getframerate(); ch=w.getnchannels()
 x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
 return sr,(x.reshape(-1,ch).mean(1) if ch>1 else x)
def trim(x,sr):
 hop=int(sr*.02); rms=np.array([np.sqrt((x[i:i+hop]**2).mean()) if len(x[i:i+hop]) else 0 for i in range(0,len(x),hop)])
 idx=np.where(rms>0.015)[0]
 if len(idx)==0: return x
 a=max(0,idx[0]*hop-int(sr*.04)); b=min(len(x),(idx[-1]+1)*hop+int(sr*.06)); return x[a:b]
def writewav(p,x,sr):
 with wave.open(str(p),'wb') as w:
  w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
  w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes())
data=json.loads((EP/'shot-list.json').read_text())
data['shots']=[s for s in data['shots'] if s.get('dialogue')]
# order of each speaker in dialogue
queues={}
for s in data['shots']:
 d=s['dialogue']; queues.setdefault(d['speaker'],[]).append(d)
audio=EP/'audio'; audio.mkdir(exist_ok=True)
manifest=[]; envelopes={}
for sp,ds in queues.items():
 sr,x=readwav(SRC/FILES[sp]); cuts=[0]+CUTS[sp]+[len(x)/sr]
 assert len(cuts)-1==len(ds),(sp,len(cuts)-1,len(ds))
 for d,a,b in zip(ds,cuts,cuts[1:]):
  seg=trim(x[int(a*sr):int(b*sr)],sr)
  seg=np.concatenate([np.zeros(int(sr*.22),dtype=np.float32),seg]) # action beat before line
  name=d['files'][0]; raw=audio/('raw-'+name); writewav(raw,seg,sr)
  subprocess.run(['ffmpeg','-y','-v','error','-i',str(raw),'-ar','44100','-ac','1',str(audio/name)],check=True)
  raw.unlink(); dur=len(seg)/sr; d['dur']=round(dur,3)
  manifest.append({'index':d['index'],'speaker':sp,'text':d['text'],'file':name,'duration':round(dur,3),'source':FILES[sp],'cut':[a,b]})
  hop=int(sr/24); env=[]
  for i in range(0,len(seg),hop): env.append(float(np.sqrt((seg[i:i+hop]**2).mean())))
  mx=max(env) or 1; envelopes[name]=[round(min(1,v/mx),3) for v in env]
  print(name,sp,round(dur,2),d['text'])
# mouthless speaking actors (single mouth, per-pose anchor already in shot-list)
for s in data['shots']:
 for a in s['actors']:
  if a.get('speaking'):
   char='karim-chacha' if a['img'].startswith('karim') else a['img'].split('-')[0]
   pose=f"{char}-{a.get('emotion','front')}"
   if (ROOT/'assets-library/mouthless'/f'{pose}.png').exists():
    a.pop('expressionImg',None); a['mouthless']=True; a['pose']=pose
# intro + outro hold shots
intro=copy.deepcopy(data['shots'][-1]); intro['dialogue']=None
intro.update(dur=1.7,hook='পুচুর উল্টা বুঝ',fx=['sparkle'],sfx=[{'file':'sparkle.wav','at':0.15,'vol':0.7},{'file':'pop.wav','at':0.5,'vol':0.6}])
for a in intro['actors']: a['speaking']=False
outro=copy.deepcopy(data['shots'][-1]); outro['dialogue']=None
outro.update(dur=2.0,hook='আবার দেখা হবে!',fx=['sparkle','paw'],sfx=[{'file':'applause.wav','at':0.1,'vol':0.55}])
for a in outro['actors']: a['speaking']=False
shots=[intro]+data['shots']+[outro]; t=0
for i,s in enumerate(shots):
 if s.get('dialogue'): s['dur']=round(max(2.2,s['dialogue']['dur']+0.6),3)
 s['start']=round(t,3); t+=s['dur']
data['shots']=shots; data['totalDur']=round(t,3)
eng=ROOT/'engine/episodes/yt04-kan-patla'; eng.mkdir(parents=True,exist_ok=True)
for d in (EP,eng):
 (d/'shot-list.json').write_text(json.dumps(data,ensure_ascii=False,indent=1))
 (d/'envelopes.json').write_text(json.dumps({'fps':24,'envelopes':envelopes},ensure_ascii=False))
(audio/'manifest.json').write_text(json.dumps({'lines':sorted(manifest,key=lambda z:z['index'])},ensure_ascii=False,indent=1))
print('total',data['totalDur'],'shots',len(shots))
