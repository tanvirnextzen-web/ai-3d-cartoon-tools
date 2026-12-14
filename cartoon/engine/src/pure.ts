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
