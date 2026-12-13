import fs from 'node:fs'; import path from 'node:path';
import {execFileSync} from 'node:child_process'; import {fileURLToPath} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
const script=JSON.parse(fs.readFileSync(path.join(here,'script.json'),'utf8'));
const VOICES={arif:{id:'avocado_v2:vdc_16748',speed:106},puchu:{id:'avocado_v2:lumi',speed:112},ma:{id:'avocado_v2:MAI_01',speed:102}};
const FPS=30; fs.mkdirSync(path.join(here,'audio'),{recursive:true});
const raw=[];
for(let i=0;i<script.lines.length;i++){const line=script.lines[i];
 const out=path.join(here,'audio',`line-${String(i+1).padStart(2,'0')}.mp3`);
 if(!fs.existsSync(out)){const v=VOICES[line.speaker];const speed=line.speed??v.speed;
  console.log(`TTS ${line.speaker} @${speed}: ${line.text}`);
  execFileSync('/opt/hatch/bin/tts',['speak','--voice',v.id,'--language','bn','--speed',String(speed),'--output',out,'--text-stdin'],{input:line.text,stdio:['pipe','inherit','inherit']});}
 const dur=parseFloat(execFileSync('ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',out]).toString().trim());
 const pcm=execFileSync('ffmpeg',['-v','error','-i',out,'-ac','1','-ar','16000','-f','s16le','-'],{maxBuffer:64*1024*1024});
 const spf=Math.floor(16000/FPS),envelope=[];
 for(let f=0;f*spf*2<pcm.length;f++){let sum=0,n=0;for(let s=0;s<spf;s++){const idx=(f*spf+s)*2;if(idx+1>=pcm.length)break;const v=pcm.readInt16LE(idx)/32768;sum+=v*v;n++;}
  envelope.push(Math.min(1,Math.sqrt(sum/Math.max(1,n))*3.4));}
 raw.push({...line,file:path.basename(out),duration:dur,envelope});
 console.log(i+1,line.speaker,dur.toFixed(2)+'s');}
let cursor=0.45; const lines=[]; let outroStart=0;
for(const l of raw){ if(l.outro){outroStart=cursor+0.9; cursor=outroStart+1.15;}
 lines.push({...l,start:cursor,end:cursor+l.duration}); cursor+=l.duration+(l.gapAfter??0.6);}
const total=outroStart+3.4;
const timeline={title:script.title,fps:FPS,totalDuration:total,totalFrames:Math.ceil(total*FPS),events:{outroStart,titleIn:outroStart+0.55},lines};
fs.writeFileSync(path.join(here,'src/timeline.json'),JSON.stringify(timeline));
console.log(`total ${total.toFixed(2)}s frames ${timeline.totalFrames}`); console.log('TIMELINE_DONE');
