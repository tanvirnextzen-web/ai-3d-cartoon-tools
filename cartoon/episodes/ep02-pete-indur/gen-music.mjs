// Synthesized cheerful music + pond ambience + cartoon SFX for Ep1.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import timeline from './src/timeline.json' with {type: 'json'};

const here = path.dirname(fileURLToPath(import.meta.url));
const SR = 44100, DUR = timeline.totalDuration, N = Math.floor(SR * DUR);
const E = timeline.events, L = timeline.lines;

function writeWav(file, Lch, Rch) {
  const buf = Buffer.alloc(44 + N * 4);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8);
  buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32);
  buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
  for (let i = 0; i < N; i++) {
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(Lch[i] * 32767))), 44 + i * 4);
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(Rch[i] * 32767))), 46 + i * 4);
  }
  fs.writeFileSync(file, buf);
  console.log('wrote', path.basename(file));
}
let seed = 424242;
const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const add = (Lch, Rch, t0, dur, fn, pan = 0) => {
  const start = Math.floor(t0 * SR), len = Math.floor(dur * SR);
  for (let i = 0; i < len && start + i < N; i++) {
    if (start + i < 0) continue;
    const v = fn(i / SR);
    Lch[start + i] += v * (1 - Math.max(0, pan) * 0.5);
    Rch[start + i] += v * (1 - Math.max(0, -pan) * 0.5);
  }
};
const tone = (f, amp = 0.1, decay = 4) => (tt) =>
  (Math.sin(2 * Math.PI * f * tt) + 0.32 * Math.sin(2 * Math.PI * f * 2 * tt)) * Math.exp(-tt * decay) * amp;

// --- music: bouncy pluck melody (C major pentatonic) + warm pad, ducked under dialogue by low level ---
const ml = new Float32Array(N), mr = new Float32Array(N);
const chords = [[261.63, 329.63, 392], [293.66, 369.99, 440], [220, 261.63, 329.63], [174.61, 220, 349.23]];
const CH = 2.2;
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const fade = Math.min(1, t / 0.8) * Math.min(1, (DUR - t) / 1.4);
  let v = 0;
  for (let c = 0; c < 2; c++) {
    const idx = Math.floor(t / CH) + c, local = t - Math.floor(t / CH) * CH;
    const w = c === 0 ? Math.min(1, local / 0.8) : Math.max(0, 1 - local / 0.8);
    if (w <= 0) continue;
    for (const f of chords[((idx % 4) + 4) % 4])
      v += w * (Math.sin(2 * Math.PI * f * t) * 0.5 + Math.sin(2 * Math.PI * f * 2 * t) * 0.12);
  }
  ml[i] = mr[i] = v * 0.038 * fade;
}
const melody = [659.25, 783.99, 880, 783.99, 659.25, 587.33, 659.25, 523.25,
  587.33, 659.25, 783.99, 1046.5, 880, 783.99, 659.25, 587.33];
let ni = 0;
for (let t0 = 0.35; t0 < E.outroStart - 0.3; t0 += 0.55) {
  const f = melody[ni++ % melody.length];
  add(ml, mr, t0, 0.9, tone(f, 0.075, 5.2), (ni % 2 ? 0.35 : -0.35));
  if (ni % 2 === 0) add(ml, mr, t0, 0.5, tone(f / 2, 0.05, 6), 0); // soft bass bounce
}
// outro sting: rising arpeggio + final chord
[523.25, 659.25, 783.99, 1046.5].forEach((f, i) =>
  add(ml, mr, E.outroStart + 0.35 + i * 0.22, 1.4, tone(f, 0.13, 3.2), (i - 1.5) * 0.3));
[523.25, 659.25, 783.99, 1046.5].forEach((f) =>
  add(ml, mr, E.titleIn + 0.15, 3.4, tone(f, 0.085, 1.15), 0));
writeWav(path.join(here, 'audio/music.wav'), ml, mr);

// --- ambience: breeze + birds + gentle pond lapping + crickets at outro ---
const al = new Float32Array(N), ar = new Float32Array(N);
let lp = 0, lp2 = 0, lp3 = 0;
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const n = rnd() * 2 - 1;
  lp += (n - lp) * 0.014; lp2 += (lp - lp2) * 0.014;
  lp3 += (n - lp3) * 0.24;
  const breeze = lp2 * 0.42 * (0.6 + 0.4 * Math.sin(t * 0.6));
  const lap = lp3 * 0.028 * (0.5 + 0.5 * Math.sin(t * 1.15 + Math.sin(t * 0.37) * 2));
  const cricket = Math.sin(2 * Math.PI * 4200 * t) * 0.011 *
    Math.max(0, Math.sin(t * 13)) * Math.max(0, Math.min(1, (t - E.outroStart) / 1.5));
  al[i] = breeze + lap + cricket; ar[i] = breeze * 0.92 + lap * 0.9 + cricket * 0.8;
}
const chirp = (t0, f0, amp = 0.04) => {
  for (let k = 0; k < 3; k++)
    add(al, ar, t0 + k * 0.21, 0.15, (tt) =>
      Math.sin(2 * Math.PI * f0 * (1 + 0.35 * Math.sin(tt * 55)) * tt) *
      Math.sin(Math.PI * tt / 0.15) * amp, (rnd() - 0.5) * 1.2);
};
for (let t0 = 0.8; t0 < E.outroStart; t0 += 3.4 + rnd() * 3.2) chirp(t0, 2400 + rnd() * 900);
writeWav(path.join(here, 'audio/ambience.wav'), al, ar);

// --- SFX ---
const sl = new Float32Array(N), sr2 = new Float32Array(N);
const splash = (t0, amp = 0.5, pan = 0) => {
  let f1 = 0, f2 = 0;
  add(sl, sr2, t0, 0.95, (tt) => {
    const n = rnd() * 2 - 1;
    f1 += (n - f1) * 0.32; f2 += (f1 - f2) * 0.32;
    const env = Math.min(1, tt / 0.05) * Math.exp(-tt * 4.6);
    const blub = Math.sin(2 * Math.PI * (420 * Math.exp(-tt * 7) + 140) * tt) * Math.exp(-tt * 9) * 0.55;
    return (f2 * 1.5 + blub) * env * amp;
  }, pan);
  // droplet plinks
  for (let k = 0; k < 7; k++)
    add(sl, sr2, t0 + 0.14 + rnd() * 0.45, 0.22, tone(1500 + rnd() * 1600, 0.045, 16), pan + (rnd() - 0.5));
};
const boing = (t0, amp = 0.32, f0 = 300) =>
  add(sl, sr2, t0, 0.55, (tt) =>
    Math.sin(2 * Math.PI * f0 * (1 + 1.5 * Math.exp(-tt * 10)) * tt + Math.sin(tt * 42) * 1.6) *
    Math.exp(-tt * 7.5) * amp);
const pop = (t0, amp = 0.4, f0 = 640) =>
  add(sl, sr2, t0, 0.4, (tt) =>
    Math.sin(2 * Math.PI * (f0 * Math.exp(-tt * 9) + 170) * tt) * Math.exp(-tt * 12) * amp);
const whoosh = (t0, amp = 0.16) => {
  let f1 = 0;
  add(sl, sr2, t0, 0.7, (tt) => {
    const n = rnd() * 2 - 1; f1 += (n - f1) * 0.12;
    return f1 * Math.sin(Math.PI * Math.min(1, tt / 0.7)) * amp * 2.4;
  });
};
const sparkle = (t0) => [1568, 2093, 2637, 3136].forEach((f, i) =>
  add(sl, sr2, t0 + i * 0.11, 0.55, tone(f, 0.06, 7), (i - 1.5) * 0.4));

const rumble = (t0, amp = 0.5) => {
  add(sl, sr2, t0, 1.0, (tt) => {
    const f = 62 + 38 * Math.sin(tt * 22) + 18 * Math.sin(tt * 47);
    const env = Math.min(1, tt / 0.09) * Math.exp(-tt * 2.6);
    return (Math.sin(2 * Math.PI * f * tt) + 0.5 * Math.sin(2 * Math.PI * f * 1.5 * tt + 1.3)) * env * amp;
  });
  for (let k = 0; k < 5; k++)
    add(sl, sr2, t0 + 0.08 + k * 0.17, 0.16, tone(150 + k * 36, 0.16, 14));
};
const footsteps = (t0, dur, rate = 0.24, amp = 0.07) => {
  for (let tt = 0; tt < dur; tt += rate)
    add(sl, sr2, t0 + tt, 0.09, (x) => Math.sin(2 * Math.PI * (95 - x * 260) * x) * Math.exp(-x * 34) * amp);
};
rumble(E.hookRumble, 0.55);
pop(E.hookRumble + 0.75, 0.3, 720);
whoosh(E.flashback - 0.25, 0.2);
footsteps(E.circleStart, 1.6, 0.21, 0.055);
boing(L[2].start + 0.1, 0.26, 380);
footsteps(E.trapStart, 0.95, 0.19, 0.06);
pop(E.trapStart + 1.02, 0.3, 560);
footsteps(E.trapStart + 1.15, 0.95, 0.19, 0.06);
pop(E.baitPlaced, 0.36, 480);
footsteps(E.baitPlaced + 0.35, 1.0, 0.19, 0.055);
rumble(E.rumble2, 0.6);
boing(E.rumble2 + 0.08, 0.34, 330);
splash(E.splash, 0.62, 0.3);
pop(L[9].start + 0.2, 0.34, 580);
footsteps(E.maEnter, 1.8, 0.3, 0.06);
sparkle(L[7].start + 0.15);
rumble(E.puchuRumble, 0.62);
sparkle(E.moral + 0.1);
boing(E.outroStart + 0.55, 0.36, 320);
pop(E.titleIn + 0.1, 0.42, 660);
sparkle(E.titleIn + 0.3);
writeWav(path.join(here, 'audio/sfx.wav'), sl, sr2);
console.log('MUSIC_DONE');
