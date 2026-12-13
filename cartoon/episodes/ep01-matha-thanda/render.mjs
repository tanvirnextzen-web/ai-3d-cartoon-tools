import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import timeline from './src/timeline.json' with {type: 'json'};

const here = path.dirname(fileURLToPath(import.meta.url));
const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts')});
const composition = await selectComposition({serveUrl, id: "CartoonTV"});
const browserExecutable = '/home/hatch/workspace/video-tools/chrome-webgl.sh';
const chromiumOptions = {gl: 'angle', enableMultiProcessOnLinux: true};

if (process.argv[2] === 'stills') {
  const E = timeline.events;
  const times = [1.6, E.flashback + 2.2, E.dunkSplash + 0.12, E.emerge + 1.3, timeline.lines[9].start + 2.2, E.moral + 0.8, E.outroStart + 2.9];
  for (const t of times) {
    const frame = Math.min(timeline.totalFrames - 1, Math.round(t * timeline.fps));
    await renderStill({
      composition,
      serveUrl,
      frame,
      output: path.join(here, `still-${String(t).replace('.', '_')}s.png`),
      browserExecutable,
      chromiumOptions,
    });
    console.log('still', t);
  }
  console.log('STILLS_DONE');
} else {
  let lastPct = -1;
  await renderMedia({
    composition,
    serveUrl,
    codec: 'h264',
    muted: true,
    concurrency: 2,
    outputLocation: path.join(here, 'video-only.mp4'),
    browserExecutable,
    chromiumOptions,
    onProgress: ({progress}) => {
      const pct = Math.floor(progress * 100);
      if (pct !== lastPct && pct % 5 === 0) {
        lastPct = pct;
        console.log(`  render ${pct}%`);
      }
    },
  });
  console.log('RENDER_DONE');
}
