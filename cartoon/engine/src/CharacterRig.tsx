import React from 'react';
import {Img, spring, staticFile, useVideoConfig} from 'remotion';
import {blinkActive, breathingScale, charOf, clampSafeX, contactShadow, jumpPhysics, mouthShapeForAmp, talkHeadBob, walkBounce, walkCycleFrame, walkLean} from './pure';
import type {Actor, MouthShape} from './types';

export {charOf, mouthShapeForAmp};

// Mouth anchors (fractions of trimmed PNG) + eye positions + skin tone for
// blink lids. Ported from yt02 v3; extend when expression/mouth packs land
// (ROADMAP Phase 1.3/1.4) — sprites then replace the CSS mouth/lids.
const FACE: Record<string, {mx: number; my: number; ey: number; ex: number[]; skin: string; mw: number}> = {
  arif: {mx: 0.5, my: 0.33, ey: 0.255, ex: [0.425, 0.575], skin: '#f2b183', mw: 0.16},
  puchu: {mx: 0.5, my: 0.4, ey: 0.3, ex: [0.4, 0.6], skin: '#f7c873', mw: 0.14},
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
  // CSS mouth per shape: X/A closed line, B slight, C open, D wide-open
  // round, E/F rounded narrow, G teeth, H tongue.
  const open = {X: 0, A: 0.004, B: 0.018, C: 0.038, D: 0.045, E: 0.03, F: 0.02, G: 0.022, H: 0.04}[shape];
  const narrow = shape === 'D' || shape === 'E' || shape === 'F';
  const mw = w * f.mw * (narrow ? 0.72 : 1);
  const mh = Math.max(h * open, 2);
  return (
    <div
      style={{
        position: 'absolute',
        left: w * f.mx - mw / 2,
        top: h * f.my - mh / 2,
        width: mw,
        height: mh,
        borderRadius: narrow ? '50%' : '0 0 50% 50%/0 0 100% 100%',
        background: open === 0 ? 'transparent' : shape === 'H' ? '#c65b4e' : '#7a2e22',
        borderBottom: open === 0 ? '3px solid #8a4a2b' : '2px solid #5d2015',
        boxShadow: shape === 'C' || shape === 'D' || shape === 'G' ? 'inset 0 4px 0 #fff' : undefined,
      }}
    />
  );
};

const Blink: React.FC<{a: Actor; w: number; h: number; tSec: number; seed: number}> = ({a, w, h, tSec, seed}) => {
  const f = FACE[charOf(a.img)];
  if (!f) return null;
  const eyeX = a.eyeAnchor?.eyeX ?? f.ex;
  const eyeY = a.eyeAnchor?.eyeY ?? f.ey;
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

/**
 * Actor transform. All frequencies are time-based (seconds), so motion
 * speed is identical at any render fps — the v3 monolith's frame counts
 * assumed 30fps, reproduced here via f30 = tSec * 30.
 */
function actorTransform(a: Actor, local: number, dur: number, tSec: number, amp = 0) {
  const f30 = tSec * 30;
  let x = a.x;
  let y = a.y;
  let rot = 0;
  let sx = a.flip ? -1 : 1;
  let sy = 1;
  const p = dur > 0 ? Math.min(1, local / dur) : 0;
  const ease = (v: number) => v * v * (3 - 2 * v);
  const anim = a.anim || 'idle';
  const br = breathingScale(tSec); // slow breathing 1.0 -> 1.02
  sy *= br.scaleY; sx *= br.scaleX;
  if (anim.startsWith('walk:') || anim.startsWith('run:') || anim.startsWith('sneak:')) {
    const x1 = parseFloat(anim.split(':')[1]);
    x = a.x + (x1 - a.x) * ease(p);
    const sp = anim.startsWith('run') ? 5 : anim.startsWith('sneak') ? 9 : 7;
    y += walkBounce(tSec, anim.startsWith('run'));
    rot = walkLean(anim.startsWith('run'), x1 - a.x) + Math.sin((f30 / sp) * Math.PI) * 1.5;
    if (anim.startsWith('sneak')) {
      sy *= 0.88;
      rot += 4;
    }
  } else if (anim.startsWith('jump:')) {
    const x1 = parseFloat(anim.split(':')[1]);
    const jp = jumpPhysics(p, 135); // anticipation -> parabolic arc -> landing squash
    x = a.x + (x1 - a.x) * ease(p);
    y += jp.offsetY; sx *= jp.scaleX; sy *= jp.scaleY;
    rot = jp.phase === 'airborne' ? -6 : 0;
  } else if (anim === 'hop') {
    y -= Math.abs(Math.sin((f30 / 9) * Math.PI)) * 26;
    sy *= 1 + Math.sin((f30 / 9) * Math.PI) * 0.03;
  } else if (anim === 'shake') {
    x += Math.sin(f30 * 1.7) * 3;
    rot = Math.sin(f30 * 1.7) * 1.6;
  } else if (anim === 'kabil') {
    sy *= 1 + Math.sin(f30 / 11) * 0.025;
    rot = Math.sin(f30 / 11) * 2.2;
    y -= Math.abs(Math.sin(f30 / 11)) * 6;
  } else if (anim === 'laugh') {
    y -= Math.abs(Math.sin((f30 / 6) * Math.PI)) * 14;
    rot = Math.sin((f30 / 6) * Math.PI) * 4;
  } else if (anim === 'fall') {
    const fp = ease(Math.min(1, p * 1.6));
    rot = fp * -72;
    y += fp * 40;
    x += fp * 60;
  } else if (anim === 'crouch') {
    sy *= 0.82;
  } else if (anim === 'wave') {
    rot = Math.sin(f30 / 8) * 3;
  } else if (anim === 'fist') {
    y -= Math.abs(Math.sin(f30 / 10)) * 8;
  } else if (anim === 'facepalm') {
    rot = 5 + Math.sin(f30 / 16) * 1.5;
  } else if (anim === 'talk') {
    y += talkHeadBob(amp) - Math.abs(Math.sin(f30 / 7)) * 2;
  }
  if (a.speaking && anim !== 'talk') y += talkHeadBob(amp); // head-bob, not body scale
  return {x, y, rot, sx, sy};
}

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
  const {fps} = useVideoConfig();
  const tr = actorTransform(a, local, dur, tSec, amp);
  const x = clampSafeX(tr.x, stageWidth); // safe margin 10%-90%
  const {y, rot, sx, sy} = tr;
  const h = a.h;
  const w = h * (a.img.includes('-move-') ? 1.45 : a.img.includes('puchu') || a.img.includes('mini') ? 0.72 : 0.52);

  // Spring squash & stretch: pop-in on the cut, extra squash on jump
  // landing. spring() overshoots, giving the cartoon settle.
  const pop = spring({frame: local * fps, fps, config: {damping: 9, mass: 0.55, stiffness: 190}});
  let springSy = 0.94 + 0.06 * pop;
  let springSx = 1.04 - 0.04 * pop;
  if ((a.anim || '').startsWith('jump:') && dur > 0) {
    const land = spring({
      frame: Math.max(0, (local - dur * 0.87) * fps),
      fps,
      config: {damping: 7, mass: 0.6, stiffness: 220},
    });
    if (local > dur * 0.87) {
      springSy *= 1 - 0.1 * (1 - land);
      springSx *= 1 + 0.08 * (1 - land);
    }
  }
  // Speaking = head-bob y-=amp*3 in actorTransform (no body-scale pulse).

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
          transform: `rotate(${rot}deg) scale(${sx * springSx}, ${sy * springSy})`,
          transformOrigin: '50% 100%',
        }}
      >
        <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'contain'}} />
        {a.speaking && <Mouth a={a} w={w} h={h} shape={shape} />}
        <Blink a={a} w={w} h={h} tSec={tSec} seed={seed} />
      </div>
    </>
  );
};
