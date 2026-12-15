import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {bodyPoseForAnim, hitStopTime, isHitStop, overshootValue,
  smearGhosts, limbSmear, spinePose, turnTransform, lookAtPupil, headParallax, dragOffset, dynamicShadowRim, emotionFace, profileTransform, twoBoneIK, type BodyPose} from './pure';

// SVG vector rig (Gemini spec): every body part is drawn vector art with
// full occluded shape, so bends never tear (unlike cut-PNG parts).
// Seam-free joints: a limb is a thick round-cap stroke; at each joint a
// cap circle (fill = limb colour, NO stroke) sits exactly on the pivot,
// with a slightly larger dark cap under it for a continuous outline.
// Rotating +/-150deg therefore opens no gap and shows no stroke seam.
// Layer order: armFar < legFar < tail < torso < legNear < head < armNear.
// Locked design/colours: Arif coral tee + yellow stripe, navy shorts,
// blue sneakers, brown curly hair; Puchu orange tabby, white chest/muzzle/
// tail-tip, green eyes, pink nose/inner ears (CAST-LOCKED.md).

const OUT = '#3a2417'; // warm dark outline
const SKIN = '#f0aa72', SKIN_D = '#d98a52', HAIR = '#4a2c18';
const CORAL = '#ff7a58', CORAL_D = '#e85a3c', STRIPE = '#ffd968';
const NAVY = '#2a4a7d', SHOE = '#3f74c9';
const ORANGE = '#f09a35', ORANGE_D = '#d97c1e', CREAM = '#fff6ea';
const PINK = '#f7a8b8', GREEN = '#57a639';

/** One limb segment pivot->end as outline+fill round-cap strokes with a
 * joint cap circle on the pivot (no stroke on cap = no seam). */
const Seg: React.FC<{x1:number;y1:number;x2:number;y2:number;w:number;fill:string;cap?:boolean}> =
({x1,y1,x2,y2,w,fill,cap=true}) => (
  <g>
    <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={OUT} strokeWidth={w+6} strokeLinecap="round"/>
    <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={fill} strokeWidth={w} strokeLinecap="round"/>
    {cap && <circle cx={x1} cy={y1} r={w/2} fill={fill}/>}
  </g>
);
const G: React.FC<{deg?:number;px:number;py:number;children:React.ReactNode}> =
({deg=0,px,py,children}) => <g transform={`rotate(${deg} ${px} ${py})`}>{children}</g>;

type FaceProps={pose:BodyPose;mouth:number;blink:boolean;emotion?:string;prop?:string;back?:boolean;look?:{dx:number;dy:number};yaw?:number;drag?:number;anim?:string;t?:number};
const HUMAN={arif:{shirt:CORAL,shirtD:CORAL_D,stripe:STRIPE,cap:false},
  rasel:{shirt:'#43a85a',shirtD:'#2f7d40',stripe:'#ffd968',cap:true}}; // Rasel locked: green shirt, backwards blue cap
const ArifBody: React.FC<FaceProps&{who?:'arif'|'rasel'}> = ({pose,mouth,blink,emotion='idle',prop,back=false,look={dx:0,dy:0},yaw=0,drag=0,anim='idle',t=0,who='arif'}) => {
  const cfg=HUMAN[who], sp=spinePose(anim,t), par=headParallax(yaw), pup=lookAtPupil(look.dx,look.dy);
  const ef = emotionFace(emotion);
  const p = pose;
  const arm = (side:'L'|'R') => {
    const sx = side==='L'?96:224, ex = side==='L'?74:246, hx = side==='L'?70:250;
    return (
      <G deg={p[`upperArm${side}`]??0} px={sx} py={272}>
        <Seg x1={sx} y1={272} x2={ex} y2={338} w={44} fill={cfg.shirt}/>
        <G deg={p[`lowerArm${side}`]??0} px={ex} py={338}>
          <Seg x1={ex} y1={338} x2={hx} y2={408} w={30} fill={SKIN}/>
          <G deg={(p[`hand${side}`]??0)+drag} px={hx} py={408}>
            <circle cx={hx} cy={424} r={19} fill={SKIN} stroke={OUT} strokeWidth={5}/>
            {[-12,-4,4,12].map((d,i)=>(
              <line key={i} x1={hx+d} y1={436} x2={hx+d*1.25} y2={452} stroke={OUT} strokeWidth={7} strokeLinecap="round"/>))}
            {[-12,-4,4,12].map((d,i)=>(
              <line key={i} x1={hx+d} y1={436} x2={hx+d*1.25} y2={452} stroke={SKIN} strokeWidth={4} strokeLinecap="round"/>))}
            {prop==='biscuit' && side==='R' && <g>
              <circle cx={hx+6} cy={438} r={26} fill="#e0a458" stroke={OUT} strokeWidth={5}/>
              {[[-10,-8],[8,-12],[0,6],[14,8],[-14,10]].map(([dx,dy],i)=>(
                <circle key={i} cx={hx+6+dx} cy={438+dy} r={4} fill="#7a4a21"/>))}</g>}
          </G>
        </G>
      </G>);
  };
  const leg = (side:'L'|'R') => {
    const hx = side==='L'?128:192;
    return (
      <G deg={p[`upperLeg${side}`]??0} px={hx} py={438}>
        <Seg x1={hx} y1={438} x2={hx} y2={516} w={46} fill={NAVY}/>
        <G deg={p[`lowerLeg${side}`]??0} px={hx} py={516}>
          <Seg x1={hx} y1={516} x2={hx} y2={584} w={32} fill={SKIN}/>
          <line x1={hx} y1={556} x2={hx} y2={584} stroke="#fff" strokeWidth={34} strokeLinecap="round"/>
          <G deg={(p[`foot${side}`]??0)+drag*0.7} px={hx} py={584}>
            <path d={`M ${hx-24} 600 Q ${hx-26} 578 ${hx-4} 578 L ${hx+22} 578 Q ${hx+44} 582 ${hx+42} 600 Q ${hx+42} 612 ${hx+24} 612 L ${hx-12} 612 Q ${hx-24} 612 ${hx-24} 600 Z`}
              fill={SHOE} stroke={OUT} strokeWidth={5}/>
            <path d={`M ${hx-8} 588 L ${hx+16} 588 M ${hx-6} 597 L ${hx+18} 597`} stroke="#fff" strokeWidth={5} strokeLinecap="round"/>
          </G>
        </G>
      </G>);
  };
  const eye = (cx:number) => blink
    ? <path d={`M ${cx-17} 158 Q ${cx} 168 ${cx+17} 158`} fill="none" stroke={OUT} strokeWidth={6} strokeLinecap="round"/>
    : <g><ellipse cx={cx} cy={156} rx={19} ry={24*ef.lid} fill="#fff" stroke={OUT} strokeWidth={4}/>
        <circle cx={cx+3+ef.pupilDx+pup.dx+pup.dx} cy={160+ef.pupilDy+pup.dy} r={12*ef.pupilScale} fill="#5a3418"/><circle cx={cx+3+ef.pupilDx+pup.dx+pup.dx} cy={160+ef.pupilDy+pup.dy} r={6.5*ef.pupilScale} fill="#1c0f07"/>
        <circle cx={cx+7} cy={153} r={4} fill="#fff"/></g>;
  return (
    <g>
      {arm('L')}{leg('L')}
      <G deg={(p.torso??0)+sp.chest} px={160} py={438}>
        <path d="M92 262 Q160 238 228 262 L240 430 Q160 452 80 430 Z" fill={cfg.shirt} stroke={OUT} strokeWidth={6}/>
        <path d="M84 344 L236 344 L239 392 L81 392 Z" fill={cfg.stripe}/>
        <path d="M84 344 L236 344 M81 392 L239 392" stroke={OUT} strokeWidth={4}/>
        <G deg={sp.pelvis} px={160} py={438}><path d="M82 424 L238 424 L234 486 L172 486 L160 448 L148 486 L86 486 Z" fill={NAVY} stroke={OUT} strokeWidth={6}/></G>
        <path d="M132 252 Q160 272 188 252 Q160 240 132 252 Z" fill={cfg.shirtD} stroke={OUT} strokeWidth={4}/>
      </G>
      {leg('R')}
      <G deg={(p.head??0)+sp.chest*0.6} px={160} py={238}>
        <rect x={142} y={206} width={36} height={48} rx={14} fill={SKIN_D}/>
        <circle cx={76} cy={158} r={20} fill={SKIN} stroke={OUT} strokeWidth={5}/>
        <circle cx={244} cy={158} r={20} fill={SKIN} stroke={OUT} strokeWidth={5}/>
        <ellipse cx={160} cy={150} rx={86} ry={82} fill={SKIN} stroke={OUT} strokeWidth={6}/>
        {/* curly hair: overlapping bumps, no seam */}
        {[[92,96,34],[122,72,38],[160,62,42],[198,72,38],[228,96,34],[84,128,28],[236,128,28],[140,84,36],[182,84,36]].map(([cx,cy,r],i)=>(
          <circle key={i} cx={cx} cy={cy} r={r} fill={HAIR}/>))}
        <path d="M78 128 Q92 82 160 76 Q228 82 242 128 Q214 104 188 116 Q160 96 132 116 Q106 104 78 128 Z" fill={HAIR}/>
        {back && <ellipse cx={160} cy={150} rx={84} ry={80} fill={HAIR}/>}
        {cfg.cap && <g transform={`translate(${par.hairDx} 0)`}><path d="M78 118 Q84 52 160 48 Q236 52 242 118 L78 118 Z" fill="#2f6fd0" stroke={OUT} strokeWidth={6}/><path d="M242 112 Q292 104 300 126 Q258 138 240 128 Z" fill="#245aab" stroke={OUT} strokeWidth={5}/><rect x={146} y={40} width={28} height={16} rx={8} fill="#245aab" stroke={OUT} strokeWidth={4}/></g>}
        {!back && <g transform={`translate(${par.faceDx} ${par.faceDy})`}>
        <path transform={`translate(0 ${ef.browLift})`} d={`M104 ${128+ef.browTilt*0.4} Q124 118 142 ${126-ef.browTilt*0.4} M178 ${126-ef.browTilt*0.4} Q196 118 216 ${128+ef.browTilt*0.4}`} fill="none" stroke={OUT} strokeWidth={7} strokeLinecap="round"/>
        {eye(124)}{eye(196)}
        <path d="M160 168 Q168 182 158 188" fill="none" stroke={SKIN_D} strokeWidth={5} strokeLinecap="round"/>
        <ellipse cx={102} cy={192} rx={15} ry={9} fill="#ff9d8a" opacity={0.75}/>
        <ellipse cx={218} cy={192} rx={15} ry={9} fill="#ff9d8a" opacity={0.75}/>
        {mouth>0.15
          ? <g><path d={`M124 200 Q160 ${200+44*mouth} 196 200 Q160 216 124 200 Z`} fill="#631d16" stroke={OUT} strokeWidth={4}/>
              <path d="M130 202 Q160 214 190 202 L186 212 Q160 220 134 212 Z" fill="#fff"/>
              <ellipse cx={160} cy={200+30*mouth} rx={18} ry={8*mouth+2} fill="#e56b7f"/></g>
          : <path d="M128 202 Q160 224 192 202" fill="none" stroke={OUT} strokeWidth={6} strokeLinecap="round"/>}</g>}
      </G>
      {arm('R')}
    </g>);
};

const PuchuBody: React.FC<FaceProps> = ({pose,mouth,blink,emotion='idle',prop,back=false,look={dx:0,dy:0},yaw=0,drag=0,anim='idle',t=0}) => {
  const sp=spinePose(anim,t), par=headParallax(yaw), pup=lookAtPupil(look.dx,look.dy);
  const ef = emotionFace(emotion);
  const p = pose;
  const frontLeg = (side:'L'|'R') => {
    const x = side==='L'?128:212;
    return (
      <G deg={p[`frontUpper${side}`]??0} px={x} py={300}>
        <Seg x1={x} y1={300} x2={x} y2={372} w={40} fill={ORANGE}/>
        <G deg={p[`frontLower${side}`]??0} px={x} py={372}>
          <Seg x1={x} y1={372} x2={x} y2={410} w={36} fill={ORANGE}/>
          <ellipse cx={x} cy={420} rx={30} ry={17} fill={CREAM} stroke={OUT} strokeWidth={5}/>
          <path d={`M ${x-10} 408 L ${x-10} 420 M ${x+10} 408 L ${x+10} 420`} stroke={OUT} strokeWidth={4} strokeLinecap="round"/>
        </G>
      </G>);
  };
  const eye = (cx:number) => blink
    ? <path d={`M ${cx-18} 176 Q ${cx} 186 ${cx+18} 176`} fill="none" stroke={OUT} strokeWidth={6} strokeLinecap="round"/>
    : <g><ellipse cx={cx} cy={172} rx={22} ry={27*ef.lid} fill="#fff" stroke={OUT} strokeWidth={4}/>
        <circle cx={cx+3+ef.pupilDx+pup.dx+pup.dx} cy={176+ef.pupilDy+pup.dy} r={15*ef.pupilScale} fill={GREEN}/><circle cx={cx+3+ef.pupilDx+pup.dx+pup.dx} cy={176+ef.pupilDy+pup.dy} r={7.5*ef.pupilScale} fill="#10240c"/>
        <circle cx={cx+8} cy={168} r={5} fill="#fff"/></g>;
  return (
    <g>
      {/* tail (behind torso) */}
      <G deg={(p.tail??0)+drag*1.4} px={252} py={372}>
        <path d="M252 372 Q330 360 322 282" fill="none" stroke={OUT} strokeWidth={42} strokeLinecap="round"/>
        <path d="M252 372 Q330 360 322 282" fill="none" stroke={ORANGE} strokeWidth={34} strokeLinecap="round"/>
        <path d="M322 282 Q320 262 306 252" fill="none" stroke={CREAM} strokeWidth={32} strokeLinecap="round"/>
        <path d="M306 330 L330 322 M318 300 L340 296" stroke={ORANGE_D} strokeWidth={9} strokeLinecap="round"/>
      </G>
      {frontLeg('L')}
      {/* hind paws */}
      <ellipse cx={76} cy={418} rx={36} ry={19} fill={CREAM} stroke={OUT} strokeWidth={5}/>
      <ellipse cx={264} cy={418} rx={36} ry={19} fill={CREAM} stroke={OUT} strokeWidth={5}/>
      {/* torso */}
      <G deg={(p.torso??0)+sp.pelvis} px={170} py={410}>
        <ellipse cx={170} cy={336} rx={104} ry={96} fill={ORANGE} stroke={OUT} strokeWidth={6}/>
        <ellipse cx={170} cy={356} rx={56} ry={72} fill={CREAM}/>
        <path d="M84 300 Q104 312 96 336 M256 300 Q236 312 244 336" fill="none" stroke={ORANGE_D} strokeWidth={10} strokeLinecap="round"/>
      </G>
      <G deg={(p.head??0)+sp.chest} px={170} py={252}>
        {/* ears */}
        <G deg={p.earL??0} px={96} py={104}>
          <path d="M62 128 L74 34 Q78 18 94 30 L138 78 Q104 96 62 128 Z" fill={ORANGE} stroke={OUT} strokeWidth={6}/>
          <path d="M80 104 L86 52 L118 82 Q98 92 80 104 Z" fill={PINK}/>
        </G>
        <G deg={p.earR??0} px={244} py={104}>
          <path d="M278 128 L266 34 Q262 18 246 30 L202 78 Q236 96 278 128 Z" fill={ORANGE} stroke={OUT} strokeWidth={6}/>
          <path d="M260 104 L254 52 L222 82 Q242 92 260 104 Z" fill={PINK}/>
        </G>
        <ellipse cx={170} cy={172} rx={112} ry={94} fill={ORANGE} stroke={OUT} strokeWidth={6}/>
        {/* forehead stripes */}
        <path d="M138 92 L144 122 M170 86 L170 118 M202 92 L196 122" stroke={ORANGE_D} strokeWidth={10} strokeLinecap="round"/>
        <path d="M66 160 L94 168 M68 196 L96 194 M274 160 L246 168 M272 196 L244 194" stroke={ORANGE_D} strokeWidth={8} strokeLinecap="round"/>
        <ellipse cx={170} cy={222} rx={58} ry={42} fill={CREAM}/>
        {back && <g><ellipse cx={170} cy={172} rx={110} ry={92} fill={ORANGE}/><path d="M120 100 L132 150 M170 92 L170 146 M220 100 L208 150" stroke={ORANGE_D} strokeWidth={11} strokeLinecap="round"/></g>}
        {!back && <g transform={`translate(${par.faceDx} ${par.faceDy})`}>
        <path transform={`translate(0 ${ef.browLift})`} d={`M104 ${138+ef.browTilt*0.4} Q124 128 142 ${136-ef.browTilt*0.4} M198 ${136-ef.browTilt*0.4} Q216 128 236 ${138+ef.browTilt*0.4}`} fill="none" stroke={OUT} strokeWidth={6} strokeLinecap="round"/>
        {eye(126)}{eye(214)}
        <path d="M156 204 Q170 196 184 204 Q178 218 170 218 Q162 218 156 204 Z" fill="#e56b7f" stroke={OUT} strokeWidth={4}/>
        {mouth>0.15
          ? <g><ellipse cx={170} cy={238} rx={20} ry={10+14*mouth} fill="#631d16" stroke={OUT} strokeWidth={4}/>
              <ellipse cx={170} cy={244+8*mouth} rx={12} ry={6} fill="#e56b7f"/></g>
          : <path d="M170 218 Q170 232 152 234 M170 218 Q170 232 188 234" fill="none" stroke={OUT} strokeWidth={5} strokeLinecap="round"/>}
        {prop==='hari' && <g>
          <path d="M104 96 Q170 30 236 96 L224 108 Q170 62 116 108 Z" fill="#8d9aa5" stroke={OUT} strokeWidth={6}/>
          <ellipse cx={170} cy={98} rx={68} ry={14} fill="#b8c4cc" stroke={OUT} strokeWidth={5}/></g>}
        <path d="M96 214 L48 206 M98 230 L54 234 M244 214 L292 206 M242 230 L286 234" stroke={OUT} strokeWidth={3.5} strokeLinecap="round" opacity={0.65}/></g>}
      </G>
      {frontLeg('R')}
    </g>);
};

export const SvgActor: React.FC<{
  char:'arif'|'puchu'|'rasel'; pose:BodyPose; mouth?:number; blink?:boolean;
  vx?:number; vy?:number; emotion?:string; prop?:string; profile?:number;
  yaw?:number; look?:{dx:number;dy:number}; lift?:number; anim?:string; t?:number;
}> = ({char,pose,mouth=0,blink=false,vx=0,vy=0,emotion='idle',prop,profile=0,yaw=0,look,lift=0,anim='idle',t=0}) => {
  const vb = char==='puchu' ? '0 0 340 450' : '0 0 320 640';
  const cx = char==='puchu'?170:160, groundY = char==='puchu'?438:622;
  const turn = turnTransform(yaw), drag = dragOffset(vx,vy), sr = dynamicShadowRim(lift,vx);
  const common = {pose,mouth,blink,emotion,prop,back:turn.back,look,yaw,drag:drag.handDeg,anim,t};
  const body = char==='puchu' ? <PuchuBody {...common}/>
    : <ArifBody {...common} who={char}/>;
  // limb-only smear: ghost copies clipped to limb bands (arms/legs), torso/head solid
  const ghosts = limbSmear(vx,vy);
  const limbBand = char==='puchu' ? 'M0 280 H340 V450 H0 Z' : 'M0 240 H110 V640 H0 Z M210 240 H320 V640 H210 Z M90 430 H230 V640 H90 Z';
  return (
    <svg viewBox={vb} style={{width:'100%',height:'100%',overflow:'visible'}}>
      <defs><clipPath id={`limbs-${char}`}><path d={limbBand}/></clipPath></defs>
      <ellipse cx={cx+sr.shadowDx} cy={groundY} rx={105*sr.shadowScaleX} ry={17*sr.shadowScaleY}
        fill="#1d3312" opacity={sr.shadowOpacity}/>
      {ghosts.map((g,i)=>(
        <g key={i} opacity={g.opacity} clipPath={`url(#limbs-${char})`}
           transform={`translate(${g.dx} ${g.dy}) scale(${g.stretch} 1)`}>{body}</g>))}
      <g transform={`translate(${cx} ${groundY}) scale(${turn.scaleX*(profile?profileTransform(profile).scaleX:1)} ${turn.squashY}) translate(${-cx+turn.faceShift} ${-groundY})`}
         style={{filter:`drop-shadow(${vx>=0?-3:3}px 0 ${sr.rimWidth}px rgba(255,214,120,${sr.rimOpacity}))`}}>{body}</g>
    </svg>);
};

/** Demo: wave -> walk -> talk -> run chase (smear + hit-stop + overshoot). */
export const SvgRigTest: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig();
  const t = frame/fps, HIT = 6.9;
  const at = hitStopTime(t, HIT, 0.125);
  const seg = at<1.6?'wave':at<3.2?'walk':at<4.8?'talk':at<8?'run':'turn';
  const emotion = seg==='talk' ? (at<3.7?'surprised':at<4.25?'angry':'happy') : seg==='run'?'scared':'happy';
  const ik = twoBoneIK(70+40*Math.sin(at*3), 60, 74, 78, 1);
  const pose = {...bodyPoseForAnim(seg, at, seg==='talk'?0.75:0),
    ...(seg==='talk'?{upperArmR:-ik.rootDeg, lowerArmR:ik.jointDeg-70}:{})};
  const blink = Math.floor(at*2)%7===0 && (at*2)%1<0.12;
  const mouth = seg==='talk' ? 0.35+0.45*Math.abs(Math.sin(at*9)) : seg==='wave'?0.5:0.1;
  // positions: walk travels, run chase wraps across stage
  const walkX = overshootValue(180, 520, Math.min(1,Math.max(0,(at-1.6)/1.6)));
  const runP = Math.max(0,(at-4.8)/3.2);
  const arifX = seg==='turn' ? 180 : seg==='wave'||seg==='talk' ? 300 : seg==='walk' ? walkX : -160+runP*1500;
  const puchuX = seg==='run' ? 60+runP*1500 : seg==='turn' ? 520 : 800;
  const vx = seg==='run' ? 470 : seg==='walk' ? 210 : 0;
  const hit = isHitStop(t,HIT,0.125);
  const pop = hit ? 1.12 : 1;
  const label = {wave:'SVG WAVE: joint caps, no seam',walk:'SVG WALK: hip+knee+ankle swing',
    talk:'SVG TALK: head+gesture+mouth',run:'RUN: limb smear+spine+drag+shadow/rim',turn:'TURN: back view+squash | Rasel+lookAt'}[seg];
  return (
    <AbsoluteFill style={{background:'linear-gradient(#bfe3f2 0 78%, #9ccc65 78% 100%)',fontFamily:'sans-serif',overflow:'hidden'}}>
      <div style={{position:'absolute',top:26,width:'100%',textAlign:'center',fontSize:34,fontWeight:700,color:'#263238'}}>{label}</div>
      {seg==='run' && Array.from({length:9}).map((_,i)=>(
        <div key={i} style={{position:'absolute',left:((i*173 - frame*46)%1400+1400)%1400-60,
          top:150+i*52,width:150,height:7,borderRadius:4,background:'rgba(255,255,255,.75)'}}/>))}
      <div style={{position:'absolute',left:arifX,bottom:56,width:270,height:540,
        transform:`scale(${pop})`,transformOrigin:'50% 100%'}}>
        <SvgActor char="arif" pose={pose} mouth={mouth} blink={blink} vx={vx} emotion={emotion} prop={seg==='talk'||seg==='wave'?'biscuit':undefined} anim={seg} t={at} yaw={seg==='turn'?((at-8)/2)*360:seg==='talk'?18*Math.sin(at*2):0} look={{dx:40*Math.sin(at*1.7),dy:12*Math.cos(at*2.3)}} lift={seg==='run'?40+30*Math.abs(Math.sin(at*8)):0}/>
      </div>
      <div style={{position:'absolute',left:puchuX,bottom:56,width:330,height:437,
        transform:`scale(${hit?1.18:1})`,transformOrigin:'50% 100%'}}>
        <SvgActor char="puchu" pose={pose} mouth={seg==='run'?0.7:mouth} blink={blink} vx={vx} emotion={seg==='run'?'scared':emotion} prop={seg==='talk'?'hari':undefined} anim={seg} t={at} yaw={seg==='turn'?((at-8)/2)*360:0} look={{dx:-40*Math.sin(at*1.7),dy:10}} lift={seg==='run'?50:0}/>
      </div>
      {(seg==='turn'||seg==='wave') && <div style={{position:'absolute',left:seg==='turn'?950:1020,bottom:56,width:240,height:480}}>
        <SvgActor char="rasel" pose={bodyPoseForAnim(seg==='wave'?'wave':'talk',at,0.7)} mouth={0.45} blink={blink} emotion="happy" anim="talk" t={at} yaw={seg==='turn'?-((at-8)/2)*360:0} look={{dx:-50,dy:0}}/></div>}
      {hit && <div style={{position:'absolute',left:puchuX+250,bottom:430,fontSize:92,
        color:'#ffb300',textShadow:'0 0 6px #7a4d00'}}>✦</div>}
    </AbsoluteFill>);
};
