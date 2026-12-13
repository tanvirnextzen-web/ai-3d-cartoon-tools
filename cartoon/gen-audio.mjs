// Generate dialogue audio per line (Bangla TTS, two character voices),
// measure durations + mouth-flap envelopes, build the animation timeline.
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const script = JSON.parse(fs.readFileSync(path.join(here, 'script.json'), 'utf8'));

const VOICES = {
  rafi: {id: 'avocado_v2:vdc_16748', speed: 102}, // youthful
  minu: {id: 'avocado_v2:lumi', speed: 108}, // bubbly, cute
};

const FPS = 30;
const LEAD_IN = 2.4; // title card before first line
const GAP = 0.5; // pause between lines
const TAIL = 3.4; // end card after last line

const lines = [];
let cursor = LEAD_IN;

for (let i = 0; i < script.lines.length; i++) {
  const line = script.lines[i];
  const out = path.join(here, 'audio', `line-${String(i + 1).padStart(2, '0')}.mp3`);
  if (!fs.existsSync(out)) {
    const v = VOICES[line.speaker];
    console.log(`TTS line ${i + 1} (${line.speaker}): ${line.text}`);
    execFileSync(
      '/opt/hatch/bin/tts',
      [
        'speak',
        '--voice', v.id,
        '--language', 'bn',
        '--speed', String(v.speed),
        '--output', out,
        '--text-stdin',
      ],
      {input: line.text, stdio: ['pipe', 'inherit', 'inherit']},
    );
  }
  const dur = parseFloat(
    execFileSync('ffprobe', [
      '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out,
    ]).toString().trim(),
  );
  // amplitude envelope per video frame for mouth sync
  const raw = execFileSync('ffmpeg', [
    '-v', 'error', '-i', out, '-ac', '1', '-ar', '16000', '-f', 's16le', '-',
  ], {maxBuffer: 64 * 1024 * 1024});
  const samplesPerFrame = Math.floor(16000 / FPS);
  const envelope = [];
  for (let f = 0; f * samplesPerFrame * 2 < raw.length; f++) {
    let sum = 0;
    let n = 0;
    for (let s = 0; s < samplesPerFrame; s++) {
      const idx = (f * samplesPerFrame + s) * 2;
      if (idx + 1 >= raw.length) break;
      const v = raw.readInt16LE(idx) / 32768;
      sum += v * v;
      n++;
    }
    envelope.push(Math.min(1, Math.sqrt(sum / Math.max(1, n)) * 3.2));
  }
  lines.push({
    ...line,
    file: path.basename(out),
    start: cursor,
    duration: dur,
    end: cursor + dur,
    envelope,
  });
  console.log(`  ${dur.toFixed(2)}s @ ${cursor.toFixed(2)}s`);
  cursor += dur + GAP;
}

const total = cursor - GAP + TAIL;
const timeline = {
  title: script.title,
  moral: script.moral,
  fps: FPS,
  leadIn: LEAD_IN,
  tailStart: total - TAIL,
  totalDuration: total,
  totalFrames: Math.ceil(total * FPS),
  lines,
};
fs.writeFileSync(path.join(here, 'src/timeline.json'), JSON.stringify(timeline));
console.log(`TOTAL ${total.toFixed(1)}s, ${timeline.totalFrames} frames`);
console.log('TIMELINE_DONE');
