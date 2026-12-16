import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig, spring} from 'remotion';
import captions from './captions2.json';
type W={word:string;start:number;end:number}; type Seg={text:string;start:number;end:number;words:W[]};
const SEG=captions as Seg[]; const FONT="'Noto Sans Bengali',sans-serif";
export const Part2:React.FC=()=>{const frame=useCurrentFrame();const{fps}=useVideoConfig();const t=frame/fps;
const seg=SEG.find(s=>t>=s.start-0.05&&t<=s.end+0.3);
return(<AbsoluteFill style={{backgroundColor:'#000'}}>
<OffthreadVideo src={staticFile('part2.mp4')} muted/>
<AbsoluteFill style={{background:'radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.45) 100%)'}}/>
{seg&&t<51.85?(<AbsoluteFill style={{justifyContent:'flex-end',alignItems:'center',paddingBottom:200}}>
<div style={{maxWidth:600,textAlign:'center',backgroundColor:'rgba(0,0,0,0.45)',borderRadius:24,padding:'22px 34px'}}>
{seg.words.map((w,i)=>{const a=t>=w.start&&t<=w.end+0.05;const sp=t>w.end+0.05;return(<span key={i} style={{fontFamily:FONT,fontSize:39,fontWeight:700,lineHeight:1.5,color:a?'#ffd166':sp?'#ffffff':'rgba(255,255,255,0.55)',textShadow:'0 2px 14px rgba(0,0,0,0.9)'}}>{w.word}{' '}</span>)})}
</div></AbsoluteFill>):null}
</AbsoluteFill>)};
