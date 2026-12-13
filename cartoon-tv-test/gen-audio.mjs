// Dialogue TTS per line + amplitude envelope for lip-sync + timeline (~10s total).
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const script = JSON.parse(fs.readFileSync(path.join(here, 'script.json'), 'utf8'));
const VOICES = {
  boy: {id: 'avocado_v2:vdc_16748', speed: 102},
  cat: {id: 'avocado_v2:lumi', speed: 108},
};
const FPS = 30, TARGET = 10.0, GAP = 0.45, TAIL = 1.7;

const raw = [];
for (let i = 0; i < script.lines.length; i++) {
  const line = script.lines[i];
  const out = path.join(here, 'audio', `line-${String(i + 1).padStart(2, '0')}.mp3`);
  if (!fs.existsSync(out)) {
    const v = VOICES[line.speaker];
    console.log(`TTS ${line.speaker}: ${line.text}`);
    execFileSync('/opt/hatch/bin/tts',
      ['speak', '--voice', v.id, '--language', 'bn', '--speed', String(v.speed),
       '--output', out, '--text-stdin'],
      {input: line.text, stdio: ['pipe', 'inherit', 'inherit']});
  }
  const dur = parseFloat(execFileSync('ffprobe',
    ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out]).toString().trim());
  const pcm = execFileSync('ffmpeg',
    ['-v', 'error', '-i', out, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
    {maxBuffer: 64 * 1024 * 1024});
  const spf = Math.floor(16000 / FPS), envelope = [];
  for (let f = 0; f * spf * 2 < pcm.length; f++) {
    let sum = 0, n = 0;
    for (let s = 0; s < spf; s++) {
      const idx = (f * spf + s) * 2;
      if (idx + 1 >= pcm.length) break;
      const v = pcm.readInt16LE(idx) / 32768;
      sum += v * v; n++;
    }
    envelope.push(Math.min(1, Math.sqrt(sum / Math.max(1, n)) * 3.4));
  }
  raw.push({...line, file: path.basename(out), duration: dur, envelope});
  console.log(line.speaker, dur.toFixed(2) + 's');
}

const speech = raw.reduce((a, l) => a + l.duration, 0) + GAP * (raw.length - 1);
const leadIn = Math.max(2.6, TARGET - TAIL - speech);
let cursor = leadIn;
const lines = raw.map((l) => {
  const o = {...l, start: cursor, end: cursor + l.duration};
  cursor += l.duration + GAP;
  return o;
});
const total = cursor - GAP + TAIL;
const timeline = {
  title: script.title, fps: FPS, leadIn, tailStart: total - TAIL,
  totalDuration: total, totalFrames: Math.ceil(total * FPS),
  jumpAt: lines[1].start + 0.85, lines,
};
fs.writeFileSync(path.join(here, 'src/timeline.json'), JSON.stringify(timeline));
console.log(`leadIn ${leadIn.toFixed(2)} total ${total.toFixed(2)}s jumpAt ${timeline.jumpAt.toFixed(2)}`);
console.log('TIMELINE_DONE');
