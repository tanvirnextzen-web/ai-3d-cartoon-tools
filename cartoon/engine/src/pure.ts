// Dependency-free pure logic for the cartoon engine (no React/Remotion
// imports), extracted so it can be unit-tested directly under Node's
// type-stripping (tools/tests/test_engine_pure.py). CharacterRig.tsx,
// Subtitle.tsx and Episode.tsx import from here — keep behaviour changes
// in this file so the tests always exercise the real render logic.
import type {Dialogue, EnvelopeData, MouthShape} from './types';

/** Sprite basename -> character key: 'arif-front' -> 'arif',
 *  'puchu-move-2' -> 'puchu', 'karim-chacha-left' -> 'karim-chacha'. */
export const charOf = (img: string) => img.replace(/-(front|left|right|back|move(-\d)?)$/, '');

/** Envelope amplitude (0..1) -> Rhubarb-style mouth shape.
 *  Thresholds: <0.08 rest (X), <0.35 slight (B), <0.7 open (C), else
 *  wide-open (D). Boundaries belong to the louder shape. */
export function mouthShapeForAmp(amp: number): MouthShape {
  return amp < 0.08 ? 'X' : amp < 0.35 ? 'B' : amp < 0.7 ? 'C' : 'D';
}

/** Karaoke word split: plain single-space split, exactly as rendered
 *  (double spaces / leading space yield empty tokens — scripts are
 *  expected to be single-spaced). */
export function splitSubtitleWords(text: string): string[] {
  return text.split(' ');
}

/** Index of the highlighted karaoke word for dialogue progress 0..1.
 *  Progress is clamped; at progress 1 this returns wordCount (one past
 *  the last word) so every word renders as already-spoken. */
export function activeWordIndex(progress: number, wordCount: number): number {
  return Math.floor(Math.min(1, Math.max(0, progress)) * wordCount);
}

export type WordState = 'active' | 'done' | 'upcoming';

export function wordState(index: number, active: number): WordState {
  return index === active ? 'active' : index < active ? 'done' : 'upcoming';
}

/** Dialogue progress 0..1 at shot-local time; a zero/negative dialogue
 *  duration counts as fully spoken. */
export function subtitleProgress(local: number, dlgDur: number): number {
  return dlgDur > 0 ? Math.min(1, local / dlgDur) : 1;
}

/** Subtitle stays up for a 0.2s tail after the dialogue ends. */
export function isSubtitleVisible(local: number, dlgDur: number): boolean {
  return local < dlgDur + 0.2;
}

/**
 * Dialogue envelope amplitude at shot-local time `local` (seconds).
 * Envelopes are RMS arrays sampled at envelopes.fps (yt02: 30fps);
 * indexing by time — floor(t * envFps) — makes them render-fps
 * independent, so 24fps rendering needs no resampled data. Multiple
 * dialogue files are sequenced back-to-back using each array's length
 * as its duration (the v3 monolith only ever read files[0]).
 */
export function dialogueAmp(env: EnvelopeData, dlg: Dialogue, local: number): number {
  const envFps = env.fps || 30;
  let t = local + (dlg.startOffset ?? 0); // listener-split continuation
  for (const file of dlg.files) {
    const arr = env.envelopes[file] || [];
    const dur = arr.length / envFps;
    if (t < dur) return arr[Math.min(arr.length - 1, Math.floor(t * envFps))] || 0;
    t -= dur;
  }
  return 0;
}

/** Blueprint jump physics: anticipation squash (first 12%), parabolic
 *  arc offsetY=-4*h*t*(1-t) with stretch, landing squash (last 12%). */
export function jumpPhysics(p: number, jumpHeight = 135) {
  const t = Math.min(1, Math.max(0, p));
  if (t < 0.12) { const k = t / 0.12; return {offsetY: 0, scaleX: 1 + 0.12 * k, scaleY: 1 - 0.15 * k, phase: 'anticipation'}; }
  if (t > 0.88) { const k = (t - 0.88) / 0.12; const s = Math.sin(k * Math.PI); return {offsetY: 0, scaleX: 1 + 0.15 * s, scaleY: 1 - 0.18 * s, phase: 'landing'}; }
  const u = (t - 0.12) / 0.76;
  return {offsetY: -4 * jumpHeight * u * (1 - u), scaleX: 0.9, scaleY: 1.12, phase: 'airborne'};
}
/** Walk cycle ping-pong [1,2,3,2] (0-based [0,1,2,1]): no hard 3->1 snap. */
export function walkCycleFrame(tSec: number, frameCount = 3, run = false): number {
  if (frameCount <= 0) return 0;
  if (frameCount === 1) return 0;
  const step = run ? 0.08 : 0.125;
  const seq = [...Array(frameCount).keys(), ...Array(frameCount-2).keys()].map((v,i)=> i<frameCount? v : frameCount-2-(i-frameCount));
  return seq[Math.floor(Math.max(0, tSec) / step) % seq.length];
}
export function walkLean(run=false, dir=1): number { return (run?10:4)*Math.sign(dir||1); }
export function talkHeadBob(amp:number): number { return -Math.max(0,Math.min(1,amp))*3; }
/** Camera cy headroom clamp: keep heads in frame on jump/medium shots. */
export function clampCameraCy(cy:number, height:number): number {
  return Math.min(height*0.62, Math.max(height*0.42, cy));
}
export function walkBounce(tSec: number, run = false): number {
  return -Math.abs(Math.sin(tSec * Math.PI * (run ? 5 : 3.2))) * (run ? 16 : 12);
}
/** Slow breathing 1.0 -> 1.02 (blueprint), ~3.2s cycle. */
export function breathingScale(tSec: number) {
  const s = (Math.sin((tSec / 3.2) * Math.PI * 2) + 1) / 2;
  return {scaleX: 1 - 0.008 * s, scaleY: 1 + 0.02 * s};
}
/** Blink 2 frames every 72-96 frames @24fps, seeded per actor. */
export function blinkActive(frame: number, seed = 0): boolean {
  const cycle = 72 + (Math.abs(Math.round(seed * 13)) % 25);
  return ((frame + Math.abs(Math.round(seed * 29))) % cycle) < 2;
}
/** Safe margin: clamp actor centre x into 10%-90% of stage width. */
export function clampSafeX(x: number, width: number): number {
  return Math.min(width * 0.9, Math.max(width * 0.1, x));
}
export function isInSafeMargin(x: number, width: number): boolean {
  return x >= width * 0.1 && x <= width * 0.9;
}
/** Prop bound to actor hand anchor (fractions of actor w/h, feet-centre origin). */
export function handAnchorPos(actor: {x:number;y:number;h:number;w?:number;flip?:number|boolean},
  hand: {handX:number;handY:number;offsetX?:number;offsetY?:number;rot?:number}) {
  const w = actor.w ?? actor.h * 0.52;
  const dir = actor.flip ? -1 : 1;
  return {x: actor.x + dir * (hand.handX - 0.5) * w + (hand.offsetX ?? 0),
          y: actor.y - actor.h + hand.handY * actor.h + (hand.offsetY ?? 0), rot: (hand.rot ?? 0) * dir};
}
/** Contact shadow: opacity 0.25 grounded, fades/shrinks with lift. */
export function contactShadow(lift: number) {
  const k = Math.max(0, 1 - lift / 420);
  return {scale: Math.max(0.45, k), opacity: 0.25 * Math.max(0.35, k), blur: 4};
}
export interface PoseAnchor {mouthX:number;mouthY:number;scale:number;rot:number;handX?:number;handY?:number;eyeX?:number[];eyeY?:number}
/** Per-pose anchor lookup with character-front fallback; null if unknown. */
export function poseAnchor(anchors: Record<string, PoseAnchor>, poseKey: string): PoseAnchor | null {
  if (anchors[poseKey]) return anchors[poseKey];
  const char = poseKey.replace(/-(front|angry|confused|happy|laughing|shocked|idle|left|right|back)$/, '');
  return anchors[`${char}-front`] ?? null;
}

/** Sprite width from height, shared by rig + prop anchor (single source). */
export function actorWidth(a: {img: string; h: number}): number {
  return a.h * (a.img.includes('-move-') ? 1.45
    : a.img.includes('puchu') || a.img.includes('mini') ? 0.72 : 0.52);
}
/** Deterministic damped spring 0->1 (analytic), replaces Remotion spring()
 *  in the rig so PropView can compute the IDENTICAL pose in pure code. */
export function springValue(tSec: number, damping = 9, mass = 0.55, stiffness = 190): number {
  if (tSec <= 0) return 0;
  const w0 = Math.sqrt(stiffness / mass);
  const zeta = damping / (2 * Math.sqrt(stiffness * mass));
  if (zeta >= 1) return 1 - Math.exp(-w0 * tSec) * (1 + w0 * tSec);
  const wd = w0 * Math.sqrt(1 - zeta * zeta);
  return 1 - Math.exp(-zeta * w0 * tSec) *
    (Math.cos(wd * tSec) + (zeta * w0 / wd) * Math.sin(wd * tSec));
}
/** Walk travel fraction: 10% anticipation wind-up (steps back), eased
 *  travel, overshoot past target then settle back in the last 10%. */
export function walkProgress(p: number): number {
  const t = Math.min(1, Math.max(0, p));
  if (t < 0.1) return -0.035 * Math.sin((t / 0.1) * Math.PI * 0.5);
  if (t > 0.9) { const k = (t - 0.9) / 0.1; return 1 + 0.022 * Math.sin(k * Math.PI); }
  const u = (t - 0.1) / 0.8;
  return -0.035 + 1.035 * (u * u * (3 - 2 * u));
}
export interface ActorPose {x: number; y: number; rot: number; sx: number; sy: number; groundY: number}
/**
 * THE shared actor pose resolver (iteration 2). CharacterRig renders the
 * sprite with this; PropView's animatedHandAnchorPos uses the same call,
 * so a hand-bound prop tracks walk/jump/hop exactly — no static-x/y lag
 * (Gemini-missed gap #1, verified: old PropView passed raw actor x/y).
 * Includes pop-in spring + jump-landing spring so prop and body agree.
 */
export function resolveActorPose(
  a: {img: string; x: number; y: number; h: number; anim?: string; flip?: number | boolean; speaking?: boolean; groundY?: number},
  local: number, dur: number, tSec: number, amp = 0, stageWidth = 1280,
): ActorPose {
  const f30 = tSec * 30;
  let x = a.x; let y = a.y; let rot = 0;
  let sx = a.flip ? -1 : 1; let sy = 1;
  const p = dur > 0 ? Math.min(1, Math.max(0, local / dur)) : 0;
  const ease = (v: number) => v * v * (3 - 2 * v);
  const anim = a.anim || 'idle';
  const br = breathingScale(tSec);
  sy *= br.scaleY; sx *= br.scaleX;
  if (/^(walk|run|sneak):/.test(anim)) {
    const x1 = parseFloat(anim.split(':')[1]);
    const run = anim.startsWith('run');
    x = a.x + (x1 - a.x) * walkProgress(p);
    const sp = run ? 5 : anim.startsWith('sneak') ? 9 : 7;
    if (p >= 0.1) y += walkBounce(tSec, run);
    else { sy *= 1 - 0.07 * Math.sin((p / 0.1) * Math.PI * 0.5); } // wind-up crouch
    rot = (p < 0.1 ? -walkLean(run, x1 - a.x) * 0.6 : walkLean(run, x1 - a.x))
      + Math.sin((f30 / sp) * Math.PI) * 1.5;
    if (anim.startsWith('sneak')) { sy *= 0.88; rot += 4; }
  } else if (anim.startsWith('jump:')) {
    const x1 = parseFloat(anim.split(':')[1]);
    // Asymmetric ease: anticipation crouch (first 12%), fast launch,
    // slow hang at apex, fast drop — not symmetric smoothstep.
    const jp = jumpPhysics(p, 135);
    const asym = p < 0.12 ? -0.03 * Math.sin((p / 0.12) * Math.PI * 0.5)
      : 1 - Math.pow(1 - (p - 0.12) / 0.88, 2.2); // easeOut: quick start
    x = a.x + (x1 - a.x) * Math.min(1, asym + 0.03);
    y += jp.offsetY; sx *= jp.scaleX; sy *= jp.scaleY;
    if (p < 0.12) { sy *= 1 - 0.1 * Math.sin((p / 0.12) * Math.PI * 0.5); sx *= 1.05; }
    rot = jp.phase === 'airborne' ? -6 : 0;
  } else if (anim === 'hop') {
    y -= Math.abs(Math.sin((f30 / 9) * Math.PI)) * 26;
    sy *= 1 + Math.sin((f30 / 9) * Math.PI) * 0.03;
  } else if (anim === 'shake') {
    x += Math.sin(f30 * 1.7) * 3; rot = Math.sin(f30 * 1.7) * 1.6;
  } else if (anim === 'kabil') {
    sy *= 1 + Math.sin(f30 / 11) * 0.025; rot = Math.sin(f30 / 11) * 2.2;
    y -= Math.abs(Math.sin(f30 / 11)) * 6;
  } else if (anim === 'laugh') {
    y -= Math.abs(Math.sin((f30 / 6) * Math.PI)) * 14;
    rot = Math.sin((f30 / 6) * Math.PI) * 4;
  } else if (anim === 'fall') {
    // Anticipation lean-back (10%), fast asymmetric drop, hit-stop
    // freeze 2 frames at impact (p .62-.70), then settle squash.
    if (p < 0.1) { const k = Math.sin((p / 0.1) * Math.PI * 0.5); rot = 6 * k; sy *= 1 + 0.04 * k; }
    else {
      const q = Math.min(1, (p - 0.1) / 0.52);
      const fp = q * q * (2 - q); // easeIn-ish: accelerates into impact
      rot = 6 - fp * 40; y += fp * 8; x += fp * 22; // gentler: no bottom/edge crop
      if (p >= 0.62 && p < 0.7) { sy *= 0.88; sx *= 1.1; } // hit-stop squash hold
      else if (p >= 0.7) { const s = springValue(local - dur * 0.7, 7, 0.6, 220);
        sy *= 1 - 0.08 * (1 - s); sx *= 1 + 0.06 * (1 - s); }
    }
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
  if (a.speaking && anim !== 'talk') y += talkHeadBob(amp);
  // Pop-in spring squash (was Remotion spring in rig only -> prop desync).
  const pop = springValue(local, 9, 0.55, 190);
  sy *= 0.94 + 0.06 * pop; sx *= 1.04 - 0.04 * pop;
  if (anim.startsWith('jump:') && dur > 0 && local > dur * 0.87) {
    const land = springValue(local - dur * 0.87, 7, 0.6, 220);
    sy *= 1 - 0.1 * (1 - land); sx *= 1 + 0.08 * (1 - land);
  }
  return {x: clampSafeX(x, stageWidth), y, rot, sx, sy, groundY: a.groundY ?? a.y};
}
/** Hand anchor in stage space for the ANIMATED pose: hand point rotated/
 *  scaled about the feet-centre origin exactly like the sprite transform. */
export function animatedHandAnchorPos(
  a: {img: string; x: number; y: number; h: number; anim?: string; flip?: number | boolean; speaking?: boolean; groundY?: number},
  hand: {handX: number; handY: number; offsetX?: number; offsetY?: number; rot?: number},
  local: number, dur: number, tSec: number, amp = 0, stageWidth = 1280,
) {
  const pose = resolveActorPose(a, local, dur, tSec, amp, stageWidth);
  const w = actorWidth(a);
  const dx = (hand.handX - 0.5) * w * pose.sx;
  const dy = (-a.h + hand.handY * a.h) * pose.sy;
  const r = (pose.rot * Math.PI) / 180;
  const dir = a.flip ? -1 : 1;
  return {
    x: pose.x + dx * Math.cos(r) - dy * Math.sin(r) + (hand.offsetX ?? 0) * dir,
    y: pose.y + dx * Math.sin(r) + dy * Math.cos(r) + (hand.offsetY ?? 0),
    rot: (hand.rot ?? 0) * dir + pose.rot,
  };
}
/** Follow-through lag offset: where the pose was `lagSec` ago vs now,
 *  capped so a clipped hair/ear/tail layer trails without ghosting. */
export function followThroughOffset(
  a: Parameters<typeof resolveActorPose>[0], local: number, dur: number,
  tSec: number, amp = 0, stageWidth = 1280, lagSec = 0.125, cap = 7,
) {
  const now = resolveActorPose(a, local, dur, tSec, amp, stageWidth);
  const past = resolveActorPose(a, Math.max(0, local - lagSec), dur, Math.max(0, tSec - lagSec), amp, stageWidth);
  const clamp = (v: number) => Math.max(-cap, Math.min(cap, v));
  return {dx: clamp(past.x - now.x), dy: clamp(past.y - now.y),
          drot: Math.max(-3, Math.min(3, past.rot - now.rot))};
}
/** Cartoon CSS mouth geometry per phoneme: width scale, openness (frac of
 *  sprite h), teeth strip + tongue visibility. Dark inside, white teeth
 *  on top, pink tongue at bottom — TV-cartoon mouth, not a flat oval. */
export function mouthShapeStyle(shape: string) {
  const table: Record<string, {widthScale: number; open: number; teeth: number; tongue: number}> = {
    X: {widthScale: 0.55, open: 0, teeth: 0, tongue: 0},
    A: {widthScale: 0.8, open: 0.006, teeth: 0.3, tongue: 0},
    B: {widthScale: 0.95, open: 0.02, teeth: 0.45, tongue: 0.15},
    C: {widthScale: 1, open: 0.042, teeth: 0.32, tongue: 0.4},
    D: {widthScale: 0.78, open: 0.052, teeth: 0.22, tongue: 0.5},
    E: {widthScale: 0.62, open: 0.034, teeth: 0.25, tongue: 0.3},
    F: {widthScale: 0.55, open: 0.024, teeth: 0.5, tongue: 0.1},
    G: {widthScale: 1.05, open: 0.026, teeth: 0.7, tongue: 0.05},
    H: {widthScale: 0.9, open: 0.045, teeth: 0.18, tongue: 0.65},
  };
  return table[shape] ?? table.X;
}

/** Eye anchor derived from a pose's mouth anchor (validated smoothness):
 *  anchors.json eyeY is pixel-measured where present; when a shot only
 *  carries mouthAnchor, derive eyeY = mouthY - per-character gap measured
 *  across anchors.json poses (arif .08, puchu .13, rasel .065, karim .05)
 *  instead of falling back to the front-pose FACE default, which put lids
 *  on the forehead/nose on expression poses. */
export const EYE_MOUTH_GAP: Record<string, number> = {
  arif: 0.08, puchu: 0.13, rasel: 0.065, 'karim-chacha': 0.05,
};
export function deriveEyeY(mouthY: number, char: string): number {
  const gap = EYE_MOUTH_GAP[char] ?? 0.08;
  return Math.min(0.6, Math.max(0.05, mouthY - gap));
}
export function deriveEyeAnchor(
  mouthAnchor: {mouthX: number; mouthY: number} | undefined,
  char: string,
  fallback: {eyeX: number[]; eyeY: number},
): {eyeX: number[]; eyeY: number} {
  if (!mouthAnchor) return fallback;
  const spread = char === 'puchu' ? 0.1 : 0.075;
  return {eyeX: [mouthAnchor.mouthX - spread, mouthAnchor.mouthX + spread],
          eyeY: deriveEyeY(mouthAnchor.mouthY, char)};
}

/** Puchu tail secondary motion: clipped tail layer sways with lag behind
 *  body motion; amplitude grows on walk/run/jump, gentle idle wag. */
export function tailSway(tSec: number, anim = 'idle'): {rot: number; dx: number} {
  const active = /^(walk|run|sneak|jump)/.test(anim);
  const amp = anim.startsWith('run') ? 9 : active ? 6.5 : 3.5;
  const speed = anim.startsWith('run') ? 7.5 : active ? 5.5 : 3.2;
  const ph = tSec * speed - 0.45; // lag behind body
  return {rot: Math.sin(ph) * amp, dx: Math.sin(ph) * amp * 0.35};
}

/** Prop grip point (fraction of prop image) that must land on the hand.
 *  Cricket bat art: handle grip top-right ~(0.86,0.16), blade down-left,
 *  aspect 900/757. Old PropView centred the image on the hand, so the
 *  handle floated ~0.36w right / 0.34h above the fist (grip approximate). */
export const PROP_GRIPS: Record<string, {gripX: number; gripY: number; aspect: number}> = {
  'props/prop-cricket-bat.png': {gripX: 0.86, gripY: 0.16, aspect: 900 / 757},
  'props/prop-red-ball.png': {gripX: 0.5, gripY: 0.5, aspect: 1},
  'props/prop-white-ball.png': {gripX: 0.5, gripY: 0.5, aspect: 1},
};
export function propGrip(img: string, gripX?: number, gripY?: number, aspect?: number) {
  const g = PROP_GRIPS[img] ?? {gripX: 0.5, gripY: 0.5, aspect: 0.8};
  return {gripX: gripX ?? g.gripX, gripY: gripY ?? g.gripY, aspect: aspect ?? g.aspect};
}
/** Top-left for a hand-bound prop so its grip point sits on (cx,cy). */
export function propGripTopLeft(cx: number, cy: number, h: number, img: string,
  gripX?: number, gripY?: number, aspect?: number) {
  const g = propGrip(img, gripX, gripY, aspect);
  const w = h * g.aspect;
  return {left: cx - g.gripX * w, top: cy - g.gripY * h, width: w,
          originX: g.gripX * 100, originY: g.gripY * 100};
}

/** --- Body-part FK rig (tools/make-body-parts.py) ---
 * Joint angles in degrees, keyed by part name (upperArmR, lowerArmR...).
 * Nested CSS transforms do the FK in BodyPartRig; these helpers compute
 * the same chain analytically (prop-to-hand after a wave, tests). */
export type BodyPose = Record<string, number>;
export function rotatePoint(px: number, py: number, cx: number, cy: number, deg: number) {
  const r = (deg * Math.PI) / 180, c = Math.cos(r), s = Math.sin(r);
  return {x: cx + (px - cx) * c - (py - cy) * s, y: cy + (px - cx) * s + (py - cy) * c};
}
/** World position of `point` (sprite fractions) after rotating through a
 * chain of joints [{pivot:[x,y], deg}] root-first. */
export function fkPoint(point: [number, number],
  chain: {pivot: [number, number]; deg: number}[]) {
  let p = {x: point[0], y: point[1]};
  // Apply innermost joint first: a point in the child part is moved by its
  // own joint, then carried by every ancestor joint.
  for (let i = chain.length - 1; i >= 0; i--) {
    p = rotatePoint(p.x, p.y, chain[i].pivot[0], chain[i].pivot[1], chain[i].deg);
  }
  return p;
}
export const clampJoint = (deg: number, limit: number) =>
  Math.min(limit, Math.max(-limit, deg));
/** Procedural poses for the body-part rig. wave: right arm up + elbow
 * oscillation + head tilt; walk: opposite arm/leg swing + knee bend;
 * talk: head bob/tilt + small hand gesture; idle: breathing sway only.
 * Angles are modest on purpose: part art has no occluded pixels, so
 * bends past ~50deg tear visible gaps at joints (parts/README.md). */
export function bodyPoseForAnim(anim: string, tSec: number, amp = 0): BodyPose {
  const s = Math.sin(tSec * Math.PI * 2);
  if (anim === 'wave') return {
    upperArmR: -132, lowerArmR: 18 + s * 26, handR: s * 18,
    upperArmL: 6, lowerArmL: -8, head: 7 + s * 2, torso: -2,
    frontUpperR: -42, frontLowerR: 16 + s * 22, pawR: s * 16,
    earL: s * 5, earR: -s * 5, tail: s * 10,
  };
  if (/^(walk|run|sneak)/.test(anim)) {
    const run = anim.startsWith('run'), f = run ? 2.6 : 1.7, a = run ? 34 : 22;
    const sw = Math.sin(tSec * Math.PI * 2 * f), sw2 = Math.sin(tSec * Math.PI * 2 * f + Math.PI);
    return {
      upperLegL: sw * a, upperLegR: sw2 * a,
      lowerLegL: Math.max(0, -sw) * (run ? 55 : 38), lowerLegR: Math.max(0, -sw2) * (run ? 55 : 38),
      footL: sw * 10, footR: sw2 * 10,
      upperArmL: sw2 * a * 0.8, upperArmR: sw * a * 0.8,
      lowerArmL: -18 - Math.max(0, sw2) * 20, lowerArmR: -18 - Math.max(0, sw) * 20,
      head: sw * 2.5, torso: run ? 6 : 3,
      frontUpperL: sw * 16, frontUpperR: sw2 * 16, tail: sw * 8,
    };
  }
  if (anim === 'laugh') return {head:-8+s*4, torso:-4+s*3, upperArmL:-30+s*14, upperArmR:-30-s*14,
    lowerArmL:-40, lowerArmR:-40, earL:s*8, earR:-s*8, tail:s*14, frontUpperL:-20+s*10, frontUpperR:-20-s*10};
  if (anim === 'facepalm') return {head:12, torso:5, upperArmR:-96, lowerArmR:-118, handR:-20, upperArmL:8, earL:-14, earR:-14, tail:-6};
  if (anim === 'fist') return {head:-4, torso:-3, upperArmR:-58+s*8, lowerArmR:-92, upperArmL:14, earL:-10, earR:-10, tail:s*8};
  if (anim === 'kabil') return {head:-7+s*2, torso:-4, upperArmL:-24, upperArmR:-24, lowerArmL:-66, lowerArmR:-66,
    earL:-6, earR:-6, tail:s*12, frontUpperL:-26, frontUpperR:-26, frontLowerL:-30, frontLowerR:-30};
  if (anim === 'crouch' || anim === 'fall') return {head:14, torso:12, upperLegL:-34, upperLegR:-34,
    lowerLegL:52, lowerLegR:52, upperArmL:-44, upperArmR:-44, lowerArmL:-30, lowerArmR:-30,
    earL:-18, earR:-18, tail:-14, frontUpperL:-30, frontUpperR:-30};
  if (anim === 'shake') return {head:Math.sin(tSec*22)*9, torso:Math.sin(tSec*22)*3,
    earL:Math.sin(tSec*22)*16, earR:-Math.sin(tSec*22)*16, tail:Math.sin(tSec*18)*12};
  if (anim.startsWith('jump') || anim === 'hop') return {head:-6, torso:-4, upperArmL:-120, upperArmR:-120,
    lowerArmL:-24, lowerArmR:-24, upperLegL:-24, upperLegR:18, lowerLegL:38, lowerLegR:22,
    earL:-16, earR:-16, tail:-18, frontUpperL:-52, frontUpperR:-52};
  if (anim === 'talk' || amp > 0) return {
    head: Math.sin(tSec * 3.1) * 3.5, torso: Math.sin(tSec * 1.6) * 1.5,
    upperArmR: -14 - amp * 22, lowerArmR: -24 - amp * 26, handR: Math.sin(tSec * 5) * 10 * amp,
    earL: Math.sin(tSec * 4.2) * 3, tail: Math.sin(tSec * 3.2) * 6,
  };
  return {head: Math.sin(tSec * 1.1) * 1.6, torso: Math.sin(tSec * 0.9) * 0.8,
    upperArmL: Math.sin(tSec * 1.3) * 2.5, upperArmR: -Math.sin(tSec * 1.3) * 2.5,
    earL: Math.sin(tSec * 2.3) * 2, earR: -Math.sin(tSec * 2.3) * 2,
    tail: Math.sin(tSec * 3.2) * 5};
}

/** --- SVG vector rig motion (Gemini spec, validated) ---
 * Overshoot ease: passes target then settles (back-out). s=1.70158
 * standard; larger s = bigger overshoot. easeOutBack(0)=0, (1)=1. */
export function easeOutBack(t: number, s = 1.70158): number {
  const u = Math.min(1, Math.max(0, t)) - 1;
  return 1 + (s + 1) * u * u * u + s * u * u;
}
/** Overshoot interpolation from->to with back-out easing. */
export function overshootValue(from: number, to: number, t: number, s = 1.70158): number {
  return from + (to - from) * easeOutBack(t, s);
}
/** Hit-stop: freeze animation time for `holdSec` starting at `hitAt`
 * (impact frame holds 2-4 frames @24fps), then resume shifted so no
 * time is lost/gained overall after the hold. */
export function hitStopTime(tSec: number, hitAt: number, holdSec = 0.125): number {
  if (tSec < hitAt) return tSec;
  if (tSec < hitAt + holdSec) return hitAt;
  return tSec - holdSec;
}
export function isHitStop(tSec: number, hitAt: number, holdSec = 0.125): boolean {
  return tSec >= hitAt && tSec < hitAt + holdSec;
}
/** Smear-frame ghosts for fast motion: copies trailing opposite the
 * velocity, stretched along motion, fading. Below threshold: none
 * (smear on slow motion reads as blur/ghosting defect). */
export function smearGhosts(vx: number, vy = 0, threshold = 260) {
  const speed = Math.hypot(vx, vy);
  if (speed < threshold) return [] as {dx:number;dy:number;opacity:number;stretch:number}[];
  const k = Math.min(1, (speed - threshold) / 700);
  return [1, 2, 3].map((i) => ({
    dx: -vx * 0.028 * i, dy: -vy * 0.028 * i,
    opacity: (0.22 - i * 0.055) * (0.5 + k * 0.5),
    stretch: 1 + 0.1 * k * i,
  }));
}
/** Joint cap geometry: cap circle radius = limb half-width; outline cap
 * radius adds stroke so rotating a limb never opens a seam/gap and the
 * outline stays continuous (cap drawn same fill, no stroke seam). */
export function jointCap(limbWidth: number, outline = 5) {
  return {fillR: limbWidth / 2, outlineR: limbWidth / 2 + outline / 2,
          overlap: limbWidth * 0.18};
}
/** SVG layer order (Gemini): far limbs < tail < torso < near leg <
 * head < near arm. Exported so tests pin the order. */
export const SVG_LAYER_ORDER = ['armFar','legFar','tail','torso','legNear','head','armNear'] as const;

/** Procedural face emotion: brow tilt/lift, eyelid openness (1=open),
 * pupil offset/scale. One table drives Arif+Puchu SVG faces. */
export function emotionFace(emotion: string) {
  const t: Record<string, {browTilt:number;browLift:number;lid:number;pupilDx:number;pupilDy:number;pupilScale:number}> = {
    idle:      {browTilt:0,  browLift:0,  lid:1,    pupilDx:0, pupilDy:0,  pupilScale:1},
    happy:     {browTilt:-6, browLift:-4, lid:0.82, pupilDx:0, pupilDy:-2, pupilScale:1.05},
    surprised: {browTilt:-10,browLift:-12,lid:1.18, pupilDx:0, pupilDy:-3, pupilScale:0.72},
    angry:     {browTilt:16, browLift:7,  lid:0.62, pupilDx:0, pupilDy:2,  pupilScale:0.85},
    sad:       {browTilt:-14,browLift:-2, lid:0.7,  pupilDx:0, pupilDy:4,  pupilScale:1.1},
    confused:  {browTilt:8,  browLift:-6, lid:0.9,  pupilDx:5, pupilDy:-2, pupilScale:0.95},
    scared:    {browTilt:-12,browLift:-10,lid:1.12, pupilDx:-4,pupilDy:-3, pupilScale:0.65},
  };
  return t[emotion] ?? t.idle;
}
/** 2-bone IK (elbow/knee): joint angles deg for segment lengths l1,l2
 * reaching (dx,dy) from root; bend=+1 elbow/knee one way, -1 other.
 * Target clamped to reachable annulus. */
export function twoBoneIK(dx: number, dy: number, l1: number, l2: number, bend = 1) {
  const d = Math.min(l1 + l2 - 0.001, Math.max(Math.abs(l1 - l2) + 0.001, Math.hypot(dx, dy)));
  const cosElbow = (d * d - l1 * l1 - l2 * l2) / (2 * l1 * l2);
  const elbow = Math.acos(Math.min(1, Math.max(-1, cosElbow)));
  const base = Math.atan2(dy, dx);
  const shoulder = base - bend * Math.atan2(l2 * Math.sin(elbow), l1 + l2 * Math.cos(elbow));
  // Convert: our limb rest direction is +y (down); angle from down, deg.
  const fromDown = (a: number) => ((a * 180) / Math.PI) - 90;
  return {rootDeg: fromDown(shoulder) * -1, jointDeg: bend * (180 - (elbow * 180) / Math.PI), reach: d};
}
/** 3/4 profile for travel: compress x, shift face toward travel dir,
 * flip sign by direction. Front rig reads as 3/4 without new art. */
export function profileTransform(dir: number, amount = 1) {
  const s = Math.sign(dir || 1);
  return {scaleX: s * (1 - 0.16 * amount), faceShift: s * 14 * amount, skewY: -2 * amount};
}

/** --- Gemini final feedback (validated) --- */
/** Spine: pelvis counter-rotates chest (walk/run/twist); chest carries
 * head+arms, pelvis carries legs+shorts. */
export function spinePose(anim:string,tSec:number,amp=0){
  const run=anim==='run',walk=anim==='walk';
  const f=run?2.6:walk?1.7:0.9, sw=Math.sin(tSec*Math.PI*2*f);
  const a=run?11:walk?7:2.5;
  return {pelvis:sw*a, chest:-sw*a*0.8+(anim==='talk'?Math.sin(tSec*1.6)*2:0),
    pelvisY:Math.abs(Math.cos(tSec*Math.PI*2*f))*(run?7:walk?4:1),
    chestY:-Math.abs(Math.sin(tSec*Math.PI*2*f))*(run?5:walk?3:1)+amp*-2};
}
/** Limb-only smear: ghosts for fast limbs, body stays solid (whole-body
 * ghost reads as blur defect). */
export function limbSmear(vx:number,vy=0,threshold=200){
  return smearGhosts(vx,vy,threshold).map(g=>({...g,opacity:g.opacity*1.5,limbsOnly:true}));
}
/** Turn squash: scaleX=cos(yaw), min .18 at profile; back when |yaw|>90. */
export function turnTransform(yawDeg:number){
  const r=yawDeg*Math.PI/180, c=Math.cos(r);
  return {scaleX:Math.sign(c||1)*Math.max(0.18,Math.abs(c)),
    squashY:1+0.08*(1-Math.abs(c)), back:Math.abs(((yawDeg+180)%360+360)%360-180)>90,
    faceShift:Math.sin(r)*18};
}
/** lookAt pupil offset clamped inside eye white. */
export function lookAtPupil(dx:number,dy:number,max=7){
  const d=Math.hypot(dx,dy)||1, k=Math.min(1,max/d);
  return {dx:dx*k,dy:dy*k*0.7};
}
/** 2.5D head parallax: face layer shifts more than hair/back layer. */
export function headParallax(yawDeg:number,pitchDeg=0){
  const s=Math.sin(yawDeg*Math.PI/180);
  return {faceDx:s*16,faceDy:pitchDeg*0.35,hairDx:s*5,earDx:s*9};
}
/** Drag extremities: hands/feet/tail lag opposite velocity, capped. */
export function dragOffset(vx:number,vy=0,cap=26){
  const c=(v:number)=>Math.max(-cap,Math.min(cap,v));
  return {handDeg:c(-vx*0.045),footDeg:c(-vx*0.03),tailDeg:c(-vx*0.06),dy:c(vy*0.04)};
}
/** Dynamic shadow+rim: shadow shrinks/fades with lift, stretches with
 * speed; rim opacity/width grow with speed+lift. */
export function dynamicShadowRim(lift:number,vx=0){
  const k=Math.max(0,1-lift/420), sp=Math.min(1,Math.abs(vx)/600);
  return {shadowScaleX:Math.max(.45,k)*(1+sp*.35),shadowScaleY:Math.max(.4,k),
    shadowOpacity:.32*Math.max(.3,k),shadowDx:-vx*.03,
    rimOpacity:.25+sp*.55+Math.min(.2,lift/1500),rimWidth:3+sp*5};
}

/** --- Synfig transparent PNG sequence (acting-beats compiler) ---
 * Frame index for a PNG sequence at shot-local time. startFrame is the
 * first file number (Synfig exports commonly start at 1); frames is the
 * sequence length — past the end, hold the last frame unless loop.
 * startFrom (seconds) lets a listener-reaction shot split continue the
 * sequence clock instead of restarting it. */
export function pngSequenceFrame(
  local: number,
  seq: {fps?: number; frames?: number; startFrame?: number; loop?: boolean},
  renderFps = 24,
  startFrom = 0,
): number {
  const fps = seq.fps ?? renderFps;
  const start = seq.startFrame ?? 1;
  let idx = Math.floor(Math.max(0, local + startFrom) * fps);
  if (seq.frames && seq.frames > 0) {
    idx = seq.loop ? idx % seq.frames : Math.min(idx, seq.frames - 1);
  }
  return start + idx;
}

/** Expand a sequence pattern: 'clips/x/frame-{frame}.png' (zero-padded
 * to 4) or printf style 'clips/x/frame-%04d.png' / '%d'. */
export function formatFramePattern(pattern: string, frame: number): string {
  if (pattern.includes('{frame}')) {
    return pattern.replace('{frame}', String(frame).padStart(4, '0'));
  }
  return pattern.replace(/%0(\d+)d|%d/, (_m, w) =>
    w ? String(frame).padStart(parseInt(w, 10), '0') : String(frame));
}
