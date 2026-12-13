#!/usr/bin/env python3
"""Mix v3 audio: per-line dialogue at shot starts + real SFX + BGM ducked + ambience."""
import json, os, subprocess
EP=os.path.dirname(os.path.abspath(__file__))
LIB=os.path.abspath(f'{EP}/../../../assets-library/sfx')
data=json.load(open(f'{EP}/shot-list.json')); total=data['totalDur']
inputs=[]; filters=[]; labels=[]
def add(path, delay, vol, tag):
    i=len(inputs); inputs.append(path)
    filters.append(f"[{i}:a]aresample=44100,volume={vol},adelay={int(delay*1000)}|{int(delay*1000)}[{tag}]")
    labels.append(tag)
# dialogue
for si,s in enumerate(data['shots']):
    if s['dialogue']:
        for fi,f in enumerate(s['dialogue']['files']):
            add(f"{EP}/audio/{f}", s['start'], 1.15 if len(s['dialogue']['files'])==1 else 0.95, f"d{si}_{fi}")
    for ei,e in enumerate(s.get('sfx',[])):
        add(f"{LIB}/{e['file']}", s['start']+e['at'], e['vol'], f"s{si}_{ei}")
# BGM loop + ambience (looped inputs handled via -stream_loop in cmd construction below)
bgm_i=len(inputs); inputs.append(f"{LIB}/bgm-quirky-loop.wav")
amb_i=len(inputs); inputs.append(f"{LIB}/village-ambience.wav")
filters.append(f"[{bgm_i}:a]aresample=44100,atrim=0:{total},volume=0.16[bgmraw]")
filters.append(f"[{amb_i}:a]aresample=44100,atrim=0:{total},volume=0.05[amb]")
dlg=''.join(f'[{l}]' for l in labels if l.startswith('d'))
filters.append(f"{dlg}amix=inputs={sum(1 for l in labels if l.startswith('d'))}:duration=longest:normalize=0,acompressor=threshold=0.25:ratio=3[dlg]")
filters.append("[bgmraw][dlg]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[bgm]")
sfx=''.join(f'[{l}]' for l in labels if l.startswith('s'))
filters.append(f"{sfx}amix=inputs={sum(1 for l in labels if l.startswith('s'))}:duration=longest:normalize=0[sfx]")
filters.append(f"[dlg][bgm][sfx][amb]amix=inputs=4:duration=longest:normalize=0,atrim=0:{total},loudnorm=I=-16:TP=-1.5:LRA=11[out]")
cmd=['ffmpeg','-y','-loglevel','error']
for i,p in enumerate(inputs):
    if i in (bgm_i,amb_i): cmd+=['-stream_loop','-1']
    cmd+=['-i',p]
cmd+=['-filter_complex',';'.join(filters),'-map','[out]','-c:a','pcm_s16le',f'{EP}/audio-mix.wav']
print('inputs',len(inputs),'total',total)
subprocess.run(cmd,check=True)
# mux
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{EP}/video-only.mp4','-i',f'{EP}/audio-mix.wav',
 '-c:v','copy','-c:a','aac','-b:a','160k','-shortest',f'{EP}/yt02-hater-panch-v3-final.mp4'],check=True)
print('MIX_DONE')
