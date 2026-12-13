
import React from 'react';
import {AbsoluteFill,useCurrentFrame,useVideoConfig,interpolate,Easing} from 'remotion';
import {Boy,Cat,Mini,Ma,Dog} from './characters';
import {Background,Foreground,WaterPot,Stove} from './scene';
import timeline from './timeline.json';
const clamp01=(v:number)=>Math.max(0,Math.min(1,v));
const seg=(t:number,a:number,b:number)=>clamp01((t-a)/(b-a));
const ease=(v:number)=>Easing.inOut(Easing.cubic)(clamp01(v));
const easeOut=(v:number)=>Easing.out(Easing.cubic)(clamp01(v));
const backOut=(v:number)=>Easing.out(Easing.back(1.9))(clamp01(v));
const L=timeline.lines; const out=timeline.events.outroStart; const total=timeline.totalDuration;
const track=(t:number,keys:[number,number][])=>{if(t<=keys[0][0])return keys[0][1];
 for(let i=1;i<keys.length;i++){if(t<=keys[i][0]){const[t0,v0]=keys[i-1],[t1,v1]=keys[i];
  return v0+(v1-v0)*ease((t-t0)/Math.max(0.001,t1-t0));}}return keys[keys.length-1][1];};
const travel=(t:number,keys:[number,number][])=>{if(t<=keys[0][0])return keys[0][1];
 for(let i=1;i<keys.length;i++){if(t<=keys[i][0]){const[t0,v0]=keys[i-1],[t1,v1]=keys[i];
  const p=(t-t0)/Math.max(0.001,t1-t0);
  const e=p<0.15?(p/0.15)*(p/0.15)*0.15:p>0.88?1-(1-p)*(1-p)/0.12:p;
  return v0+(v1-v0)*clamp01(e);}}return keys[keys.length-1][1];};
const blinkAt=(t:number,o:number)=>{const c=(t+o)%2.9;return c<0.16?Math.sin(c/0.16*Math.PI):0;};
const mouthAt=(t:number,s:string)=>{const line=L.find(l=>l.speaker===s&&t>=l.start&&t<=l.end);if(!line)return 0;
 const f=Math.floor((t-line.start)*timeline.fps);const env=line.envelope as number[];
 return clamp01(((env[f-1]??0)*0.25+(env[f]??0)*0.5+(env[f+1]??0)*0.25)*1.35);};
const speaking=(t:number,s:string)=>L.some(l=>l.speaker===s&&t>=l.start&&t<=l.end)?1:0;
const win=(t:number,a:number,b:number)=>seg(t,a,a+0.25)*(1-seg(t,b-0.25,b));
const movingIn=(t:number,ws:[number,number][])=>Math.min(1,ws.reduce((a,[a0,b0])=>a+seg(t,a0,a0+0.2)*(1-seg(t,b0-0.18,b0+0.08)),0));

const Fish:React.FC<{flop:number;s?:number;fried?:number}>=({flop,s=1,fried=0})=>(
 <g transform={`rotate(${flop}) scale(${s})`}>
  <path d="M -52 0 Q -20 -30 26 -23 Q 58 -14 66 0 Q 58 14 26 23 Q -20 30 -52 0 Z" fill={fried>0.5?'#e8a13c':'#9fd8e8'} stroke="#38222e" strokeWidth={4.5} strokeLinejoin="round"/>
  <path d="M -50 0 L -82 -27 Q -72 0 -82 27 Z" fill={fried>0.5?'#c97c1e':'#4aa8c9'} stroke="#38222e" strokeWidth={4.5} strokeLinejoin="round"/>
  <path d="M -18 -24 Q 2 -40 24 -26 Q 4 -18 -18 -24 Z" fill={fried>0.5?'#c97c1e':'#4aa8c9'} stroke="#38222e" strokeWidth={4}/>
  <circle cx={46} cy={-6} r={6.5} fill="#241318"/><circle cx={48} cy={-8} r={2.2} fill="#fff"/>
  <ellipse cx={32} cy={8} rx={8} ry={5} fill="#ffb3c4" opacity={0.85}/>
  <path d="M 8 -20 Q 20 0 8 20 M -16 -22 Q -4 0 -16 22" fill="none" stroke={fried>0.5?'#a85f10':'#5fb6d9'} strokeWidth={4.5} opacity={0.8}/>
 </g>);
const Splash:React.FC<{t:number;at:number;x:number;y:number;s?:number}>=({t,at,x,y,s=1})=>{
 const p=seg(t,at,at+1.0); if(p<=0||p>=1)return null;
 return(<g transform={`translate(${x} ${y}) scale(${s})`} opacity={1-p*0.75}>
  {Array.from({length:34}).map((_,i)=>{const ang=(-178+i*5.6)*Math.PI/180;const dist=(70+(i%6)*38)*easeOut(p);
   return <circle key={i} cx={Math.cos(ang)*dist} cy={Math.sin(ang)*dist*0.95+p*p*230} r={10-p*4-(i%3)} fill={i%3?'#bfeaff':'#ffffff'}/>;})}
 </g>);};
const Stars:React.FC<{t:number;at:number;x:number;y:number}>=({t,at,x,y})=>{
 const p=seg(t,at,at+1.1); if(p<=0||p>=1)return null;
 return(<g transform={`translate(${x} ${y})`} opacity={1-p}>
  {[0,1,2,3,4].map(i=>{const a=t*7+i*1.26;return <text key={i} x={Math.cos(a)*52} y={Math.sin(a)*22-8} fontSize={34} fill="#ffd166" textAnchor="middle">★</text>;})}
 </g>);};
const PawPrint:React.FC<{x:number;y:number;s:number;o:number;rot:number}>=({x,y,s,o,rot})=>(
 <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`} opacity={o} fill="#fff3e2">
  <ellipse cx={0} cy={8} rx={15} ry={11.5}/><circle cx={-17} cy={-6} r={6.2}/><circle cx={-6} cy={-12} r={6.5}/>
  <circle cx={6} cy={-12} r={6.5}/><circle cx={17} cy={-6} r={6.2}/></g>);
const Rumble:React.FC<{t:number;at:number;x:number;y:number;s?:number}>=({t,at,x,y,s=1})=>{
 const p=seg(t,at,at+0.95); if(p<=0||p>=1)return null;
 return(<g transform={`translate(${x} ${y}) scale(${s})`} opacity={(1-p)*0.95} fill="none" stroke="#ff9e5e" strokeWidth={6} strokeLinecap="round">
  {[0,1,2].map(i=>{const r=22+p*62+i*22;return <path key={i} d={`M ${r*0.72} ${-r*0.72} A ${r} ${r} 0 0 1 ${r*0.72} ${r*0.72}`} opacity={1-i*0.28}/>;})}
  <text x={44} y={-70} fontSize={38} fontWeight={900} fill="#b9331d" stroke="none" transform={`rotate(-8 60 -50) scale(${0.7+backOut(p)*0.45})`}>গুড়গুড়!</text></g>);};
const Bucket:React.FC<{s?:number}>=({s=1})=>(
 <g transform={`scale(${s})`}>
  <path d="M -46 -78 L 46 -78 L 36 0 L -36 0 Z" fill="#4ecdc4" stroke="#1d6b66" strokeWidth={5} strokeLinejoin="round"/>
  <ellipse cx={0} cy={-78} rx={46} ry={11} fill="#bfeaff" stroke="#1d6b66" strokeWidth={4}/>
  <path d="M -46 -78 Q 0 -128 46 -78" fill="none" stroke="#607d8b" strokeWidth={6}/>
  <path d="M -40 -44 Q 0 -32 40 -44" fill="none" stroke="#ffffff" strokeWidth={6} opacity={0.65}/>
 </g>);

export const Cartoon:React.FC=()=>{
 const frame=useCurrentFrame(); const {fps}=useVideoConfig(); const t=frame/fps;
 const day=1-seg(t,out-0.4,out+0.9);
 const splashAt=L[6].end+1.15, bhuluIn=L[14].end+0.25, sneezeAt=L[23].end-0.35, stealAt=L[33].end+0.55;
 // PUCHU
 const puchuX=travel(t,[[0,520],[L[6].start,520],[L[6].end+0.8,716],[L[7].start,716],[L[9].start,560],
  [L[11].start,640],[L[14].end,640],[L[15].start,920],[L[15].end,1130],[L[16].start,780],[L[16].end,990],
  [L[17].start,650],[L[19].start,650],[L[20].end,780],[L[21].end,700],[L[22].start,445],[L[23].end,445],
  [L[24].end,780],[L[25].end,1050],[L[26].end,830],[L[27].end,760],[L[28].end,650],[L[30].start,545],
  [L[32].end,545],[L[33].end,650],[L[34].end,990],[L[35].end,760],[L[36].end,640],[out,640],[out+0.9,570],[total,570]]);
 const puchuMoving=movingIn(t,[[L[6].start,L[6].end+0.8],[L[8].end,L[9].start],[L[10].end,L[11].start],
  [L[14].end,L[17].start],[L[19].end,L[20].end],[L[21].end,L[22].start],[L[23].end,L[28].end],
  [L[29].end,L[30].start],[L[33].end,L[35].end],[out,out+0.9]]);
 const puchuFlip=track(t,[[0,-1],[L[6].start,-1],[L[6].start+0.3,1],[L[7].start,1],[L[7].start+0.3,-1],
  [L[14].end,-1],[L[14].end+0.3,1],[L[15].end,1],[L[15].end+0.3,-1],[L[16].start,-1],[L[16].start+0.3,1],
  [L[16].end,1],[L[16].end+0.3,-1],[L[20].end,-1],[L[23].end,-1],[L[23].end+0.3,1],[L[25].end,1],
  [L[25].end+0.3,-1],[L[27].end,-1],[L[33].end,-1],[L[33].end+0.3,1],[L[34].end,1],[L[34].end+0.3,-1],[out,-1],[out+0.4,1],[total,1]]);
 const chaseJump=(t>L[14].end&&t<L[17].start)?Math.abs(Math.sin(t*6.2))*34:0;
 const fishJump=(t>L[23].end&&t<L[28].end)?Math.abs(Math.sin(t*6.8))*38:0;
 const victory=win(t,L[32].start,L[33].start)*Math.abs(Math.sin(t*7.5))*44;
 const slipP=seg(t,L[28].start+0.7,L[28].end);
 const slipY=slipP>0&&slipP<1?Math.sin(slipP*Math.PI)*30:0;
 const outroJump=t>out+0.35&&t<out+1.25?Math.sin(seg(t,out+0.35,out+1.25)*Math.PI)*52:0;
 const sneak=win(t,L[21].start,L[23].start);
 const puchuY=628-chaseJump-fishJump-victory-outroJump-slipY-Math.abs(Math.sin(t*13))*9*puchuMoving+sneak*16;
 const wet=seg(t,splashAt,splashAt+0.4)*(1-seg(t,L[10].start,L[10].end));
 const shake=wet>0.1&&t<L[9].start?Math.sin(t*27)*3.2*wet:0;
 const bellyDance=win(t,L[3].start,L[5].end)*Math.sin(t*16)*5;
 const puchuSurprise=Math.max(win(t,L[1].start,L[2].start),win(t,L[17].start,L[18].start),
  win(t,sneezeAt,L[24].start),win(t,stealAt,L[34].start));
 const disguise=win(t,L[21].start,L[23].end);
 const drool=Math.max(win(t,L[2].start,L[5].end),win(t,L[10].start,L[11].start));
 // ARIF
 const arifX=travel(t,[[0,830],[L[10].end,830],[L[11].start,715],[L[14].end,715],[L[15].start,990],
  [L[15].end,830],[L[16].end,960],[L[17].start,840],[L[19].end,840],[L[20].start,930],[L[23].end,930],
  [L[24].end,1060],[L[25].end,900],[L[28].end,900],[L[29].end,830],[L[32].end,830],[L[33].start,720],
  [L[36].end,720],[out,720],[out+0.9,420],[total,420]]);
 const arifMoving=movingIn(t,[[L[10].end,L[11].start],[L[14].end,L[17].start],[L[19].end,L[20].start],
  [L[23].end,L[25].end],[L[32].end,L[33].start],[out,out+0.9]]);
 const arifWet=seg(t,splashAt+0.1,splashAt+0.5)*(1-seg(t,L[10].start,L[11].start));
 const arifLaugh=Math.max(win(t,L[9].start,L[10].start),win(t,L[29].start,L[30].start),win(t,L[35].start,L[36].start));
 const bucketHead=win(t,L[17].end+0.4,L[20].start);
 const shirtOn=win(t,L[15].end,L[18].start);
 const arifJump=(t>L[14].end&&t<L[17].start)?Math.abs(Math.sin(t*6.6+1))*30:0;
 // MA
 const maLaugh=Math.max(win(t,L[9].start,L[10].end),win(t,L[29].start,L[30].end),win(t,L[35].start,L[36].end));
 const maScold=win(t,L[17].start,L[18].start);
 const maX=travel(t,[[0,335],[L[36].end,335],[out,335],[out+0.9,300],[total,300]]);
 // BHULU
 const bhuluInP=seg(t,bhuluIn,bhuluIn+0.3);
 const bhuluX=travel(t,[[0,1420],[bhuluIn,1420],[L[15].start,1110],[L[15].end,900],[L[16].start,1040],
  [L[16].end,830],[L[17].start,1090],[L[23].end,1090],[L[24].end,950],[L[25].end,1140],[L[26].end,980],
  [L[28].end,1090],[L[33].end,1090],[stealAt+0.5,760],[L[34].start,1150],[L[34].end,1400],[total,1400]]);
 const bhuluMoving=movingIn(t,[[bhuluIn,L[17].start],[L[23].end,L[28].end],[L[33].end,L[34].end]]);
 const bhuluFlip=track(t,[[0,-1],[L[15].end,-1],[L[15].end+0.3,1],[L[16].start,1],[L[16].start+0.3,-1],
  [L[24].end,-1],[L[24].end+0.3,1],[L[25].end,1],[L[25].end+0.3,-1],[stealAt,-1],[stealAt+0.3,1],[total,1]]);
 const bhuluJump=(t>L[24].end&&t<L[26].end)?Math.abs(Math.sin(t*7.2))*52:0;
 const bhuluY=632-bhuluJump-Math.abs(Math.sin(t*14))*10*bhuluMoving;
 // FISH main
 const fishX=travel(t,[[0,185],[sneezeAt,185],[L[24].start+0.6,640],[L[24].end,1015],[L[25].start+0.8,1176],
  [L[25].end,1085],[L[26].end,900],[L[27].end,900],[L[28].start+0.9,760],[L[28].end,575],[total,575]]);
 const fishY=track(t,[[0,506],[sneezeAt,506],[L[24].start+0.6,300],[L[24].end,452],[L[25].start+0.8,330],
  [L[25].end,430],[L[26].end,332],[L[27].end,332],[L[28].start+0.9,470],[L[28].end,596],[total,596]]);
 const fishSpin=t>sneezeAt&&t<L[28].end?Math.sin(t*11)*38:Math.sin(t*3)*4;
 const fishGone=seg(t,L[31].end,L[31].end+0.4);
 const pieceIn=win(t,L[31].end,L[36].end);
 const pieceX=t<stealAt?track(t,[[L[31].end,500],[L[32].start,625],[L[33].end,650],[stealAt,675]]):bhuluX-58;
 const pieceY=t<stealAt?track(t,[[L[31].end,520],[L[32].start,548],[stealAt,560]]):bhuluY-92;
 // MINI outro
 const miniIn=seg(t,out+0.2,out+0.75);
 const miniX=travel(t,[[0,1180],[out,1180],[out+0.95,880],[total,845]]);
 const miniY=632-miniIn*Math.abs(Math.sin((t-out)*5.4))*30;
 // camera punch zooms
 const camScale=track(t,[[0,1.08],[L[2].start,1.08],[L[2].start+0.8,1.02],[splashAt,1.1],[L[8].start,1.12],
  [L[9].start,1.02],[L[14].end,1.0],[L[17].start,1.1],[L[18].start,1.12],[L[19].start,1.02],
  [L[22].start,1.12],[sneezeAt,1.16],[L[24].start,1.02],[L[27].start,1.14],[L[28].start,1.02],
  [stealAt,1.12],[L[34].start,1.02],[out+0.6,1.0],[total,1.02]]);
 const camX=track(t,[[0,-30],[L[2].start,-30],[L[2].start+0.8,0],[splashAt,-40],[L[9].start,0],
  [L[22].start,-90],[sneezeAt,-110],[L[24].start,0],[L[27].start,60],[L[28].start,0],[out,0],[total,0]]);
 const camY=track(t,[[0,36],[L[2].start,36],[L[2].start+0.8,0],[splashAt,24],[L[9].start,0],[out,0],[total,0]]);
 const activeLine=L.find(l=>t>=l.start-0.06&&t<=l.end+0.22&&!l.outro);
 const hookText=seg(t,0.55,0.95)*(1-seg(t,L[2].start,L[2].start+0.5));
 const titlePop=backOut(seg(t,out+0.5,out+1.2));
 const tagIn=easeOut(seg(t,out+1.05,out+1.6));
 const names:Record<string,{label:string;color:string}>={arif:{label:'আরিফ',color:'#f2603e'},puchu:{label:'পুচু',color:'#f68b2e'},ma:{label:'মা',color:'#0f7d8c'}};
 const potWobble=t>L[24].end-0.1&&t<L[24].end+1.4?Math.sin((t-L[24].end)*17)*7*Math.exp(-(t-L[24].end)*2.6):0;
 return(<AbsoluteFill style={{background:'#8fd0f5',fontFamily:"'Noto Sans Bengali','Hind Siliguri',sans-serif"}}>
  <svg width={1280} height={720} viewBox="0 0 1280 720">
   <defs><radialGradient id="vigW" cx="50%" cy="44%" r="80%">
    <stop offset="62%" stopColor="#000" stopOpacity={0}/><stop offset="100%" stopColor="#1d1030" stopOpacity={0.28}/></radialGradient>
   <radialGradient id="ffW"><stop offset="0%" stopColor="#fff3a0" stopOpacity={0.95}/>
    <stop offset="45%" stopColor="#ffe98a" stopOpacity={0.4}/><stop offset="100%" stopColor="#ffe98a" stopOpacity={0}/></radialGradient></defs>
   <g transform={`translate(${640+camX} ${420+camY}) scale(${camScale}) translate(-640 -420)`}>
    <Background t={t} day={day}/>
    <ellipse cx={maX+4} cy={636} rx={62} ry={12} fill="#5d4028" opacity={0.34}/>
    <ellipse cx={arifX+5} cy={636} rx={66} ry={12} fill="#5d4028" opacity={0.34}/>
    <ellipse cx={puchuX+4} cy={634} rx={74} ry={12} fill="#5d4028" opacity={0.34}/>
    {bhuluInP>0&&<ellipse cx={bhuluX+4} cy={638} rx={74} ry={12} fill="#5d4028" opacity={0.34*bhuluInP}/>}
    <g transform="translate(185 628) scale(0.92)"><Stove t={t}/></g>
    {/* plate on small table where fish lands */}
    <g transform="translate(575 628)">
     <rect x={-58} y={-34} width={116} height={14} rx={6} fill="#96603a" stroke="#4a2c18" strokeWidth={4}/>
     <path d="M -44 -20 L -52 0 M 44 -20 L 52 0" stroke="#7d4a2a" strokeWidth={10} strokeLinecap="round"/>
     <ellipse cx={0} cy={-40} rx={72} ry={15} fill="#e8eef2" stroke="#38222e" strokeWidth={4}/>
     <ellipse cx={0} cy={-44} rx={58} ry={11} fill="#ffffff"/>
    </g>
    {/* bucket prop */}
    {bucketHead<0.5&&<g transform={`translate(768 628) rotate(${t>splashAt&&t<L[7].start?Math.sin(t*9)*10:0})`} opacity={1-seg(t,out,out+0.4)}><Bucket s={0.95}/></g>}
    <g transform="translate(1015 630) scale(0.78)" opacity={1-seg(t,out,out+0.4)}><WaterPot t={t} wobble={potWobble}/></g>
    {/* MA */}
    <g transform={`translate(${maX} ${632-maLaugh*Math.abs(Math.sin(t*8))*7}) scale(0.6)`}>
     <Ma swing={0} bob={Math.sin(t*2.2)*2.5} mouth={Math.max(mouthAt(t,'ma'),maLaugh*(0.5+0.35*Math.abs(Math.sin(t*8))))}
      blink={blinkAt(t,1.9)} lookX={speaking(t,'puchu')||speaking(t,'arif')?0.7:0.2} lookY={0.15}
      smile={Math.max(maLaugh,0.5)} plate={0} sway={Math.sin(t*1.8)*2}/>
     {/* spatula in hand, blocks Puchu at hook */}
     <g transform={`translate(86 -252) rotate(${-18+Math.sin(t*5)*7-maScold*24})`}>
      <path d="M 0 0 L 74 -34" stroke="#7d5236" strokeWidth={11} strokeLinecap="round"/>
      <rect x={66} y={-58} width={52} height={40} rx={10} fill="#cfd8dc" stroke="#607d8b" strokeWidth={5}/>
     </g>
    </g>
    {/* ARIF */}
    <g transform={`translate(${arifX} ${632-arifJump-arifLaugh*Math.abs(Math.sin(t*8))*8}) scale(0.6)`}>
     <Boy swing={Math.sin(t*11)*arifMoving} bob={-Math.abs(Math.cos(t*11))*8*arifMoving}
      point={Math.max(win(t,L[11].start,L[12].start),win(t,L[24].start,L[25].start))}
      surprise={Math.max(win(t,splashAt,L[8].start),win(t,L[15].start,L[16].start),win(t,L[27].start,L[28].start))}
      mouth={Math.max(mouthAt(t,'arif'),arifLaugh*(0.5+0.35*Math.abs(Math.sin(t*8))))}
      blink={blinkAt(t,0.4)} lookX={t>out?0:speaking(t,'ma')?-0.75:-0.55} lookY={-0.05}
      hairBounce={Math.sin(t*21)*3*arifMoving} smile={Math.max(arifLaugh,seg(t,out,out+0.8))}
      angry={maScold*0.2} wave={t>out+0.6?Math.sin(t*7.5):undefined} holdBelly={win(t,L[4].start,L[5].end)}/>
     {shirtOn>0&&<g opacity={shirtOn} transform="translate(0 -318) rotate(-7)">
      <path d="M -58 -52 L 58 -52 L 74 62 Q 0 84 -74 62 Z" fill="#ff5d73" stroke="#38222e" strokeWidth={5} strokeLinejoin="round"/>
      <path d="M -58 -52 Q 0 -30 58 -52 L 54 -22 Q 0 -4 -54 -22 Z" fill="#ffffff" opacity={0.7}/></g>}
     {bucketHead>0&&<g opacity={bucketHead} transform="translate(0 -352) rotate(4) scale(1.25)"><Bucket s={1}/></g>}
     {arifWet>0.05&&Array.from({length:10}).map((_,i)=><circle key={'aw'+i} cx={-60+(i*31)%130} cy={-430+((t*240+i*47)%300)} r={4.4} fill="#bfeaff" opacity={arifWet*0.9}/>)}
    </g>
    {/* BHULU */}
    {bhuluInP>0&&bhuluX<1380&&<g opacity={bhuluInP} transform={`translate(${bhuluX} ${bhuluY}) scale(${bhuluFlip*0.78} 0.78)`}>
     <Dog swing={Math.sin(t*14)*bhuluMoving} bob={-Math.abs(Math.cos(t*14))*6*bhuluMoving}
      mouth={Math.max(bhuluMoving*0.7,win(t,L[17].start,L[19].start)*(0.5+0.3*Math.sin(t*9)))}
      blink={blinkAt(t,2.4)} lookX={-0.5} lookY={-0.1} tailSway={Math.sin(t*9)*16} happy={bhuluMoving}/>
    </g>}
    {/* PUCHU */}
    <g transform={`translate(${puchuX+shake+bellyDance} ${puchuY}) rotate(${slipP>0&&slipP<1?Math.sin(slipP*Math.PI)*-24:0} 0 -40) scale(${puchuFlip*0.8} ${0.8*(1-sneak*0.12)})`}>
     <Cat swing={Math.sin(t*13.5)*puchuMoving} bob={-Math.abs(Math.cos(t*13.5))*6*puchuMoving+Math.sin(t*2.4)*2.2-sneak*7}
      mouth={Math.max(mouthAt(t,'puchu'),puchuSurprise*0.55,drool*0.3)}
      blink={blinkAt(t,1.35)} lookX={t>out?0:-0.6} lookY={-0.25}
      tailSway={Math.sin(t*3.1)*9+puchuMoving*Math.sin(t*11)*14+disguise*Math.sin(t*8)*20}
      earPerk={puchuSurprise} happy={Math.max(victory,seg(t,out,out+0.8))}
      pawReach={Math.max(win(t,L[2].start,L[3].start)*0.9,sneak*0.5)}/>
     {drool>0.1&&<path d={`M 82 -72 q 3 ${16+Math.sin(t*6)*5} 0 30`} fill="none" stroke="#bfeaff" strokeWidth={6} strokeLinecap="round" opacity={drool*0.95}/>}
     {disguise>0&&<g opacity={disguise}>
      <path d="M 18 -196 Q 82 -262 148 -196 Q 112 -164 82 -178 Q 50 -164 18 -196 Z" fill="#3f9e5f" stroke="#2a6b47" strokeWidth={5} strokeLinejoin="round"/>
      <path d="M 30 -150 Q -30 -190 -62 -150 M 132 -150 Q 190 -196 218 -152" fill="none" stroke="#3f8a52" strokeWidth={13} strokeLinecap="round"/>
      {[-52,0,52].map((dx,i)=><ellipse key={i} cx={82+dx} cy={-196-Math.abs(dx)*0.2} rx={26} ry={15} fill={i%2?'#57a367':'#2f7d4f'} stroke="#2a6b47" strokeWidth={4} transform={`rotate(${dx*0.5} ${82+dx} -196)`}/>)}
     </g>}
     {wet>0.05&&Array.from({length:12}).map((_,i)=><circle key={'wd'+i} cx={-70+(i*37)%190} cy={-190+((t*260+i*53)%170)} r={4.6} fill="#bfeaff" opacity={wet*0.9}/>)}
    </g>
    {/* MINI outro only */}
    {miniIn>0&&<g opacity={miniIn} transform={`translate(${miniX} ${miniY}) scale(0.62)`}>
     <Mini mouth={0.35+0.3*Math.abs(Math.sin(t*6))} blink={blinkAt(t,2.1)} lookX={-0.3} lookY={-0.15} earFlop={0.45} happy={1}/></g>}
    {/* FISH */}
    {fishGone<1&&<g transform={`translate(${fishX} ${fishY})`} opacity={1-fishGone}><Fish flop={fishSpin} s={0.92} fried={seg(t,L[9].start,L[11].start)}/></g>}
    {pieceIn>0&&<g transform={`translate(${pieceX} ${pieceY})`} opacity={pieceIn}><Fish flop={Math.sin(t*8)*12} s={0.42} fried={1}/></g>}
    <Splash t={t} at={splashAt} x={716} y={560} s={1.25}/>
    <Splash t={t} at={splashAt+0.15} x={830} y={560} s={0.8}/>
    <Stars t={t} at={L[17].end+0.4} x={arifX} y={300}/>
    <Stars t={t} at={L[28].start+0.8} x={puchuX} y={500}/>
    <Rumble t={t} at={L[3].start+0.4} x={puchuX+56} y={548} s={0.8}/>
    <Rumble t={t} at={L[10].start+0.5} x={puchuX+56} y={548} s={0.8}/>
    {/* sneeze cloud */}
    {t>sneezeAt&&t<sneezeAt+0.9&&<g opacity={1-seg(t,sneezeAt,sneezeAt+0.9)}>
     {Array.from({length:16}).map((_,i)=>{const p=seg(t,sneezeAt,sneezeAt+0.9);
      return <circle key={i} cx={400-p*230-(i%5)*26} cy={500+Math.sin(i*2.3)*44*p} r={12+p*20} fill="#ffffff" opacity={0.75}/>;})}
    </g>}
    {t>out&&Array.from({length:8}).map((_,i)=>{const p=seg(t,out+0.1+i*0.13,out+0.45+i*0.13);
     return <PawPrint key={'pp'+i} x={130+i*140} y={664-Math.sin(p*Math.PI)*34+(i%2)*20} s={0.65+p*0.3} o={p*0.95} rot={-16+i*5}/>;})}
    {t>out&&Array.from({length:24}).map((_,i)=>{const x=50+((i*173)%1180)+Math.sin(t*1.6+i*2.1)*20;
     const y=120+((i*211)%460)+Math.cos(t*2.1+i*1.7)*16;const tw=0.35+0.65*Math.abs(Math.sin(t*3.2+i*1.9));
     return(<g key={'ff'+i} opacity={seg(t,out+0.25,out+1.0)*tw}><circle cx={x} cy={y} r={15} fill="url(#ffW)"/><circle cx={x} cy={y} r={3.4} fill="#fff3a0"/></g>);})}
    <Foreground t={t}/>
   </g>
   <rect x={0} y={0} width={1280} height={720} fill="url(#vigW)"/>
  </svg>
  <div style={{position:'absolute',top:34,left:0,right:0,textAlign:'center',opacity:hookText,
   transform:`scale(${0.8+backOut(hookText)*0.2}) rotate(-2deg)`,color:'#fff',fontSize:74,fontWeight:900,lineHeight:1.25,
   textShadow:'0 5px 0 #b9331d, 0 10px 34px rgba(0,0,0,0.55)'}}>মাছটা পাবে?!</div>
  {t>out&&<div style={{position:'absolute',top:52,left:0,right:0,textAlign:'center'}}>
   <div style={{opacity:Math.min(1,titlePop*1.6),transform:`scale(${0.55+titlePop*0.45}) rotate(${(1-titlePop)*-4}deg)`,
    color:'#fff',fontSize:88,fontWeight:900,lineHeight:1.3,textShadow:'0 5px 0 #b9331d, 0 10px 38px rgba(0,0,0,0.6)'}}>পুচুর উল্টা বুঝ</div>
   <div style={{opacity:tagIn,transform:`translateY(${(1-tagIn)*16}px)`,color:'#ffe9a8',fontSize:36,fontWeight:800,marginTop:6,
    textShadow:'0 3px 18px rgba(0,0,0,0.65)'}}>প্রতিদিন হাসির কার্টুন গল্প, সব বাংলায়!</div></div>}
  {activeLine&&(()=>{const words=activeLine.text.split(' ');const weights=words.map(w=>Math.max(2,w.length));
   const totalW=weights.reduce((a,b)=>a+b,0);const prog=clamp01((t-activeLine.start)/activeLine.duration);
   let acc=0;const pop=backOut(seg(t,activeLine.start,activeLine.start+0.28));const nm=names[activeLine.speaker];
   return(<div style={{position:'absolute',left:0,right:0,bottom:30,display:'flex',justifyContent:'center',
    transform:`scale(${0.94+pop*0.06})`,opacity:pop}}>
    <div style={{background:'rgba(24,14,38,0.76)',borderRadius:24,padding:'9px 22px 11px',maxWidth:980,textAlign:'center',
     boxShadow:'0 10px 34px rgba(0,0,0,0.35)',border:'2px solid rgba(255,255,255,0.16)'}}>
     <span style={{display:'inline-block',verticalAlign:'middle',marginRight:12,background:nm.color,color:'#fff',
      borderRadius:999,padding:'2px 16px 4px',fontSize:23,fontWeight:800}}>{nm.label}</span>
     {words.map((w,i)=>{const startW=acc/totalW;acc+=weights[i];const on=prog>=startW;
      return <span key={i} style={{fontSize:34,fontWeight:800,lineHeight:1.38,color:on?'#ffd166':'rgba(255,255,255,0.88)',
       textShadow:on?'0 2px 14px rgba(255,209,102,0.55)':'none'}}>{w}{i<words.length-1?' ':''}</span>;})}
    </div></div>);})()}
 </AbsoluteFill>);
};

export const Thumbnail:React.FC=()=>(
 <AbsoluteFill style={{background:'#8fd0f5',fontFamily:"'Noto Sans Bengali','Hind Siliguri',sans-serif"}}>
  <svg width={1280} height={720} viewBox="0 0 1280 720">
   <Background t={2} day={1}/>
   <g transform="translate(185 628) scale(0.92)"><Stove t={2}/></g>
   <g transform="translate(335 640) scale(0.62)"><Ma swing={0} bob={0} mouth={0.7} blink={0} lookX={0.7} lookY={0.1} smile={0.8} plate={0} sway={0}/></g>
   <g transform="translate(610 648) scale(-1.55 1.55)">
    <Cat swing={0} bob={0} mouth={0.85} blink={0} lookX={-0.7} lookY={-0.3} tailSway={14} earPerk={1} happy={1} pawReach={1}/></g>
   <g transform="translate(1010 300)"><Fish flop={-16} s={2.1} fried={1}/></g>
   <path d="M 830 470 Q 930 380 960 330" fill="none" stroke="#ffffff" strokeWidth={9} strokeDasharray="4 22" strokeLinecap="round" opacity={0.9}/>
   <Foreground t={2}/>
  </svg>
  <div style={{position:'absolute',top:26,left:36,transform:'rotate(-3deg)',color:'#fff',fontSize:104,fontWeight:900,lineHeight:1.22,
   textShadow:'0 6px 0 #b9331d, 0 12px 40px rgba(0,0,0,0.6)'}}>মাছটা<br/>পাবে?!</div>
  <div style={{position:'absolute',bottom:30,right:38,background:'#b9331d',color:'#fff',borderRadius:999,
   padding:'8px 30px 12px',fontSize:38,fontWeight:900,boxShadow:'0 10px 30px rgba(0,0,0,0.4)'}}>পুচুর উল্টা বুঝ</div>
 </AbsoluteFill>);
