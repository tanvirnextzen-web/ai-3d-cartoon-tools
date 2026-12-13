import React from 'react';
const rnd=(s:number)=>{const x=Math.sin(s*127.1+311.7)*43758.5453;return x-Math.floor(x);};
const Cloud:React.FC<{x:number;y:number;s:number;warm:string}>=({x,y,s,warm})=>(
 <g transform={`translate(${x} ${y}) scale(${s})`} opacity={0.95}>
  <circle cx={-52} cy={8} r={34} fill={warm}/><circle cx={-18} cy={-12} r={44} fill={warm}/>
  <circle cx={24} cy={-6} r={40} fill={warm}/><circle cx={58} cy={10} r={30} fill={warm}/>
  <ellipse cx={2} cy={16} rx={78} ry={22} fill={warm}/></g>);
const Tree:React.FC<{x:number;y:number;s:number}>=({x,y,s})=>{
 const greens=['#2f6b46','#3a7d50','#478f5a','#57a367'];
 const blobs:[number,number,number][]=[[0,-150,74],[-58,-112,54],[58,-112,56],[-30,-178,56],[34,-182,58],[0,-205,52],[-78,-76,42],[80,-78,44]];
 return(<g transform={`translate(${x} ${y}) scale(${s})`}>
  <path d="M -13 0 Q -8 -70 -20 -118 L -4 -122 Q 2 -80 4 -40 Q 12 -84 30 -116 L 42 -108 Q 18 -62 16 0 Z" fill="#5d3a26"/>
  {blobs.map(([cx,cy,r],i)=><circle key={i} cx={cx} cy={cy} r={r} fill={greens[i%4]}/>)}
  {Array.from({length:10}).map((_,i)=><circle key={'d'+i} cx={-80+rnd(x+i*3)*160} cy={-215+rnd(x+i*7)*130} r={4+rnd(i+x)*5} fill={i%3?'#6fbf7d':'#ffd166'} opacity={0.8}/>)}
 </g>);};

export const Background:React.FC<{t:number;day?:number}>=({t,day=1})=>{
 const noon=day>0.5;
 return(<g><defs>
  <linearGradient id="skyW" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0%" stopColor={noon?'#3f8fe0':'#3d4a8f'}/><stop offset="45%" stopColor={noon?'#8fd0f5':'#e2707a'}/>
   <stop offset="78%" stopColor={noon?'#d8f2fb':'#ff9e5e'}/><stop offset="100%" stopColor="#ffd166"/></linearGradient>
  <radialGradient id="sunW"><stop offset="0%" stopColor="#fff3c4" stopOpacity={0.95}/>
   <stop offset="35%" stopColor="#ffd166" stopOpacity={0.5}/><stop offset="100%" stopColor="#ff9e5e" stopOpacity={0}/></radialGradient>
  <linearGradient id="yardW" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0%" stopColor="#e0aa6e"/><stop offset="55%" stopColor="#c98d54"/><stop offset="100%" stopColor="#a86a3e"/></linearGradient>
  <linearGradient id="wallW" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0%" stopColor="#fdf0d5"/><stop offset="100%" stopColor="#f2d5a0"/></linearGradient>
  <linearGradient id="roofW" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0%" stopColor="#b8c4cc"/><stop offset="100%" stopColor="#7d8b94"/></linearGradient>
 </defs>
 <rect x={-260} y={-180} width={1800} height={760} fill="url(#skyW)"/>
 {!noon&&Array.from({length:40}).map((_,i)=><circle key={'s'+i} cx={-80+rnd(i*3.1)*1440} cy={-20+rnd(i*5.7)*260} r={1.4+rnd(i)*1.8} fill="#fff" opacity={0.3+0.45*Math.abs(Math.sin(t*1.4+i))}/>)}
 <circle cx={noon?1120:980} cy={noon?110:430} r={noon?170:240} fill="url(#sunW)"/>
 <circle cx={noon?1120:980} cy={noon?110:430} r={noon?48:62} fill="#fff6d8"/>
 <Cloud x={240+Math.sin(t*0.11)*10} y={105} s={0.85} warm={noon?'#ffffff':'#f6c6c0'}/>
 <Cloud x={760+Math.sin(t*0.09+2)*12} y={70} s={0.62} warm={noon?'#ffffff':'#e8b8d4'}/>
 <Cloud x={1180} y={210} s={0.5} warm={noon?'#f4fbff':'#ffc9a3'}/>
 {[0,1,2].map(i=>{const bx=420+i*70+t*10,by=150+i*30+Math.sin(t*2+i*2)*6,flap=Math.sin(t*9+i*1.7)*7;
  return <path key={'b'+i} d={`M ${bx-15} ${by+flap} Q ${bx} ${by-8} ${bx+2} ${by} Q ${bx+6} ${by-8} ${bx+20} ${by+flap}`} fill="none" stroke="#3a2b4d" strokeWidth={3.6} strokeLinecap="round" opacity={0.75}/>})}
 <Tree x={-30} y={560} s={0.95}/><Tree x={1310} y={565} s={1.05}/>
 {/* house */}
 <g>
  <rect x={90} y={300} width={620} height={270} fill="url(#wallW)" stroke="#8a6a44" strokeWidth={5}/>
  <path d="M 50 318 L 400 180 L 750 318 L 700 352 L 400 238 L 100 352 Z" fill="url(#roofW)" stroke="#5f6d75" strokeWidth={5} strokeLinejoin="round"/>
  {Array.from({length:11}).map((_,i)=><path key={'rf'+i} d={`M ${110+i*58} 330 L ${300+i*20} 228`} fill="none" stroke="#93a5ae" strokeWidth={4} opacity={0.7}/>)}
  <rect x={90} y={532} width={620} height={40} fill="#c98d54" stroke="#8a6a44" strokeWidth={4}/>
  <g><rect x={150} y={380} width={120} height={160} rx={8} fill="#7d4a2a" stroke="#4a2c18" strokeWidth={6}/>
   <rect x={166} y={396} width={88} height={62} rx={6} fill="#96603a" stroke="#4a2c18" strokeWidth={4}/>
   <rect x={166} y={468} width={88} height={58} rx={6} fill="#96603a" stroke="#4a2c18" strokeWidth={4}/>
   <circle cx={254} cy={464} r={8} fill="#ffd166" stroke="#8a6a1e" strokeWidth={3.5}/>
   {[0,1,2,3,4].map(i=><circle key={'mg'+i} cx={162+i*24} cy={370-Math.sin(i/4*Math.PI)*10} r={8} fill={i%2?'#ffb703':'#fb8500'} stroke="#c25a0e" strokeWidth={2.5}/>)}</g>
  <g><rect x={360} y={386} width={150} height={118} rx={8} fill="#a8dcf0" stroke="#4a2c18" strokeWidth={6}/>
   <path d="M 360 386 Q 400 446 390 504 L 360 504 Z" fill="#ff8fab" opacity={0.92}/>
   <path d="M 510 386 Q 470 446 480 504 L 510 504 Z" fill="#ff8fab" opacity={0.92}/>
   <rect x={348} y={502} width={174} height={14} rx={6} fill="#7d4a2a" stroke="#4a2c18" strokeWidth={4}/></g>
  <g><rect x={580} y={396} width={96} height={92} rx={8} fill="#a8dcf0" stroke="#4a2c18" strokeWidth={6}/>
   <path d="M 580 396 Q 612 442 604 488 L 580 488 Z" fill="#4ecdc4" opacity={0.92}/>
   <path d="M 676 396 Q 644 442 652 488 L 676 488 Z" fill="#4ecdc4" opacity={0.92}/></g>
 </g>
 {/* clothesline right */}
 <g><path d="M 770 330 Q 980 368 1200 322" fill="none" stroke="#5f4a38" strokeWidth={4}/>
  <rect x={1192} y={268} width={16} height={310} fill="#7d5236" stroke="#4a2c18" strokeWidth={4}/>
  <rect x={762} y={282} width={16} height={296} fill="#7d5236" stroke="#4a2c18" strokeWidth={4}/>
  {[{x:830,w:84,h:112,c:'#ff5d73',d:0},{x:950,w:76,h:96,c:'#4ecdc4',d:1.4},{x:1060,w:66,h:104,c:'#ffd166',d:2.6}].map((cl,i)=>{
   const sway=Math.sin(t*1.9+cl.d)*7; const topY=340+Math.sin((cl.x-770)/430*Math.PI)*18;
   return(<g key={'cl'+i}>
    <path d={`M ${cl.x} ${topY} L ${cl.x+cl.w} ${topY-4} L ${cl.x+cl.w+sway} ${topY+cl.h} Q ${cl.x+cl.w/2+sway*1.4} ${topY+cl.h+14} ${cl.x+sway} ${topY+cl.h} Z`} fill={cl.c} stroke="#38222e" strokeWidth={4} strokeLinejoin="round" opacity={0.96}/>
    <rect x={cl.x+6} y={topY-12} width={9} height={20} rx={3} fill="#c98d54" stroke="#7d4a2a" strokeWidth={2.5}/>
    <rect x={cl.x+cl.w-15} y={topY-15} width={9} height={20} rx={3} fill="#c98d54" stroke="#7d4a2a" strokeWidth={2.5}/></g>);})}
 </g>
 {/* banana plant */}
 <g transform="translate(1246 580) scale(0.72)">
  <path d="M 0 0 Q -6 -120 4 -210" fill="none" stroke="#3f8a52" strokeWidth={20} strokeLinecap="round"/>
  {[-70,-38,-8,24,56].map((a,i)=><path key={'bn'+i} transform={`rotate(${a+Math.sin(t*1.5+i)*3} 0 -205)`} d="M 0 -205 Q -26 -320 6 -392 Q 34 -316 14 -208 Z" fill={i%2?'#57a367':'#3f9e5f'} stroke="#2a6b47" strokeWidth={4} strokeLinejoin="round"/>)}
 </g>
 {/* courtyard */}
 <path d="M -300 566 Q 640 522 1580 566 L 1580 900 L -300 900 Z" fill="url(#yardW)"/>
 <path d="M -300 566 Q 640 522 1580 566" fill="none" stroke="#f2d5a0" strokeWidth={7} opacity={0.8}/>
 {Array.from({length:6}).map((_,i)=><path key={'sw'+i} d={`M ${-80+i*40} ${632+i*26} Q 640 ${592+i*26} ${1360-i*36} ${632+i*26}`} fill="none" stroke="#b87f4a" strokeWidth={5} opacity={0.5}/>)}
 {Array.from({length:36}).map((_,i)=><ellipse key={'st'+i} cx={-160+rnd(i*3.7)*1600} cy={586+rnd(i*5.3)*130} rx={8+rnd(i)*18} ry={3.5+rnd(i*2)*4.5} fill="#9a6538" opacity={0.38}/>)}
 {Array.from({length:36}).map((_,i)=>{const x=-180+rnd(i*4.7)*1640,y=572+rnd(i*6.1)*54;
  return <path key={'g'+i} transform={`translate(${x} ${y}) scale(${0.55+rnd(i*2)*0.65})`} d="M0 0 Q-4 -26 -14 -38 M0 0 Q0 -30 4 -46 M0 0 Q6 -24 16 -34" fill="none" stroke={i%2?'#57a367':'#3f8a52'} strokeWidth={5} strokeLinecap="round"/>})}
 {/* haystack right */}
 <g transform="translate(1176 626) scale(0.82)">
  <path d="M -78 0 Q -70 -128 0 -158 Q 72 -126 80 0 Z" fill="#e8c15a" stroke="#b8912e" strokeWidth={5} strokeLinejoin="round"/>
  {Array.from({length:9}).map((_,i)=><path key={'hs'+i} d={`M ${-64+i*16} -6 Q ${-52+i*13} ${-90-Math.sin(i/8*Math.PI)*40} ${-30+i*8} ${-128+Math.abs(i-4)*9}`} fill="none" stroke="#c9a227" strokeWidth={4.5} opacity={0.75} strokeLinecap="round"/>)}
 </g>
 </g>);};

export const Foreground:React.FC<{t:number}>=({t})=>(
 <g opacity={0.96}><path d="M -320 720 L -320 692 Q 320 652 700 682 Q 1060 654 1600 694 L 1600 720 Z" fill="#5d4028"/>
 {Array.from({length:44}).map((_,i)=>{const x=-300+rnd(i*4.3)*1900;const sway=Math.sin(t*1.7+i*1.3)*5;
  return <path key={i} d={`M ${x} 728 Q ${x+sway} ${680-rnd(i)*30} ${x+14+sway*1.6} ${648-rnd(i*3)*40}`} fill="none" stroke={i%2?'#2a6b47':'#3f8a52'} strokeWidth={10} strokeLinecap="round"/>})}
 </g>);

export const WaterPot:React.FC<{t:number;wobble:number}>=({t,wobble})=>(
 <g transform={`rotate(${wobble} 0 0)`}><defs>
  <linearGradient id="potW" x1="0" y1="0" x2="1" y2="1">
   <stop offset="0%" stopColor="#d98a56"/><stop offset="55%" stopColor="#b85c33"/><stop offset="100%" stopColor="#8f3f1f"/></linearGradient></defs>
  <ellipse cx={0} cy={4} rx={86} ry={14} fill="#7d4a26" opacity={0.4}/>
  <path d="M -34 -168 Q -92 -128 -88 -62 Q -84 -8 -34 2 L 34 2 Q 84 -8 88 -62 Q 92 -128 34 -168 Q 20 -182 0 -182 Q -20 -182 -34 -168 Z" fill="url(#potW)" stroke="#5f2c14" strokeWidth={6} strokeLinejoin="round"/>
  <ellipse cx={0} cy={-178} rx={42} ry={13} fill="#5f2c14"/><ellipse cx={0} cy={-180} rx={36} ry={10.5} fill="#5fb6d9"/>
  <path d={`M ${-24+Math.sin(t*2.2)*5} -182 h 30`} stroke="#eaf9ff" strokeWidth={4} strokeLinecap="round" opacity={0.85}/>
  <path d="M -88 -84 Q 0 -62 88 -84 L 86 -64 Q 0 -44 -86 -64 Z" fill="#f2d5a0" opacity={0.9}/>
  {Array.from({length:7}).map((_,i)=><path key={'pb'+i} d={`M ${-66+i*22} -76 l 8 10 l -16 0 Z`} fill="#c9184a" opacity={0.85}/>)}
  <g fill="#6d3418" opacity={0.9} transform="translate(38 -34) rotate(-14) scale(0.92)">
   <ellipse cx={0} cy={8} rx={13} ry={10}/><circle cx={-15} cy={-6} r={5.5}/><circle cx={-5} cy={-11} r={5.8}/>
   <circle cx={6} cy={-11} r={5.8}/><circle cx={16} cy={-6} r={5.5}/></g>
 </g>);

// Clay stove with frying pan (fish drawn separately in Cartoon for animation)
export const Stove:React.FC<{t:number}>=({t})=>(
 <g>
  <ellipse cx={0} cy={6} rx={104} ry={16} fill="#7d4a26" opacity={0.4}/>
  <path d="M -78 0 L -64 -92 Q 0 -112 64 -92 L 78 0 Z" fill="#b85c33" stroke="#5f2c14" strokeWidth={6} strokeLinejoin="round"/>
  <path d="M -34 0 Q -36 -52 0 -58 Q 36 -52 34 0 Z" fill="#3a1e10"/>
  {[0,1,2].map(i=>{const fl=1+Math.sin(t*13+i*2.2)*0.22;
   return <path key={i} transform={`translate(${-20+i*20} -6) scale(1 ${fl})`} d="M 0 0 Q -13 -26 0 -48 Q 13 -26 0 0 Z" fill={['#ff6b35','#ffb703','#ffe066'][i]} opacity={0.92}/>})}
  <path d="M -58 -84 Q 0 -100 58 -84" fill="none" stroke="#7d3a1a" strokeWidth={6} opacity={0.7}/>
  {/* pan */}
  <g transform="translate(0 -104)">
   <path d="M -96 -6 Q 0 26 96 -6 L 84 12 Q 0 34 -84 12 Z" fill="#37474f" stroke="#1c262b" strokeWidth={5} strokeLinejoin="round"/>
   <ellipse cx={0} cy={-8} rx={96} ry={17} fill="#546e7a" stroke="#1c262b" strokeWidth={5}/>
   <ellipse cx={0} cy={-9} rx={84} ry={13} fill="#ffb703" opacity={0.85}/>
   <path d="M 94 -8 L 158 -22" stroke="#1c262b" strokeWidth={13} strokeLinecap="round"/>
   {Array.from({length:9}).map((_,i)=>{const bx=-70+((i*37+t*46)%140),by=-12+Math.sin(t*7+i*2.4)*4;
    return <circle key={'bub'+i} cx={bx} cy={by} r={3.5+((i*7)%4)} fill="#fff3c4" opacity={0.9}/>})}
   {[0,1,2].map(i=><path key={'stm'+i} d={`M ${-40+i*40+Math.sin(t*2.4+i*2)*8} -34 q 8 -18 0 -34 q -8 -16 2 -30`} fill="none" stroke="#ffffff" strokeWidth={6} strokeLinecap="round" opacity={0.65}/>)}
  </g>
  {/* firewood */}
  <g transform="translate(-118 -8) rotate(-8)"><rect x={-44} y={-12} width={88} height={22} rx={11} fill="#7d5236" stroke="#4a2c18" strokeWidth={4}/></g>
  <g transform="translate(-112 -30) rotate(6)"><rect x={-40} y={-11} width={80} height={20} rx={10} fill="#96603a" stroke="#4a2c18" strokeWidth={4}/></g>
 </g>);
