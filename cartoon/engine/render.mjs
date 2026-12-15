// Shared cartoon engine renderer (ROADMAP Phase 2 / 5.1 / 5.3).
//
// Usage:
//   node render.mjs [episode] [--mode video|preview|stills]
//                   [--scale 0.5] [--from SEC] [--seconds SEC]
//                   [--stills name:sec,name:sec] [--out PATH]
//                   [--concurrency N] [--crf 20]
//
// Examples:
//   node render.mjs yt02                                  # full render
//   node render.mjs yt02 --mode preview --seconds 12 --scale 0.5
//   node render.mjs yt02 --mode stills --stills hook:3.2,chadokan:54,punch:97
//
// Episode data: episodes/<episode>/shot-list.json + envelopes.json.
// Assets: public/ (symlinks into ../assets-library + bundled font).
// Telemetry opt-out (Tanvir 2026-12-13: deny microsoft.com telemetry cards)
Object.assign(process.env, {ORT_DISABLE_TELEMETRY:'1', DOTNET_CLI_TELEMETRY_OPTOUT:'1', POWERSHELL_TELEMETRY_OPTOUT:'1', POWERSHELL_UPDATECHECK:'Off', AZURE_CORE_COLLECT_TELEMETRY:'0', VSCODE_TELEMETRY_DISABLED:'1', DO_NOT_TRACK:'1', REMOTION_TELEMETRY_DISABLED:'1', HYPERFRAMES_TELEMETRY_DISABLED:'1'});
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] !== undefined ? args[i + 1] : dflt;
};
const episode = args.find((a) => !a.startsWith('--') && args[args.indexOf(a) - 1]?.startsWith('--') !== true) || 'yt02';
const mode = opt('mode', 'video');
const scale = parseFloat(opt('scale', mode === 'preview' ? '0.5' : '1'));
const fromSec = parseFloat(opt('from', '0'));
const seconds = parseFloat(opt('seconds', mode === 'preview' ? '12' : '0'));
const crf = parseInt(opt('crf', '20'), 10);
// 50% of cores (ROADMAP 5.1); override with --concurrency.
const concurrency = parseInt(opt('concurrency', String(Math.max(1, Math.floor(os.cpus().length / 2)))), 10);

const epDir = path.join(here, 'episodes', episode);
const shotData = JSON.parse(fs.readFileSync(path.join(epDir, 'shot-list.json'), 'utf8'));
const envelopes = JSON.parse(fs.readFileSync(path.join(epDir, 'envelopes.json'), 'utf8'));
const inputProps = {shotData, envelopes};

const serveUrl = await bundle({
  entryPoint: path.join(here, 'src/index.ts'),
  publicDir: path.join(here, 'public'),
  webpackOverride: (c) => c,
});
const composition = await selectComposition({serveUrl, id: 'Episode', inputProps});
const {fps, width, height, durationInFrames} = composition;
console.log(
  `episode=${episode} mode=${mode} ${width}x${height}@${fps}fps frames=${durationInFrames} ` +
    `(${(durationInFrames / fps).toFixed(2)}s) scale=${scale} concurrency=${concurrency}/${os.cpus().length}cpus crf=${crf}`,
);

const chromiumOptions = {gl: 'angle', enableMultiProcessOnLinux: true};
const browserExecutable =
  process.env.CHROME_EXECUTABLE || '/home/hatch/workspace/video-tools/chrome-webgl.sh';

if (mode === 'stills') {
  const spec = opt('stills', 'hook:3.2,chadokan:54,punch:97');
  const outDir = opt('out', path.join(here, 'preview'));
  fs.mkdirSync(outDir, {recursive: true});
  for (const part of spec.split(',')) {
    const [name, sec] = part.split(':');
    const frame = Math.min(durationInFrames - 1, Math.floor(parseFloat(sec) * fps));
    const output = path.join(outDir, `still-${name}.png`);
    await renderStill({composition, serveUrl, inputProps, output, frame, scale, chromiumOptions, browserExecutable});
    console.log(`still ${name} @${sec}s frame=${frame} -> ${output}`);
  }
} else {
  const isPreview = mode === 'preview';
  const outputLocation = opt(
    'out',
    path.join(here, isPreview ? 'preview' : '.', `${episode}${isPreview ? '-preview' : ''}.mp4`),
  );
  fs.mkdirSync(path.dirname(outputLocation), {recursive: true});
  const frameRange =
    seconds > 0
      ? [
          Math.floor(fromSec * fps),
          Math.min(durationInFrames - 1, Math.ceil((fromSec + seconds) * fps) - 1),
        ]
      : null;
  let last = -1;
  const t0 = Date.now();
  await renderMedia({
    composition,
    serveUrl,
    inputProps,
    codec: 'h264',
    crf,
    muted: true, // dialogue/BGM/SFX are mixed afterwards (mix-audio step)
    concurrency,
    scale,
    frameRange,
    outputLocation,
    chromiumOptions,
    browserExecutable,
    // Note: hardwareAcceleration is incompatible with crf in Remotion
    // (it logs "disabled"); crf 20 quality control wins. Revisit if a
    // GPU encoder path appears (InstaBox has no GPU either).
    onProgress: ({progress}) => {
      const pct = Math.floor(progress * 100);
      if (pct !== last && pct % 10 === 0) {
        last = pct;
        console.log(`render ${pct}% (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
      }
    },
  });
  console.log(`RENDER_DONE ${outputLocation} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
