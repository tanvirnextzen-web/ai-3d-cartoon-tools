// Dialogue TTS per line + amplitude envelope + beat timeline for Ep1.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const script = JSON.parse(fs.readFileSync(path.join(here, 'script.json'), 'utf8'));
const VOICES = {
  arif: {id: 'avocado_v2:vdc_16748', speed: 102},
  puchu: {id: 'avocado_v2:lumi', speed: 108},
  mini: {id: 'avocado_v2:vdc_11859', speed: 112}, // Giddy Confetti, high/bright
};
const FPS = 30;
fs.mkdirSync(path.join(here, 'audio'), {recursive: true});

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
  console.log(i + 1, line.speaker, dur.toFixed(2) + 's');
}

let cursor = 0.55;
const lines = [];
let outroStart = 0;
for (const l of raw) {
  if (l.outro) {
    outroStart = cursor + 1.7; // moral hold before outro
    cursor = outroStart + 2.3; // catchphrase lands as title bounces in
  }
  lines.push({...l, start: cursor, end: cursor + l.duration});
  cursor += l.duration + (l.gapAfter ?? 0.45);
}
const total = outroStart + 5.4;
const L = (i) => lines[i];
const events = {
  hookSplash: 0.3,
  flashback: L(0).end + 0.35,
  runStart: L(5).start - 0.15,
  dunkStart: L(7).start - 1.45,
  dunkSplash: L(7).start - 1.05,
  emerge: L(7).start - 0.25,
  arifEnter: L(8).end + 0.1,
  fishJump: L(11).start + 0.55,
  kiteFly: L(11).start + 0.9,
  moral: L(12).end + 0.25,
  outroStart,
  titleIn: outroStart + 1.15,
};
const timeline = {
  title: script.title, fps: FPS, totalDuration: total,
  totalFrames: Math.ceil(total * FPS), events, lines,
};
fs.writeFileSync(path.join(here, 'src/timeline.json'), JSON.stringify(timeline));
console.log('events', JSON.stringify(events, null, 1));
console.log(`total ${total.toFixed(2)}s frames ${timeline.totalFrames}`);
console.log('TIMELINE_DONE');
