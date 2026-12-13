// Synthesize gentle music + evening ambience (birds/breeze) + jump pop SFX.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import timeline from './src/timeline.json' with {type: 'json'};

const here = path.dirname(fileURLToPath(import.meta.url));
const SR = 44100, DUR = timeline.totalDuration, N = Math.floor(SR * DUR);

function writeWav(file, L, R) {
  const buf = Buffer.alloc(44 + N * 4);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8);
  buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32);
  buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
  for (let i = 0; i < N; i++) {
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(L[i] * 32767))), 44 + i * 4);
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(R[i] * 32767))), 46 + i * 4);
  }
  fs.writeFileSync(file, buf);
  console.log('wrote', path.basename(file));
}

let seed = 987654;
const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

// --- music: warm pad C - G - Am - F + soft pluck melody ---
const chords = [[261.63, 329.63, 392], [246.94, 293.66, 392], [220, 261.63, 329.63], [174.61, 220, 349.23]];
const CH = 2.6, ml = new Float32Array(N), mr = new Float32Array(N);
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const fade = Math.min(1, t / 1.2) * Math.min(1, (DUR - t) / 1.6);
  let v = 0;
  for (let c = 0; c < 2; c++) {
    const idx = Math.floor(t / CH) + c, local = t - Math.floor(t / CH) * CH;
    const w = c === 0 ? Math.min(1, local / 0.9) : Math.max(0, 1 - local / 0.9);
    if (w <= 0) continue;
    for (const f of chords[((idx % 4) + 4) % 4])
      v += w * (Math.sin(2 * Math.PI * f * t) * 0.5 + Math.sin(2 * Math.PI * f * 2 * t) * 0.13);
  }
  ml[i] = mr[i] = v * 0.05 * fade;
}
const notes = [523.25, 587.33, 659.25, 783.99, 880, 783.99, 659.25, 587.33];
let ni = 0;
for (let t0 = 0.7; t0 < DUR - 0.8; t0 += 0.65) {
  const f = notes[ni++ % notes.length] * (ni % 8 === 5 ? 1.0 : 1);
  const start = Math.floor(t0 * SR), len = Math.floor(SR * 1.1);
  for (let i = 0; i < len && start + i < N; i++) {
    const tt = i / SR, env = Math.exp(-tt * 4.2) * 0.11;
    const v = (Math.sin(2 * Math.PI * f * tt) + 0.35 * Math.sin(2 * Math.PI * f * 2 * tt)) * env;
    ml[start + i] += v * 0.9; mr[start + i] += v;
  }
}
writeWav(path.join(here, 'audio/music.wav'), ml, mr);

// --- ambience: breeze (filtered noise) + bird chirps + crickets fading in ---
const al = new Float32Array(N), ar = new Float32Array(N);
let lp = 0, lp2 = 0;
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const n = rnd() * 2 - 1;
  lp += (n - lp) * 0.012; lp2 += (lp - lp2) * 0.012;
  const breeze = lp2 * 0.5 * (0.6 + 0.4 * Math.sin(t * 0.7));
  const cricket = Math.sin(2 * Math.PI * 4200 * t) * 0.012 * Math.max(0, Math.sin(t * 13)) * Math.min(1, t / 6);
  al[i] = breeze + cricket; ar[i] = breeze * 0.92 + cricket * 0.8;
}
for (const [t0, f0] of [[0.5, 2600], [1.7, 3100], [3.1, 2400], [8.9, 2900], [9.6, 2600]]) {
  for (let k = 0; k < 3; k++) {
    const start = Math.floor((t0 + k * 0.22) * SR), len = Math.floor(SR * 0.14);
    for (let i = 0; i < len && start + i < N; i++) {
      const tt = i / SR, f = f0 * (1 + 0.35 * Math.sin(tt * 55));
      const v = Math.sin(2 * Math.PI * f * tt) * Math.sin(Math.PI * tt / 0.14) * 0.045;
      al[start + i] += v; ar[start + i] += v * 0.85;
    }
  }
}
writeWav(path.join(here, 'audio/ambience.wav'), al, ar);

// --- SFX: soft pop + whoosh at cat jump, tiny sparkle at firefly appear ---
const sl = new Float32Array(N), sr2 = new Float32Array(N);
const J = timeline.jumpAt;
for (let i = 0; i < SR * 0.5; i++) {
  const tt = i / SR, idx = Math.floor(J * SR) + i;
  if (idx >= N) break;
  const f = 620 * Math.exp(-tt * 9) + 180;
  const pop = Math.sin(2 * Math.PI * f * tt) * Math.exp(-tt * 11) * 0.5;
  const whoosh = (rnd() * 2 - 1) * Math.sin(Math.PI * Math.min(1, tt / 0.45)) * 0.06;
  sl[idx] += pop + whoosh; sr2[idx] += pop + whoosh;
}
for (const [dt, f] of [[0, 1568], [0.13, 2093], [0.26, 2637]]) {
  const start = Math.floor((2.35 + dt) * SR);
  for (let i = 0; i < SR * 0.5 && start + i < N; i++) {
    const tt = i / SR;
    const v = Math.sin(2 * Math.PI * f * tt) * Math.exp(-tt * 7) * 0.07;
    sl[start + i] += v; sr2[start + i] += v;
  }
}
writeWav(path.join(here, 'audio/sfx.wav'), sl, sr2);
console.log('MUSIC_DONE');
