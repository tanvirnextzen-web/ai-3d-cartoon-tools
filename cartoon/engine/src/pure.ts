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
  let t = local;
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
    const jp = jumpPhysics(p, 135);
    x = a.x + (x1 - a.x) * ease(p);
    y += jp.offsetY; sx *= jp.scaleX; sy *= jp.scaleY;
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
    const fp = ease(Math.min(1, p * 1.6));
    rot = fp * -72; y += fp * 40; x += fp * 60;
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
