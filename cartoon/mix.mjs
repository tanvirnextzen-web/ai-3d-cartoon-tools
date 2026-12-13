// Mix dialogue (at timeline offsets) + music + ambience onto rendered video.
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import timeline from './src/timeline.json' with {type: 'json'};

const here = path.dirname(fileURLToPath(import.meta.url));
const inputs = ['-i', path.join(here, 'cartoon-video-only.mp4')];
const filters = [];
const labels = [];
timeline.lines.forEach((line, i) => {
  inputs.push('-i', path.join(here, 'audio', line.file));
  const delayMs = Math.round(line.start * 1000);
  filters.push(`[${i + 1}:a]aresample=44100,adelay=${delayMs}|${delayMs}[d${i}]`);
  labels.push(`[d${i}]`);
});
const musicIdx = timeline.lines.length + 1;
const ambIdx = musicIdx + 1;
inputs.push('-i', path.join(here, 'audio/music.wav'));
inputs.push('-i', path.join(here, 'audio/ambience.wav'));
filters.push(`[${musicIdx}:a]volume=0.85[mus]`);
filters.push(`[${ambIdx}:a]volume=0.9[amb]`);
filters.push(
  `${labels.join('')}amix=inputs=${labels.length}:normalize=0[dlg]`,
);
filters.push(
  `[dlg][mus][amb]amix=inputs=3:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[aout]`,
);

execFileSync(
  'ffmpeg',
  [
    '-y', '-v', 'error',
    ...inputs,
    '-filter_complex', filters.join(';'),
    '-map', '0:v', '-map', '[aout]',
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k',
    '-t', String(timeline.totalDuration),
    path.join(here, 'rafi-ar-minu.mp4'),
  ],
  {stdio: 'inherit'},
);
console.log('MIX_DONE');
