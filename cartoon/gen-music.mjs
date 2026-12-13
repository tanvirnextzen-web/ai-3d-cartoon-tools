// Synthesize gentle background music + night ambience as WAV files.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import timeline from './src/timeline.json' with {type: 'json'};

const here = path.dirname(fileURLToPath(import.meta.url));
const SR = 44100;
const DUR = timeline.totalDuration;
const N = Math.floor(SR * DUR);

function writeWav(file, left, right) {
  const buf = Buffer.alloc(44 + N * 4);
  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + N * 4, 4);
  buf.write('WAVEfmt ', 8);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24);
  buf.writeUInt32LE(SR * 4, 28);
  buf.writeUInt16LE(4, 32);
  buf.writeUInt16LE(16, 34);
  buf.write('data', 36);
  buf.writeUInt32LE(N * 4, 40);
  for (let i = 0; i < N; i++) {
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(left[i] * 32767))), 44 + i * 4);
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(right[i] * 32767))), 46 + i * 4);
  }
  fs.writeFileSync(file, buf);
  console.log('wrote', file);
}

// --- Music: soft pad chords Am - F - C - G with sparse pentatonic plucks ---
const chords = [
  [220.0, 261.63, 329.63], // Am
  [174.61, 220.0, 261.63], // F
  [196.0, 261.63, 329.63], // C/G voicing
  [196.0, 246.94, 293.66], // G
];
const CHORD_LEN = 4.87;
const ml = new Float32Array(N);
const mr = new Float32Array(N);
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const fade = Math.min(1, t / 2.5) * Math.min(1, (DUR - t) / 3);
  let v = 0;
  for (let c = 0; c < 2; c++) {
    const idx = Math.floor(t / CHORD_LEN) + c;
    const local = t - Math.floor(t / CHORD_LEN) * CHORD_LEN;
    const w = c === 0 ? Math.min(1, local / 1.6) : Math.max(0, 1 - local / 1.6);
    if (w <= 0) continue;
    const chord = chords[((idx % 4) + 4) % 4];
    for (const f of chord) {
      v += w * (Math.sin(2 * Math.PI * f * t) * 0.5 + Math.sin(2 * Math.PI * f * 2 * t) * 0.14);
    }
  }
  ml[i] = v * 0.055 * fade;
  mr[i] = v * 0.055 * fade;
}
// pluck melody (A minor pentatonic), gentle deterministic pattern
const notes = [440, 523.25, 587.33, 659.25, 783.99, 659.25, 587.33, 523.25];
let seed = 12345;
const rnd = () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 2147483647;
};
for (let t0 = 3.2; t0 < DUR - 3; t0 += 1.55 + rnd() * 1.3) {
  const f = notes[Math.floor(rnd() * notes.length)];
  const start = Math.floor(t0 * SR);
  const len = Math.floor(SR * 1.7);
  for (let i = 0; i < len && start + i < N; i++) {
    const t = i / SR;
    const env = Math.exp(-t * 2.6) * Math.min(1, t / 0.012);
    const v = (Math.sin(2 * Math.PI * f * t) + Math.sin(2 * Math.PI * f * 2 * t) * 0.32) * env * 0.075;
    ml[start + i] += v;
    mr[start + i] += v * 0.92;
  }
}
writeWav(path.join(here, 'audio/music.wav'), ml, mr);

// --- Ambience: river (filtered noise) + crickets rising with night ---
const al = new Float32Array(N);
const ar = new Float32Array(N);
let lp1 = 0;
let lp2 = 0;
let s2 = 987654;
const rnd2 = () => {
  s2 = (s2 * 16807) % 2147483647;
  return s2 / 2147483647;
};
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const w1 = rnd2() * 2 - 1;
  const w2 = rnd2() * 2 - 1;
  lp1 += 0.045 * (w1 - lp1);
  lp2 += 0.045 * (w2 - lp2);
  const river = 0.05 * (0.8 + 0.2 * Math.sin(t * 0.4));
  al[i] += lp1 * river * 2.4;
  ar[i] += lp2 * river * 2.4;
  // crickets: pulsed high sine, louder later
  const nightAmt = Math.min(1, Math.max(0, (t - 12) / 26));
  const pulse = Math.max(0, Math.sin(t * 2 * Math.PI * 13)) ** 3;
  const chirp = Math.sin(2 * Math.PI * 4300 * t) * pulse * 0.012 * nightAmt;
  const pulse2 = Math.max(0, Math.sin(t * 2 * Math.PI * 11 + 2)) ** 3;
  const chirp2 = Math.sin(2 * Math.PI * 4750 * t) * pulse2 * 0.009 * nightAmt;
  al[i] += chirp + chirp2 * 0.6;
  ar[i] += chirp2 + chirp * 0.6;
}
writeWav(path.join(here, 'audio/ambience.wav'), al, ar);
console.log('MUSIC_DONE');
