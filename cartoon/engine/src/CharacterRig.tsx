import React from 'react';
import {Img, staticFile} from 'remotion';
import {actorWidth, blinkActive, bodyPoseForAnim, charOf, contactShadow, deriveEyeAnchor, followThroughOffset, mouthShapeForAmp, mouthShapeStyle, resolveActorPose, tailSway, walkCycleFrame} from './pure';
import {BodyPartRig, hasBodyRig} from './BodyPartRig';
import {SvgActor} from './SvgActor';
import type {Actor, MouthShape} from './types';

export {charOf, mouthShapeForAmp};

// Mouth anchors (fractions of trimmed PNG) + eye positions + skin tone for
// blink lids. Ported from yt02 v3; extend when expression/mouth packs land
// (ROADMAP Phase 1.3/1.4) — sprites then replace the CSS mouth/lids.
const FACE: Record<string, {mx: number; my: number; ey: number; ex: number[]; skin: string; mw: number}> = {
  arif: {mx: 0.5, my: 0.33, ey: 0.255, ex: [0.425, 0.575], skin: '#f2b183', mw: 0.16},
  puchu: {mx: 0.5, my: 0.4, ey: 0.3, ex: [0.4, 0.6], skin: '#f7c873', mw: 0.14},
  mitu: {mx: 0.5, my: 0.285, ey: 0.215, ex: [0.39, 0.61], skin: '#e8a878', mw: 0.13},
  rasel: {mx: 0.5, my: 0.3, ey: 0.235, ex: [0.43, 0.57], skin: '#eaa06f', mw: 0.15},
  'karim-chacha': {mx: 0.5, my: 0.235, ey: 0.185, ex: [0.44, 0.56], skin: '#d98e5f', mw: 0.13},
};
const Mouth: React.FC<{a: Actor; w: number; h: number; shape: MouthShape}> = ({a, w, h, shape}) => {
  const base = FACE[charOf(a.img)];
  if (!base) return null;
  if (!a.img.endsWith('-front') && !a.mouthAnchor && !a.pose) return null;
  const f = a.mouthAnchor
    ? {...base, mx: a.mouthAnchor.mouthX, my: a.mouthAnchor.mouthY, mw: base.mw * (a.mouthAnchor.scale ?? 1)}
    : base;
  // Sprite swap when a phoneme mouth pack is supplied for this actor.
  const sprite = a.mouthImgs?.[shape] ?? a.mouthImgs?.X;
  if (sprite) {
    const mw = w * f.mw * 0.95;
    return (
      <Img
        src={staticFile(sprite)}
        style={{position: 'absolute', left: w * f.mx - mw / 2, top: h * f.my - mw / 4, width: mw, objectFit: 'contain', transform: `rotate(${a.mouthAnchor?.rot ?? 0}deg)`}}
      />
    );
  }
  // Cartoon CSS mouth (iteration 2): dark inside + white teeth strip on
  // top + pink tongue at bottom, per-phoneme widths from pure.ts. The old
  // single flat oval read fake in closeup (verified on v2 stills).
  const ms = mouthShapeStyle(shape);
  const mw = w * f.mw * ms.widthScale;
  const mh = Math.max(h * ms.open, 2);
  if (ms.open === 0) {
    return <div style={{position: 'absolute', left: w * f.mx - mw / 2, top: h * f.my - 1,
      width: mw, height: 3, borderRadius: 2, background: '#8a4a2b', transform: `rotate(${a.mouthAnchor?.rot ?? 0}deg)`}} />;
  }
  return (
    <div style={{position: 'absolute', left: w * f.mx - mw / 2, top: h * f.my - mh / 2,
      width: mw, height: mh, overflow: 'hidden',
      borderRadius: '18% 18% 50% 50% / 30% 30% 100% 100%',
      background: 'radial-gradient(ellipse at 50% 30%, #6e2418, #3d100a 78%)',
      border: '2px solid #4a1c10', boxShadow: 'inset 0 -3px 5px rgba(0,0,0,0.55)', transform: `rotate(${a.mouthAnchor?.rot ?? 0}deg)`}}>
      {ms.teeth > 0 && (
        <div style={{position: 'absolute', left: '6%', top: 0, width: '88%',
          height: `${ms.teeth * 100}%`, background: 'linear-gradient(#ffffff,#e8e2d4)',
          borderRadius: '0 0 45% 45% / 0 0 100% 100%'}} />
      )}
      {ms.tongue > 0 && (
        <div style={{position: 'absolute', left: '18%', bottom: '-18%', width: '64%',
          height: `${ms.tongue * 100}%`,
          background: 'radial-gradient(ellipse at 50% 20%, #f28b82, #c65b4e 80%)',
          borderRadius: '50% 50% 0 0 / 100% 100% 0 0'}} />
      )}
    </div>
  );
};

const Blink: React.FC<{a: Actor; w: number; h: number; tSec: number; seed: number}> = ({a, w, h, tSec, seed}) => {
  const f = FACE[charOf(a.img)];
  if (!f) return null;
  // eyeY derive: explicit eyeAnchor wins; else derive from this pose's
  // mouthAnchor (expression geometry), not the front-pose default.
  const derived = deriveEyeAnchor(a.mouthAnchor, charOf(a.img), {eyeX: f.ex, eyeY: f.ey});
  const eyeX = a.eyeAnchor?.eyeX ?? derived.eyeX;
  const eyeY = a.eyeAnchor?.eyeY ?? derived.eyeY;
  if (!blinkActive(Math.round(tSec * 24), seed)) return null; // 2 frames / 72-96
  // Blueprint 1.4: eyes_closed overlay sprite (tools/make-eyes-closed.py),
  // aligned to the front pose canvas; CSS lids remain fallback for
  // expression poses whose geometry differs.
  if (!a.expressionImg && a.img.endsWith('-front') && !a.mouthless) {
    return (
      <Img
        src={staticFile(`eyes/${charOf(a.img)}-eyes-closed.png`)}
        style={{position: 'absolute', left: 0, top: 0, width: w, height: h, objectFit: 'contain'}}
      />
    );
  }
  return (
    <>
      {eyeX.map((ex, i) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: w * ex - w * 0.055,
            top: h * eyeY - h * 0.014,
            width: w * 0.11,
            height: h * 0.03,
            background: f.skin,
            borderRadius: '50% 50% 50% 50% / 85% 85% 15% 15%',
            borderBottom: '3px solid #4a2c17',
          }}
        />
      ))}
    </>
  );
};

export const CharacterRig: React.FC<{
  a: Actor;
  /** seconds into the shot */
  local: number;
  dur: number;
  /** seconds into the episode (blink/breathing phase) */
  tSec: number;
  /** dialogue envelope amplitude 0..1 at this instant (speaking actors) */
  amp?: number;
  /** explicit phoneme; overrides amp-derived mouth shape */
  phoneme?: MouthShape;
  seed?: number;
  stageWidth?: number;
}> = ({a, local, dur, tSec, amp = 0, phoneme, seed = 0, stageWidth = 1280}) => {
  const pose = resolveActorPose(a, local, dur, tSec, amp, stageWidth);
  const {x, y, rot, sx, sy} = pose;
  const h = a.h;
  const svgChar = a.svg && ['arif','puchu','rasel'].includes(charOf(a.img))
    ? charOf(a.img) as 'arif'|'puchu'|'rasel' : null;
  const w = svgChar ? h * (svgChar==='puchu' ? 340/450 : 320/640) : actorWidth(a);
  // Follow-through: clipped top strip (hair/ears) trailing 0.125s behind.
  const ft = followThroughOffset(a, local, dur, tSec, amp, stageWidth);

  // Expression sprite swap: explicit img > per-emotion img > base img.
  const walking = /^(walk|run|sneak):/.test(a.anim || '');
  const walkSrc = walking && a.walkFrames?.length
    ? a.walkFrames[walkCycleFrame(tSec, a.walkFrames.length, (a.anim || '').startsWith('run'))]
    : undefined;
  const poseKey = a.pose ?? (a.emotion ? `${charOf(a.img)}-${a.emotion}` : a.img);
  const src =
    walkSrc ??
    a.expressionImg ??
    (a.emotion ? a.expressionImgs?.[a.emotion] : undefined) ??
    (a.mouthless ? `mouthless/${poseKey}.png` : `characters/${a.img}.png`);
  const shape = phoneme ?? a.phoneme ?? mouthShapeForAmp(amp);
  // Shadow shrinks/fades as the actor leaves the ground (jump/hop/fall).
  const groundY = a.groundY ?? a.y;
  const lift = Math.max(0, groundY - y);
  const shadow = contactShadow(lift);
  const shadowScale = shadow.scale;

  return (
    <>
      {/* contact ground shadow */}
      <div
        style={{
          position: 'absolute',
          left: x - w * 0.42 * shadowScale,
          top: groundY - 14,
          width: w * 0.84 * shadowScale,
          height: 26,
          borderRadius: '50%',
          background: 'radial-gradient(ellipse, rgba(0,0,0,0.55), rgba(0,0,0,0) 70%)',
          filter: `blur(${shadow.blur}px)`,
          opacity: shadow.opacity / 0.25 * 0.9,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: x - w / 2,
          top: y - h,
          width: w,
          height: h,
          transform: `rotate(${rot}deg) scale(${sx}, ${sy})`,
          transformOrigin: '50% 100%',
        }}
      >
        {svgChar ? (
          <SvgActor char={svgChar}
            pose={a.bodyPose ?? bodyPoseForAnim(
              a.speaking ? 'talk' : (a.anim||'idle').split(':')[0]==='sneak' ? 'walk' : (a.anim||'idle'),
              tSec, a.speaking ? amp : 0)}
            mouth={a.speaking ? Math.min(1, amp*1.4) : 0.08}
            blink={blinkActive(Math.round(tSec*24), seed)}
            emotion={a.emotion || 'idle'} anim={(a.anim||'idle').split(':')[0]} t={tSec}
            vx={/^(walk|run|sneak):/.test(a.anim||'') ? (parseFloat((a.anim||'').split(':')[1])-a.x)/Math.max(0.5,dur) : 0}
            lift={lift} />
        ) : a.bodyRig && hasBodyRig(charOf(a.img)) && a.img.endsWith('-front') && !walkSrc && !a.expressionImg ? (
          <BodyPartRig char={charOf(a.img)} mouthless={a.mouthless}
            pose={a.bodyPose ?? bodyPoseForAnim(a.anim || 'idle', tSec, amp)} />
        ) : (
          <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'contain'}} />
        )}
        {!svgChar && (Math.abs(ft.dx) > 0.6 || Math.abs(ft.dy) > 0.6) && (
          <Img src={staticFile(src)} style={{position: 'absolute', left: 0, top: 0,
            width: '100%', height: '100%', objectFit: 'contain',
            transform: `translate(${ft.dx / Math.max(0.2, Math.abs(sx))}px, ${ft.dy / Math.max(0.2, sy)}px) rotate(${ft.drot}deg)`,
            transformOrigin: '50% 8%',
            WebkitMaskImage: 'linear-gradient(to bottom, black 0%, black 9%, transparent 17%)',
            maskImage: 'linear-gradient(to bottom, black 0%, black 9%, transparent 17%)'}} />
        )}
        {!svgChar && charOf(a.img) === 'puchu' && (() => { const ts = tailSway(tSec, a.anim || 'idle'); return (
          <Img src={staticFile(src)} style={{position: 'absolute', left: 0, top: 0,
            width: '100%', height: '100%', objectFit: 'contain',
            transform: `translate(${ts.dx}px, 0px) rotate(${ts.rot}deg)`,
            transformOrigin: '76% 90%',
            WebkitMaskImage: 'radial-gradient(ellipse 34% 42% at 86% 74%, black 55%, transparent 78%)',
            maskImage: 'radial-gradient(ellipse 34% 42% at 86% 74%, black 55%, transparent 78%)'}} />
        ); })()}
        {!svgChar && (() => {
          // Mouth/blink ride the head joint when the body-part rig tilts it.
          const bp = a.bodyRig && hasBodyRig(charOf(a.img))
            ? (a.bodyPose ?? bodyPoseForAnim(a.anim || 'idle', tSec, amp)) : null;
          const headDeg = bp ? (bp.head ?? 0) + (bp.torso ?? bp.body ?? 0) : 0;
          const neckY = charOf(a.img) === 'puchu' ? 52 : 36.5;
          return (
            <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%',
              transform: `rotate(${headDeg}deg)`, transformOrigin: `50% ${neckY}%`, pointerEvents: 'none'}}>
              {!a.walkFrames && !a.noMouthOverlay && a.speaking && <Mouth a={a} w={w} h={h} shape={shape} />}
              {!a.walkFrames && <Blink a={a} w={w} h={h} tSec={tSec} seed={seed} />}
            </div>
          );
        })()}
      </div>
    </>
  );
};
