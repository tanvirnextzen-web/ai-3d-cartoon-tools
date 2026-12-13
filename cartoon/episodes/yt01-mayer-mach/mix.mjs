
import {execFileSync} from 'node:child_process'; import path from 'node:path';
import {fileURLToPath} from 'node:url'; import timeline from './src/timeline.json' with {type:'json'};
const here=path.dirname(fileURLToPath(import.meta.url));
const inputs=['-i',path.join(here,'video-only.mp4')];const filters=[],labels=[];
timeline.lines.forEach((line,i)=>{inputs.push('-i',path.join(here,'audio',line.file));
 const d=Math.round(line.start*1000);
 filters.push(`[${i+1}:a]aresample=44100,adelay=${d}|${d}[d${i}]`);labels.push(`[d${i}]`);});
const base=timeline.lines.length+1;
inputs.push('-i',path.join(here,'audio/music.wav'),'-i',path.join(here,'audio/ambience.wav'),'-i',path.join(here,'audio/sfx.wav'));
filters.push(`[${base}:a]volume=0.9[mus]`,`[${base+1}:a]volume=0.85[amb]`,`[${base+2}:a]volume=0.95[sfx]`);
filters.push(`${labels.join('')}amix=inputs=${labels.length}:normalize=0[dlg]`);
filters.push(`[dlg][mus][amb][sfx]amix=inputs=4:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]`);
execFileSync('ffmpeg',['-y','-v','error',...inputs,'-filter_complex',filters.join(';'),
 '-map','0:v','-map','[aout]','-vf','scale=1280:720:flags=lanczos,unsharp=5:5:0.6,fps=30','-c:v','libx264','-crf','18','-preset','medium','-c:a','aac','-b:a','160k','-t',String(timeline.totalDuration),
 path.join(here,'yt01-mayer-mach.mp4')],{stdio:'inherit'});
console.log('MIX_DONE');
