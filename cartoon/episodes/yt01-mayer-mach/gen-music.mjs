
import fs from 'node:fs'; import path from 'node:path';
import {fileURLToPath} from 'node:url'; import timeline from './src/timeline.json' with {type:'json'};
const here=path.dirname(fileURLToPath(import.meta.url));
const SR=44100,DUR=timeline.totalDuration,N=Math.floor(SR*DUR),L=timeline.lines,out=timeline.events.outroStart;
function writeWav(file,Lch,Rch){const buf=Buffer.alloc(44+N*4);
 buf.write('RIFF',0);buf.writeUInt32LE(36+N*4,4);buf.write('WAVEfmt ',8);buf.writeUInt32LE(16,16);
 buf.writeUInt16LE(1,20);buf.writeUInt16LE(2,22);buf.writeUInt32LE(SR,24);buf.writeUInt32LE(SR*4,28);
 buf.writeUInt16LE(4,32);buf.writeUInt16LE(16,34);buf.write('data',36);buf.writeUInt32LE(N*4,40);
 for(let i=0;i<N;i++){buf.writeInt16LE(Math.max(-32767,Math.min(32767,Math.round(Lch[i]*32767))),44+i*4);
  buf.writeInt16LE(Math.max(-32767,Math.min(32767,Math.round(Rch[i]*32767))),46+i*4);}
 fs.writeFileSync(file,buf);console.log('wrote',path.basename(file));}
let seed=987654; const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647;};
const add=(Lch,Rch,t0,dur,fn,pan=0)=>{const start=Math.floor(t0*SR),len=Math.floor(dur*SR);
 for(let i=0;i<len&&start+i<N;i++){if(start+i<0)continue;const v=fn(i/SR);
  Lch[start+i]+=v*(1-Math.max(0,pan)*0.5);Rch[start+i]+=v*(1-Math.max(0,-pan)*0.5);}};
const tone=(f,amp=0.1,decay=4)=>tt=>(Math.sin(2*Math.PI*f*tt)+0.32*Math.sin(2*Math.PI*f*2*tt))*Math.exp(-tt*decay)*amp;
const chase=[[L[14].end,L[17].start],[L[23].end,L[28].end],[L[33].end,L[35].start]];
const inChase=t=>chase.some(([a,b])=>t>=a&&t<=b);
// music: pad + pluck melody, tempo up in chase
const ml=new Float32Array(N),mr=new Float32Array(N);
const chords=[[261.63,329.63,392],[293.66,369.99,440],[220,261.63,329.63],[174.61,220,349.23]];
for(let i=0;i<N;i++){const t=i/SR;const fade=Math.min(1,t/0.8)*Math.min(1,(DUR-t)/1.2);let v=0;
 for(let c=0;c<2;c++){const idx=Math.floor(t/2.2)+c,local=t-Math.floor(t/2.2)*2.2;
  const w=c===0?Math.min(1,local/0.8):Math.max(0,1-local/0.8);if(w<=0)continue;
  for(const f of chords[((idx%4)+4)%4])v+=w*(Math.sin(2*Math.PI*f*t)*0.5+Math.sin(2*Math.PI*f*2*t)*0.12);}
 ml[i]=mr[i]=v*0.036*fade;}
const melody=[659.25,783.99,880,783.99,659.25,587.33,659.25,523.25,587.33,659.25,783.99,1046.5,880,783.99,659.25,587.33];
let ni=0;
for(let t0=0.35;t0<out-0.3;){const f=melody[ni++%melody.length];const fast=inChase(t0);
 add(ml,mr,t0,0.9,tone(f,fast?0.09:0.072,5.2),(ni%2?0.35:-0.35));
 if(ni%2===0)add(ml,mr,t0,0.5,tone(f/2,0.05,6),0);
 if(fast)add(ml,mr,t0,0.18,tt=>Math.sin(2*Math.PI*120*tt)*Math.exp(-tt*22)*0.16,0); // chase drum
 t0+=fast?0.34:0.55;}
[523.25,659.25,783.99,1046.5].forEach((f,i)=>add(ml,mr,out+0.3+i*0.2,1.3,tone(f,0.13,3.2),(i-1.5)*0.3));
[523.25,659.25,783.99,1046.5].forEach(f=>add(ml,mr,out+1.0,2.6,tone(f,0.085,1.3),0));
writeWav(path.join(here,'audio/music.wav'),ml,mr);
// ambience + sizzle
const al=new Float32Array(N),ar=new Float32Array(N);let lp=0,lp2=0,hp=0;
const sizzleEnd=L[23].end;
for(let i=0;i<N;i++){const t=i/SR;const n=rnd()*2-1;
 lp+=(n-lp)*0.014;lp2+=(lp-lp2)*0.014;hp=n-hp*0.72;
 const breeze=lp2*0.4*(0.6+0.4*Math.sin(t*0.6));
 const sizzle=t<sizzleEnd?hp*0.05*(0.7+0.3*Math.sin(t*23)):0;
 const cricket=Math.sin(2*Math.PI*4200*t)*0.011*Math.max(0,Math.sin(t*13))*Math.max(0,Math.min(1,(t-out)/1.2));
 al[i]=breeze+sizzle+cricket;ar[i]=breeze*0.92+sizzle*0.85+cricket*0.8;}
const chirp=(t0,f0,amp=0.038)=>{for(let k=0;k<3;k++)add(al,ar,t0+k*0.21,0.15,tt=>
 Math.sin(2*Math.PI*f0*(1+0.35*Math.sin(tt*55))*tt)*Math.sin(Math.PI*tt/0.15)*amp,(rnd()-0.5)*1.2);};
for(let t0=0.8;t0<out;t0+=3.6+rnd()*3.2)chirp(t0,2400+rnd()*900);
writeWav(path.join(here,'audio/ambience.wav'),al,ar);
// SFX
const sl=new Float32Array(N),sr2=new Float32Array(N);
const splash=(t0,amp=0.55,pan=0)=>{let f1=0,f2=0;
 add(sl,sr2,t0,0.95,tt=>{const n=rnd()*2-1;f1+=(n-f1)*0.32;f2+=(f1-f2)*0.32;
  const env=Math.min(1,tt/0.05)*Math.exp(-tt*4.6);
  const blub=Math.sin(2*Math.PI*(420*Math.exp(-tt*7)+140)*tt)*Math.exp(-tt*9)*0.55;
  return(f2*1.5+blub)*env*amp;},pan);
 for(let k=0;k<7;k++)add(sl,sr2,t0+0.14+rnd()*0.45,0.22,tone(1500+rnd()*1600,0.045,16),pan+(rnd()-0.5));};
const boing=(t0,amp=0.32,f0=300)=>add(sl,sr2,t0,0.55,tt=>
 Math.sin(2*Math.PI*f0*(1+1.5*Math.exp(-tt*10))*tt+Math.sin(tt*42)*1.6)*Math.exp(-tt*7.5)*amp);
const pop=(t0,amp=0.4,f0=640)=>add(sl,sr2,t0,0.4,tt=>
 Math.sin(2*Math.PI*(f0*Math.exp(-tt*9)+170)*tt)*Math.exp(-tt*12)*amp);
const whoosh=(t0,amp=0.18,dur=0.7)=>{let f1=0;add(sl,sr2,t0,dur,tt=>{const n=rnd()*2-1;f1+=(n-f1)*0.12;
 return f1*Math.sin(Math.PI*Math.min(1,tt/dur))*amp*2.4;});};
const slide=(t0,up=true,amp=0.22,dur=0.65)=>add(sl,sr2,t0,dur,tt=>{
 const f=up?500+1100*(tt/dur):1600-1150*(tt/dur);
 return Math.sin(2*Math.PI*f*tt)*Math.sin(Math.PI*tt/dur)*amp;});
const crash=(t0,amp=0.5)=>{let f1=0;add(sl,sr2,t0,0.7,tt=>{const n=rnd()*2-1;f1+=(n-f1)*0.5;
 return f1*Math.exp(-tt*7)*amp;});
 [420,630,890,1240].forEach((f,i)=>add(sl,sr2,t0+i*0.03,0.5,tone(f,0.12,9),(i-1.5)*0.4));};
const bark=(t0,amp=0.4)=>{for(let k=0;k<2;k++)add(sl,sr2,t0+k*0.28,0.22,tt=>{
 const f=520*Math.exp(-tt*6)+180;return(Math.sin(2*Math.PI*f*tt)+0.6*Math.sign(Math.sin(2*Math.PI*f*tt)))*Math.exp(-tt*14)*amp*0.6;});};
const scratch=(t0)=>{let f1=0;add(sl,sr2,t0,0.45,tt=>{const n=rnd()*2-1;f1+=(n-f1)*0.7;
 return f1*Math.sin(Math.PI*tt/0.45)*0.34*Math.sin(tt*90);});};
const sparkle=t0=>[1568,2093,2637,3136].forEach((f,i)=>add(sl,sr2,t0+i*0.11,0.55,tone(f,0.06,7),(i-1.5)*0.4));
const rumble=(t0,amp=0.5)=>{add(sl,sr2,t0,1.0,tt=>{const f=62+38*Math.sin(tt*22)+18*Math.sin(tt*47);
 return(Math.sin(2*Math.PI*f*tt)+0.5*Math.sin(2*Math.PI*f*1.5*tt+1.3))*Math.min(1,tt/0.09)*Math.exp(-tt*2.6)*amp;});
 for(let k=0;k<5;k++)add(sl,sr2,t0+0.08+k*0.17,0.16,tone(150+k*36,0.16,14));};
const footsteps=(t0,dur,rate=0.2,amp=0.06)=>{for(let tt=0;tt<dur;tt+=rate)
 add(sl,sr2,t0+tt,0.09,x=>Math.sin(2*Math.PI*(95-x*260)*x)*Math.exp(-x*34)*amp);};
const sting=t0=>[392,311,262].forEach((f,i)=>add(sl,sr2,t0+i*0.16,0.5,tone(f,0.14,5),0));
const splashAt=L[6].end+1.15,sneezeAt=L[23].end-0.35,stealAt=L[33].end+0.55;
pop(0.5,0.36,720); boing(L[1].start,0.3,360);
rumble(L[3].start+0.4,0.5); rumble(L[10].start+0.5,0.52);
footsteps(L[6].start,1.2,0.18,0.06); slide(L[6].end+0.55,true,0.2,0.55);
splash(splashAt,0.66,0.1); splash(splashAt+0.15,0.45,0.45); pop(L[8].start,0.34,580);
boing(L[11].start,0.3,400); pop(L[13].start,0.3,640);
bark(L[14].end+0.3,0.45); footsteps(L[14].end,L[17].start-L[14].end,0.16,0.065);
whoosh(L[15].start,0.2); crash(L[15].end,0.42); whoosh(L[16].start,0.2);
scratch(L[17].start); sting(L[17].start+0.1); crash(L[17].end+0.4,0.55); boing(L[18].start,0.3,300);
footsteps(L[19].end,1.4,0.2,0.055); footsteps(L[21].end,L[22].start-L[21].end,0.34,0.04);
pop(L[22].start,0.36,700); slide(L[23].start+0.4,true,0.16,0.9);
whoosh(sneezeAt,0.34,0.8); slide(sneezeAt+0.1,true,0.26,0.8);
footsteps(L[23].end,L[28].end-L[23].end,0.15,0.065);
boing(L[24].end,0.4,320); pop(L[24].end,0.36,520);
boing(L[25].start+0.8,0.42,380); bark(L[25].start+0.9,0.38);
slide(L[26].end,false,0.22,0.6); pop(L[27].start,0.42,600); boing(L[27].start+0.15,0.34,300);
slide(L[28].start+0.7,false,0.24,0.55); crash(L[28].end-0.15,0.4); sparkle(L[28].end);
sparkle(L[31].end); boing(L[32].start,0.36,420); pop(L[32].start+0.4,0.34,660);
bark(stealAt,0.45); footsteps(L[33].end,L[35].start-L[33].end,0.15,0.065);
scratch(stealAt+0.1); sting(stealAt+0.2);
pop(L[36].start,0.36,620); boing(out+0.4,0.36,320); pop(out+0.95,0.42,660); sparkle(out+1.1);
writeWav(path.join(here,'audio/sfx.wav'),sl,sr2);
console.log('MUSIC_DONE');
