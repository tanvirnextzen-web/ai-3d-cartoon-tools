// Node.js pipeline: Whisper JSON -> captions.json -> Remotion render (video only).
// Final audio mux + loudness + encode is done by FFmpeg afterwards.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';

const here = path.dirname(fileURLToPath(import.meta.url));

// 1) Convert Whisper output to caption segments with word timings.
// Whisper's small model hears the Bangla correctly but writes it in
// Devanagari script, so we keep Whisper's word timings and swap in the
// known script text (standard production practice: script is known,
// ASR provides timing).
const SCRIPT_LINES = [
  'রাত তখন গভীর, স্টেশনে শেষ ট্রেনটা এসে থামল।',
  'কিন্তু ট্রেন থেকে নামল মাত্র একজন যাত্রী।',
  'যার কোনো ছায়া ছিল না।',
];
const whisper = JSON.parse(
  fs.readFileSync(path.join(here, 'assets/gemini-tts-bangla-test.json'), 'utf8'),
);
const captions = whisper.segments.map((s, i) => {
  const scriptWords = (SCRIPT_LINES[i] || '').split(' ');
  const words = (s.words || []).map((w, j) => ({
    // last whisper token may cover two script words (e.g. "ছিল না")
    word:
      j === (s.words || []).length - 1 && scriptWords.length > (s.words || []).length
        ? scriptWords.slice(j).join(' ')
        : scriptWords[j] || w.word.trim(),
    start: w.start,
    end: w.end,
  }));
  return {text: SCRIPT_LINES[i] || s.text.trim(), start: s.start, end: s.end, words};
});
fs.writeFileSync(
  path.join(here, 'src/captions.json'),
  JSON.stringify(captions, null, 2),
);
console.log(`Captions: ${captions.length} segments`);
captions.forEach((c) => console.log(`  [${c.start.toFixed(1)}-${c.end.toFixed(1)}] ${c.text}`));

// 2) Bundle the Remotion project
console.log('Bundling...');
const serveUrl = await bundle({
  entryPoint: path.join(here, 'src/index.ts'),
  publicDir: path.join(here, 'public'),
  webpackOverride: (config) => config,
});

// 3) Render video only (audio added later with FFmpeg)
const composition = await selectComposition({serveUrl, id: 'Sample2'});
console.log(
  `Rendering ${composition.width}x${composition.height}, ${composition.durationInFrames} frames @ ${composition.fps}fps`,
);
let lastPct = -1;
await renderMedia({
  composition,
  serveUrl,
  codec: 'h264',
  muted: true,
  concurrency: 2,
  outputLocation: path.join(here, 'sample2-video-only.mp4'),
  chromiumOptions: {gl: 'angle', enableMultiProcessOnLinux: true},
  browserExecutable: '/home/hatch/workspace/video-tools/chrome-webgl.sh',
  onProgress: ({progress}) => {
    const pct = Math.floor(progress * 100);
    if (pct !== lastPct && pct % 5 === 0) {
      lastPct = pct;
      console.log(`  render ${pct}%`);
    }
  },
});
console.log('RENDER_DONE');
