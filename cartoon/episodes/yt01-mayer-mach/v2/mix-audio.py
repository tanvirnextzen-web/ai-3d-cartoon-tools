#!/usr/bin/env python3
"""V2 audio: placeholder TTS (swap-ready) + synthesized music/SFX, loudnorm -16 LUFS.
Swap: put Google AI Studio WAVs as audio/line-XX.wav and rerun; timing unchanged."""
import subprocess, os, math, struct, wave
HERE=os.path.dirname(os.path.abspath(__file__)); AUD=os.path.join(HERE,'audio'); os.makedirs(AUD,exist_ok=True)
LINES=[(1.2,'puchu','ওয়াও! ইলিশ মাছ ভাজা!'),(3.4,'ma','উঁহু! গরম কড়াই, দূরে থাকো!'),
(6.0,'puchu','মা, এক টুকরা দাও না!'),(9.0,'arif','আমার পেটও বাজনা বাজাচ্ছে!'),
(12.0,'ma','আগে হাত ধুয়ে আসো, তারপর!'),(15.0,'puchu','হাত ধোয়া? এক সেকেন্ড!'),
(21.5,'arif','আরে! আমাকে ভেজালে কেন?!'),(24.5,'puchu','দেখো মা! পুরো শরীর ধোয়া!'),
(27.5,'ma','হা হা! মাছ এখনো ভাজা হয়নি!'),(31.0,'arif','আমার কাছে দারুণ বুদ্ধি আছে!'),
(34.0,'puchu','বলো বলো! তাড়াতাড়ি!'),(36.5,'arif','ভুলুকে ডাকি, মা ব্যস্ত হবে!'),
(52.0,'ma','এই! থামো সবাই!'),(55.0,'arif','আমার বুদ্ধি আমাকেই ফাঁসালো!'),
(60.0,'puchu','এবার গাছ হয়ে যাই!'),(68.0,'ma','গাছের লেজ নড়ে কেন?'),
(82.0,'puchu','হা... হা... হাঁচি!'),(98.0,'arif','মাছ আমার মাথায়!'),
(108.0,'ma','নাও পুচু, সবচেয়ে বড় টুকরা!'),(113.0,'puchu','ইয়াহু! আমি জিতলাম!'),
(118.0,'arif','আমাকে এক কামড় দাও!'),(122.0,'puchu','ভুলু! ওটা আমার ছিল!'),
(126.0,'puchu','আমি তো উল্টাই বুঝলাম!')]
VOICES={'arif':('avocado_v2:vdc_16748',112),'puchu':('avocado_v2:lumi',118),'ma':('avocado_v2:MAI_01',106)}
for i,(t,who,text) in enumerate(LINES,1):
    wav=os.path.join(AUD,f'line-{i:02d}.wav'); mp3=os.path.join(AUD,f'line-{i:02d}.mp3')
    if os.path.exists(wav): continue
    if not os.path.exists(mp3):
        v,sp=VOICES[who]
        subprocess.run(['/opt/hatch/bin/tts','speak','--voice',v,'--language','bn','--speed',str(sp),
                        '--output',mp3,'--text-stdin'],input=text.encode(),check=True)
# music + sfx synth (fast cartoon tempo, chase sections faster)
SR=44100; DUR=132.0; N=int(SR*DUR); buf=[0.0]*N
def tone(t0,f0,f1,dur,amp,waveform='sine'):
    s=int(t0*SR)
    for i in range(int(dur*SR)):
        if s+i>=N: break
        tt=i/SR; f=f0+(f1-f0)*(i/(dur*SR)); ph=2*math.pi*f*tt
        v=math.sin(ph) if waveform=='sine' else (1 if math.sin(ph)>0 else -1)*.6
        buf[s+i]+=amp*v*math.exp(-2.2*tt/dur)
def noise(t0,dur,amp,lp=0.2):
    s=int(t0*SR); last=0
    import random; random.seed(int(t0*100))
    for i in range(int(dur*SR)):
        if s+i>=N: break
        last=last*(1-lp)+random.uniform(-1,1)*lp
        buf[s+i]+=amp*last*math.exp(-1.8*i/(dur*SR))
# bouncy melody loop (C major pentatonic), tempo up in chase 38-58, 82-96, 119-128
notes=[523,587,659,784,659,587,523,440]
t=0.0; idx=0
while t<DUR-1:
    fast=(38<t<58)or(82<t<96)or(119<t<128)
    step=0.21 if fast else 0.30
    tone(t,notes[idx%len(notes)],notes[idx%len(notes)],step*1.8,0.10,'square')
    tone(t,notes[idx%len(notes)]/2,notes[idx%len(notes)]/2,step*1.8,0.12)
    if idx%2==0: noise(t,0.05,0.10,0.9)
    t+=step; idx+=1
# SFX map
for t0 in [2.0,17.8,39.7,44.35,49.55,82.05,83.3,87.85,92.45,94.8]: tone(t0,900,180,0.28,0.35)          # boing/crash
for t0 in [1.7,16.4,24.2,46.2,86.4,104.5,125.4]: tone(t0,300,1200,0.35,0.22)                          # slide up
for t0 in [17.8,19.5,82.7,92.45]: noise(t0,0.55,0.5,0.35)                                              # splash/dust
for t0 in [38.6,40.9,42.6,44.9,84.4,119.8,122.4]: tone(t0,220,140,0.16,0.4,'square'); tone(t0+0.2,220,140,0.16,0.4,'square')  # bark-ish
tone(81.2,500,1500,0.8,0.18); noise(82.05,0.4,0.7,0.8)                                                 # sneeze
for t0 in [52.0,68.0,98.0,120.6]: tone(t0,1400,900,0.3,0.25)                                           # sting
with wave.open(os.path.join(AUD,'music-sfx.wav'),'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b''.join(struct.pack('<h',max(-32767,min(32767,int(v*20000)))) for v in buf))
# mix dialogue at timings over music, loudnorm
inputs=['-i',os.path.join(AUD,'music-sfx.wav')]; filt=[]; labels=['[0:a]volume=0.55[m]']
for i,(t,who,text) in enumerate(LINES,1):
    f=os.path.join(AUD,f'line-{i:02d}.wav')
    if not os.path.exists(f): f=os.path.join(AUD,f'line-{i:02d}.mp3')
    inputs+=['-i',f]
    filt.append(f'[{i}:a]adelay={int(t*1000)}:all=1,volume=1.25[d{i}]')
mix='[m]'+''.join(f'[d{i}]' for i in range(1,len(LINES)+1))+f'amix=inputs={len(LINES)+1}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[out]'
cmd=['ffmpeg','-y','-v','error']+inputs+['-filter_complex',';'.join(labels+filt+[mix]),'-map','[out]','-t','132',
     os.path.join(AUD,'final-audio.wav')]
subprocess.run(cmd,check=True); print('AUDIO_DONE')
