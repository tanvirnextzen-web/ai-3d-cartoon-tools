import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, interpolate, Easing} from 'remotion';
import shotData from '../../shot-list.json';
import envData from '../../audio/envelopes.json';

const FPS = 30;
type Actor = any; type Shot = any;
const shots: Shot[] = (shotData as any).shots;
const envelopes: Record<string, number[]> = (envData as any).envelopes;

// mouth anchors (fractions of trimmed PNG) + eye positions + skin tone for blink lids
const FACE: Record<string, any> = {
  arif: {mx: 0.50, my: 0.33, ey: 0.255, ex: [0.425, 0.575], skin: '#f2b183', mw: 0.16},
  puchu: {mx: 0.50, my: 0.40, ey: 0.30, ex: [0.40, 0.60], skin: '#f7c873', mw: 0.14},
  rasel: {mx: 0.50, my: 0.30, ey: 0.235, ex: [0.43, 0.57], skin: '#eaa06f', mw: 0.15},
  'karim-chacha': {mx: 0.50, my: 0.235, ey: 0.185, ex: [0.44, 0.56], skin: '#d98e5f', mw: 0.13},
};
const charOf = (img: string) => img.replace(/-(front|left|right|back|move(-\d)?)$/, '');

const Mouth: React.FC<{a: Actor; w: number; h: number; amp: number}> = ({a, w, h, amp}) => {
  const f = FACE[charOf(a.img)];
  if (!f || !a.img.endsWith('-front')) return null;
  // 4 mouth shapes by RMS amplitude
  const shape = amp < 0.08 ? 0 : amp < 0.35 ? 1 : amp < 0.7 ? 2 : 3;
  const mw = w * f.mw * (shape === 3 ? 0.75 : 1);
  const mh = [2, h * 0.018, h * 0.038, h * 0.045][shape];
  return (
    <div style={{position: 'absolute', left: w * f.mx - mw / 2, top: h * f.my - mh / 2, width: mw, height: Math.max(mh, 2),
      borderRadius: shape === 3 ? '50%' : '0 0 50% 50%/0 0 100% 100%',
      background: shape === 0 ? 'transparent' : '#7a2e22',
      borderBottom: shape === 0 ? '3px solid #8a4a2b' : '2px solid #5d2015',
      boxShadow: shape >= 2 ? 'inset 0 4px 0 #fff' : undefined}} />
  );
};

const Blink: React.FC<{a: Actor; w: number; h: number; frame: number; seed: number}> = ({a, w, h, frame, seed}) => {
  const f = FACE[charOf(a.img)];
  if (!f || !a.img.endsWith('-front')) return null;
  const cycle = 105 + (seed % 4) * 17; // blink every ~3.5-5s
  const ph = (frame + seed * 37) % cycle;
  if (ph > 4) return null;
  return <>{f.ex.map((ex: number, i: number) => (
    <div key={i} style={{position: 'absolute', left: w * ex - w * 0.055, top: h * f.ey - h * 0.012, width: w * 0.11, height: h * 0.026,
      background: f.skin, borderRadius: '50%', borderBottom: '3px solid #4a2c17'}} />
  ))}</>;
};

function actorTransform(a: Actor, t: number, dur: number, frame: number) {
  let x = a.x, y = a.y, rot = 0, sx = a.flip ? -1 : 1, sy = 1;
  const p = Math.min(1, t / dur);
  const ease = (v: number) => v * v * (3 - 2 * v);
  const anim = a.anim || 'idle';
  // breathing squash (micro-life)
  sy *= 1 + Math.sin(frame / 14) * 0.012; sx *= 1 - Math.sin(frame / 14) * 0.008;
  if (anim.startsWith('walk:') || anim.startsWith('run:') || anim.startsWith('sneak:')) {
    const x1 = parseFloat(anim.split(':')[1]);
    x = a.x + (x1 - a.x) * ease(p);
    const sp = anim.startsWith('run') ? 5 : anim.startsWith('sneak') ? 9 : 7;
    y -= Math.abs(Math.sin(frame / sp * Math.PI)) * (anim.startsWith('run') ? 16 : 9);
    rot = Math.sin(frame / sp * Math.PI) * 3;
    if (anim.startsWith('sneak')) { sy *= 0.88; rot += 4; }
  } else if (anim.startsWith('jump:')) {
    const x1 = parseFloat(anim.split(':')[1]);
    const jp = Math.min(1, p * 1.15);
    x = a.x + (x1 - a.x) * ease(jp);
    y -= Math.sin(jp * Math.PI) * 190;
    rot = Math.sin(jp * Math.PI) * -10;
    if (p > 0.9) sy *= 0.9; // landing squash
  } else if (anim === 'hop') {
    y -= Math.abs(Math.sin(frame / 9 * Math.PI)) * 26; sy *= 1 + Math.sin(frame / 9 * Math.PI) * 0.03;
  } else if (anim === 'shake') {
    x += Math.sin(frame * 1.7) * 3; rot = Math.sin(frame * 1.7) * 1.6;
  } else if (anim === 'kabil') {
    sy *= 1 + Math.sin(frame / 11) * 0.025; rot = Math.sin(frame / 11) * 2.2; y -= Math.abs(Math.sin(frame / 11)) * 6;
  } else if (anim === 'laugh') {
    y -= Math.abs(Math.sin(frame / 6 * Math.PI)) * 14; rot = Math.sin(frame / 6 * Math.PI) * 4;
  } else if (anim === 'fall') {
    const fp = ease(Math.min(1, p * 1.6));
    rot = fp * -72; y += fp * 40; x += fp * 60;
  } else if (anim === 'crouch') { sy *= 0.82; }
  else if (anim === 'wave') { rot = Math.sin(frame / 8) * 3; }
  else if (anim === 'fist') { y -= Math.abs(Math.sin(frame / 10)) * 8; }
  else if (anim === 'facepalm') { rot = 5 + Math.sin(frame / 16) * 1.5; }
  else if (anim === 'talk') { y -= Math.abs(Math.sin(frame / 7)) * 5; }
  return {x, y, rot, sx, sy};
}

const ActorView: React.FC<{a: Actor; t: number; dur: number; frame: number; amp: number; seed: number}> = ({a, t, dur, frame, amp, seed}) => {
  const {x, y, rot, sx, sy} = actorTransform(a, t, dur, frame);
  const h = a.h; const w = h * (a.img.includes('-move-') ? 1.45 : a.img.includes('puchu')||a.img.includes('mini') ? 0.72 : 0.52);
  return (
    <>
      {/* contact ground shadow */}
      <div style={{position: 'absolute', left: x - w * 0.42, top: a.y - 14, width: w * 0.84, height: 26,
        borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(0,0,0,0.32), rgba(0,0,0,0) 70%)'}} />
      <div style={{position: 'absolute', left: x - w / 2, top: y - h, width: w, height: h,
        transform: `rotate(${rot}deg) scale(${sx},${sy})`, transformOrigin: '50% 100%'}}>
        <Img src={staticFile(`characters/${a.img}.png`)} style={{width: '100%', height: '100%', objectFit: 'contain'}} />
        {a.speaking && <Mouth a={a} w={w} h={h} amp={amp} />}
        <Blink a={a} w={w} h={h} frame={frame} seed={seed} />
      </div>
    </>
  );
};

const Fx: React.FC<{fx: string[]; frame: number}> = ({fx, frame}) => (
  <>
    {fx.map((f, i) => {
      if (f === 'dust') return <div key={i}>{[0,1,2,3,4].map(j => (
        <div key={j} style={{position:'absolute',left:420+j*110+Math.sin(frame/6+j)*14,top:612-Math.abs(Math.sin(frame/9+j*2))*26,
          width:90+j*16,height:52,borderRadius:'50%',background:'radial-gradient(ellipse, rgba(232,213,176,0.8), rgba(232,213,176,0) 70%)'}} />))}</div>;
      if (f === 'speed') return <div key={i}>{[0,1,2,3,4,5].map(j => (
        <div key={j} style={{position:'absolute',left:((frame*36+j*260)%1500)-160,top:150+j*78,width:170,height:6,
          borderRadius:3,background:'rgba(255,255,255,0.75)'}} />))}</div>;
      if (f === 'stars') return <div key={i}>{[0,1,2,3,4,5].map(j => {
        const ang = frame/9 + j*Math.PI/3;
        return <div key={j} style={{position:'absolute',left:850+Math.cos(ang)*130,top:300+Math.sin(ang)*80,
          fontSize:44,color:'#ffd23e',textShadow:'2px 2px 0 #b35c00',transform:`rotate(${frame*4+j*40}deg)`}}>★</div>;})}</div>;
      if (f === 'sparkle') return <div key={i}>{[0,1,2,3,4,5,6].map(j => (
        <div key={j} style={{position:'absolute',left:180+j*150,top:120+((j*67)%260)+Math.sin(frame/8+j)*10,
          fontSize:30+((frame+j*7)%3)*8,color:'#ffe66d',textShadow:'1px 1px 0 #b35c00',opacity:0.65+0.35*Math.sin(frame/5+j)}}>✦</div>))}</div>;
      if (f.startsWith('steam:')) { const x = parseFloat(f.split(':')[1]);
        return <div key={i}>{[0,1].map(j => (
          <div key={j} style={{position:'absolute',left:x-70+j*95,top:150-((frame*2+j*30)%60),width:64,height:64,borderRadius:'50%',
            background:'radial-gradient(circle, rgba(255,255,255,0.9), rgba(255,255,255,0) 70%)',opacity:0.9-((frame*2+j*30)%60)/80}} />))}
          <div style={{position:'absolute',left:x-26,top:196,fontSize:44,color:'#e33',fontWeight:900}}>💢</div></div>; }
      if (f.startsWith('birds:')) { const x = parseFloat(f.split(':')[1]);
        return <div key={i}>{[0,1,2].map(j => { const ang=frame/13+j*2.1;
          return <div key={j} style={{position:'absolute',left:x+Math.cos(ang)*105-24,top:168+Math.sin(ang)*30,fontSize:40}}>🐦</div>;})}
          <div style={{position:'absolute',left:x+118,top:150,fontSize:52,color:'#ffb703',fontWeight:900,textShadow:'2px 2px 0 #7a3b00'}}>?</div></div>; }
      if (f.startsWith('question:')) { const x = parseFloat(f.split(':')[1]);
        return <div key={i} style={{position:'absolute',left:x+70,top:170+Math.sin(frame/7)*8,fontSize:64,color:'#ffb703',fontWeight:900,textShadow:'3px 3px 0 #7a3b00'}}>?</div>; }
      if (f === 'mud') return <div key={i}>{[0,1,2,3,4,5,6,7].map(j => {
        const p = Math.min(1, frame/26);
        return <div key={j} style={{position:'absolute',left:700+Math.cos(j*0.9)*p*260,top:640-Math.sin(p*Math.PI)*(90+j*16),
          width:26+j*4,height:20+j*3,borderRadius:'50%',background:'#6b4a2a',opacity:1-p*0.35}} />;})}
        <div style={{position:'absolute',left:560,top:628,width:340,height:44,borderRadius:'50%',background:'rgba(107,74,42,0.85)',filter:'blur(3px)'}} /></div>;
      if (f.startsWith('mudface:')) { const x = parseFloat(f.split(':')[1]);
        return <div key={i}>{[0,1,2].map(j => (
          <div key={j} style={{position:'absolute',left:x-46+j*38,top:238+j*26,width:44,height:30,borderRadius:'50%',background:'rgba(107,74,42,0.9)'}} />))}</div>; }
      if (f.startsWith('tears:')) { const x = parseFloat(f.split(':')[1]);
        return <div key={i}>{[0,1].map(j => (
          <div key={j} style={{position:'absolute',left:x-58+j*100,top:300+((frame*4+j*40)%90),fontSize:34}}>💧</div>))}</div>; }
      if (f.startsWith('paw:')) { const [x,y] = f.split(':')[1].split(',').map(Number);
        return <div key={i} style={{position:'absolute',left:x,top:y,fontSize:30,opacity:0.55,transform:'rotate(-18deg)'}}>🐾</div>; }
      if (f === 'thought') return <div key={i} style={{position:'absolute',left:800,top:170,width:230,height:170,borderRadius:'50%',
        background:'rgba(255,255,255,0.92)',border:'4px solid #d9c8a9'}} />;
      return null;
    })}
  </>
);

const Subtitle: React.FC<{text: string; progress: number}> = ({text, progress}) => {
  const words = text.split(' ');
  const active = Math.floor(progress * words.length);
  return (
    <div style={{position:'absolute',left:0,right:0,bottom:16,display:'flex',justifyContent:'center',pointerEvents:'none'}}>
      <div style={{maxWidth:980,background:'rgba(43,26,14,0.82)',borderRadius:16,padding:'7px 22px',
        fontFamily:'NotoSansBengali',fontWeight:700,fontSize:31,lineHeight:1.3,textAlign:'center',
        boxShadow:'0 3px 10px rgba(0,0,0,0.35)'}}>
        {words.map((w, i) => (
          <span key={i} style={{color: i === active ? '#ffd23e' : i < active ? '#ffe9a8' : '#ffffff'}}>{w}{i < words.length-1 ? ' ' : ''}</span>
        ))}
      </div>
    </div>
  );
};

export const Yt02V3: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const shot = shots.find(s => t >= s.start && t < s.start + s.dur) || shots[shots.length-1];
  const local = t - shot.start;
  const p = Math.min(1, local / shot.dur);
  const zoom = interpolate(p, [0,1], [shot.camera.zoomFrom, shot.camera.zoomTo], {easing: Easing.inOut(Easing.quad)});
  const shake = shot.fx.includes('mud') || shot.fx.includes('stars') ? Math.sin(frame*2.2)*Math.max(0, 5-local*4) : 0;
  const dlg = shot.dialogue;
  let amp = 0;
  if (dlg) {
    const env = envelopes[dlg.files[0]] || [];
    amp = env[Math.min(env.length-1, Math.floor(local*FPS))] || 0;
  }
  const bgScale = Math.max(1280/440, 720/670) * 1.02;
  return (
    <AbsoluteFill style={{background:'#87bfe8',fontFamily:'NotoSansBengali',overflow:'hidden'}}>
      <style>{`@font-face{font-family:'NotoSansBengali';src:url(${staticFile('NotoSansBengali-Bold.ttf')});font-weight:700;}`}</style>
      <div style={{position:'absolute',inset:0,transform:`translate(${640-shot.camera.cx*zoom+shake}px,${360-shot.camera.cy*zoom}px) scale(${zoom})`,transformOrigin:'0 0'}}>
        {/* background layer (parallax: slight counter-pan) */}
        <Img src={staticFile(`backgrounds/${shot.bg}.png`)}
          style={{position:'absolute',left:-64-(zoom-1)*30,top:-36,width:1408,height:792,objectFit:'cover'}} />
        {/* midground props */}
        {shot.props.filter((pr:any)=>pr.layer!=='fg').map((pr:any,i:number)=>(
          <Img key={'m'+i} src={staticFile(pr.img)} style={{position:'absolute',left:pr.x-pr.h*0.4,top:pr.y-pr.h+(pr.anim==='float'?Math.sin(frame/8)*8:0),height:pr.h,objectFit:'contain'}} />
        ))}
        <Fx fx={shot.fx.filter((f:string)=>f!=='thought')} frame={frame} />
        {shot.fx.includes('thought') && <Fx fx={['thought']} frame={frame} />}
        {/* actors */}
        {shot.actors.map((a:Actor,i:number)=>(
          <ActorView key={i} a={a} t={local} dur={shot.dur} frame={frame} amp={amp} seed={i+shot.start} />
        ))}
        {/* foreground layer (counter etc. in front of actors) */}
        {shot.props.filter((pr:any)=>pr.layer==='fg').map((pr:any,i:number)=>(
          <Img key={'f'+i} src={staticFile(pr.img)} style={{position:'absolute',left:pr.x-pr.h*0.45,top:pr.y-pr.h,height:pr.h,objectFit:'contain',
            }} />
        ))}
      </div>
      {shot.hook && (
        <div style={{position:'absolute',top:26,left:0,right:0,textAlign:'center',fontSize:shot.hook.length>14?54:64,fontWeight:900,
          color:'#ffd23e',WebkitTextStroke:'2px #5d3200',textShadow:'3px 4px 0 #5d3200,0 6px 14px rgba(0,0,0,0.4)',
          transform:`scale(${interpolate(Math.min(1,local*3),[0,0.6,1],[0.6,1.12,1])})`}}>{shot.hook}</div>
      )}
      {dlg && local < (dlg.dur + 0.2) && <Subtitle text={dlg.text} progress={Math.min(1, local/dlg.dur)} />}
    </AbsoluteFill>
  );
};
