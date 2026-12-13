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
