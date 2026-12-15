#!/usr/bin/env node
// benchmark.mjs — ROADMAP 5.1: measure engine render speed, don't guess.
//
//   node tools/benchmark.mjs [--episode yt02] [--seconds 12] [--scale 0.5]
//                            [--out-dir engine/preview]
//
// Renders a preview slice through engine/render.mjs (concurrency 50% of
// cores, --gl=angle, crf 20 — see render.mjs), times wall clock including
// bundling, and writes benchmark.json + benchmark.md with:
//   - measured preview time / sec-per-frame
//   - extrapolated full-episode time at preview scale and at full res
//     (full-res = preview x 1/scale^2 pixels; rough — bundling overhead
//     is included in the measurement, so short slices overestimate)
//   - the prior v3 figure for comparison, labelled as prior/unverified:
//     51 min for the full 106s yt02 at 30fps (prior report, pre-engine).
// Never renders a full episode.

// Telemetry opt-out (Tanvir 2026-12-13: deny microsoft.com telemetry cards)
Object.assign(process.env, {ORT_DISABLE_TELEMETRY:'1', DOTNET_CLI_TELEMETRY_OPTOUT:'1', POWERSHELL_TELEMETRY_OPTOUT:'1', POWERSHELL_UPDATECHECK:'Off', AZURE_CORE_COLLECT_TELEMETRY:'0', VSCODE_TELEMETRY_DISABLED:'1', DO_NOT_TRACK:'1', REMOTION_TELEMETRY_DISABLED:'1', HYPERFRAMES_TELEMETRY_DISABLED:'1'});

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const TOOLS = path.dirname(fileURLToPath(import.meta.url));
const ENGINE = path.join(path.dirname(TOOLS), 'engine');
const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] !== undefined ? args[i + 1] : dflt;
};
// positional episode also accepted (make-episode --benchmark yt02)
const episode = opt('episode',
  args.find((a, i) => !a.startsWith('--') && !(args[i - 1] || '').startsWith('--')) || 'yt02');
const seconds = parseFloat(opt('seconds', '12'));
const scale = parseFloat(opt('scale', '0.5'));
const outDir = opt('out-dir', path.join(ENGINE, 'preview'));
fs.mkdirSync(outDir, {recursive: true});
const outMp4 = path.join(outDir, `benchmark-${episode}-preview.mp4`);

const shot = JSON.parse(fs.readFileSync(
  path.join(ENGINE, 'episodes', episode, 'shot-list.json'), 'utf8'));
const fps = shot.fps || 24;
const totalDur = shot.totalDur;
const sliceFrames = Math.round(seconds * fps);
const totalFrames = Math.round(totalDur * fps);

console.log(`benchmark ${episode}: ${seconds}s @ scale ${scale}, ${fps}fps ` +
  `(${sliceFrames} of ${totalFrames} frames), ${os.cpus().length} cpus`);
const t0 = Date.now();
const r = spawnSync('node',
  [path.join(ENGINE, 'render.mjs'), episode, '--mode', 'preview',
   '--seconds', String(seconds), '--scale', String(scale), '--out', outMp4],
  {encoding: 'utf8', env: process.env, maxBuffer: 64 * 1024 * 1024});
const wallSec = (Date.now() - t0) / 1000;
process.stdout.write(r.stdout || '');
if (r.status !== 0) {
  console.error(r.stderr || '');
  console.error(`BENCHMARK_FAILED exit ${r.status}`);
  process.exit(1);
}
const renderDone = /RENDER_DONE .* in ([\d.]+)s/.exec(r.stdout || '');
const renderSec = renderDone ? parseFloat(renderDone[1]) : null;
const sizeMB = fs.existsSync(outMp4)
  ? +(fs.statSync(outMp4).size / 1048576).toFixed(2) : null;

const secPerFrame = wallSec / sliceFrames;
const estFullPreviewScale = secPerFrame * totalFrames;
const estFullRes = estFullPreviewScale / (scale * scale);
const prior = {label: 'v3 pre-engine full render (prior report, not re-measured)',
  minutes: 51, episodeSec: 106, fps: 30};

const report = {
  date: new Date().toISOString(), episode, fps, totalDur,
  slice: {seconds, scale, frames: sliceFrames, wallSec: +wallSec.toFixed(1),
    renderSec, output: outMp4, sizeMB},
  secPerFrame: +secPerFrame.toFixed(3),
  framesPerSec: +(sliceFrames / wallSec).toFixed(2),
  extrapolated: {
    fullEpisodePreviewScaleMin: +(estFullPreviewScale / 60).toFixed(1),
    fullEpisodeFullResMin: +(estFullRes / 60).toFixed(1),
    note: 'linear extrapolation; wall time includes Remotion bundling, ' +
      'full-res scales by pixel count 1/scale^2 — treat as rough upper bound',
  },
  priorV3: prior,
  cpus: os.cpus().length,
};
fs.writeFileSync(path.join(outDir, 'benchmark.json'),
  JSON.stringify(report, null, 1) + '\n');
const md = `# Render benchmark — ${episode} (${report.date.slice(0, 10)})

Measured: ${seconds}s preview at scale ${scale}, ${fps}fps (${sliceFrames} frames)
on ${report.cpus} CPUs via engine/render.mjs (concurrency 50%, gl=angle, crf 20).

| metric | value |
|---|---|
| wall time (incl. bundling) | ${wallSec.toFixed(1)}s |
| render-only time | ${renderSec ?? 'n/a'}s |
| sec/frame | ${report.secPerFrame} |
| frames/sec | ${report.framesPerSec} |
| preview file | ${outMp4} (${sizeMB} MB) |
| extrapolated full ${totalDur}s @ scale ${scale} | ~${report.extrapolated.fullEpisodePreviewScaleMin} min |
| extrapolated full ${totalDur}s @ full res | ~${report.extrapolated.fullEpisodeFullResMin} min |
| prior v3 full render (prior report, unverified) | ${prior.minutes} min for ${prior.episodeSec}s @ ${prior.fps}fps |

Extrapolation is linear and includes bundling overhead in the slice, so
full-episode figures are rough upper bounds. Full-res assumes cost scales
with pixel count (1/scale^2 = ${(1 / (scale * scale)).toFixed(0)}x).
`;
fs.writeFileSync(path.join(outDir, 'benchmark.md'), md);
console.log(`BENCHMARK_DONE wall=${wallSec.toFixed(1)}s render=${renderSec}s ` +
  `sec/frame=${report.secPerFrame} estFullRes~${report.extrapolated.fullEpisodeFullResMin}min ` +
  `-> ${path.join(outDir, 'benchmark.md')}`);
