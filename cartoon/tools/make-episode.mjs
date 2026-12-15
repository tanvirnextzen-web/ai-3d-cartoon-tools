#!/usr/bin/env node
// make-episode.mjs — ROADMAP 5.2: one-command episode pipeline.
//
//   npm run make-episode -- yt03 --script script.json --src-audio ./wavs
//   node tools/make-episode.mjs <episode> [--script PATH] [--src-audio DIR]
//        [--mode preview|full|audio-only|dry-run] [--seconds N]
//        [--skip gen-audio,rhubarb,shotlist,validate,mix,render,thumbnail]
//        [--keep-shotlist] [--benchmark]
//
// Pipeline: gen-audio -> rhubarb -> make-shotlist -> validate ->
//           mix-audio -> render (preview scale 0.5 / full) -> thumbnail.
// Episode dir: engine/episodes/<episode>/ (script.json, audio/,
// shot-list.json, envelopes.json, audio-mix.wav, preview.mp4 /
// video-only.mp4 + <episode>-final.mp4, thumbnail.png).
// Any step whose tool is missing is SKIPPED with a clear message, not a
// crash. A step that runs and fails stops the pipeline (exit 1).
// dry-run prints the exact plan and writes nothing.

// Telemetry opt-out (Tanvir 2026-12-13: deny microsoft.com telemetry cards)
Object.assign(process.env, {ORT_DISABLE_TELEMETRY:'1', DOTNET_CLI_TELEMETRY_OPTOUT:'1', POWERSHELL_TELEMETRY_OPTOUT:'1', POWERSHELL_UPDATECHECK:'Off', AZURE_CORE_COLLECT_TELEMETRY:'0', VSCODE_TELEMETRY_DISABLED:'1', DO_NOT_TRACK:'1', REMOTION_TELEMETRY_DISABLED:'1', HYPERFRAMES_TELEMETRY_DISABLED:'1'});

import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const TOOLS = path.dirname(fileURLToPath(import.meta.url));
const CARTOON = path.dirname(TOOLS);
const ENGINE = path.join(CARTOON, 'engine');

const args = process.argv.slice(2);
const opt = (name, dflt = null) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] !== undefined ? args[i + 1] : dflt;
};
const flag = (name) => args.includes(`--${name}`);

if (flag('help') || flag('h') || args.length === 0) {
  console.log('Usage: node tools/make-episode.mjs <episode> [--script PATH] ' +
    '[--src-audio DIR] [--mode preview|full|audio-only|dry-run] ' +
    '[--seconds N] [--skip a,b] [--keep-shotlist] [--benchmark]');
  process.exit(args.length === 0 ? 2 : 0);
}
if (flag('benchmark')) {
  const r = spawnSync('node', [path.join(TOOLS, 'benchmark.mjs'),
    ...args.filter((a) => a !== '--benchmark')], {stdio: 'inherit', env: process.env});
  process.exit(r.status ?? 1);
}

const episode = args.find((a, i) => !a.startsWith('--') &&
  !(args[i - 1] || '').startsWith('--'));
if (!episode) { console.error('ERROR: episode name required'); process.exit(2); }
const mode = opt('mode', 'preview');
if (!['preview', 'full', 'audio-only', 'dry-run'].includes(mode)) {
  console.error(`ERROR: --mode must be preview|full|audio-only|dry-run, got ${mode}`);
  process.exit(2);
}
const dryRun = mode === 'dry-run';
const seconds = parseFloat(opt('seconds', '12'));
const skip = new Set((opt('skip', '') || '').split(',').filter(Boolean));
const epDir = path.join(ENGINE, 'episodes', episode);
const audioDir = path.join(epDir, 'audio');
const shotList = path.join(epDir, 'shot-list.json');

const scriptCandidates = [
  opt('script'),
  path.join(epDir, 'script.json'),
  path.join(CARTOON, 'episodes', episode, 'script.json'),
].filter(Boolean);
const script = scriptCandidates.find((p) => fs.existsSync(p)) || null;
const srcAudio = opt('src-audio') ||
  (fs.existsSync(path.join(epDir, 'src-audio')) ? path.join(epDir, 'src-audio') : null);

const results = [];
function step(name, toolPath, cmd, cmdArgs, {required = false} = {}) {
  if (skip.has(name)) {
    console.log(`SKIP ${name} (--skip)`);
    results.push({name, status: 'skipped (--skip)'});
    return true;
  }
  if (toolPath && !fs.existsSync(toolPath)) {
    console.log(`SKIP ${name}: tool missing at ${toolPath}`);
    results.push({name, status: 'skipped (tool missing)'});
    return !required;
  }
  console.log(`\n== ${name}: ${cmd} ${cmdArgs.join(' ')}`);
  if (dryRun) {
    results.push({name, status: 'dry-run'});
    return true;
  }
  const t0 = Date.now();
  const r = spawnSync(cmd, cmdArgs, {stdio: 'inherit', env: process.env});
  const secs = ((Date.now() - t0) / 1000).toFixed(1);
  if (r.error || r.status !== 0) {
    console.error(`FAIL ${name} after ${secs}s (exit ${r.status ?? r.error.message})`);
    results.push({name, status: `FAILED (${secs}s)`});
    return false;
  }
  console.log(`OK ${name} (${secs}s)`);
  results.push({name, status: `ok (${secs}s)`});
  return true;
}
const skipStep = (name, why) => {
  console.log(`SKIP ${name}: ${why}`);
  results.push({name, status: `skipped (${why})`});
  return true;
};

console.log(`make-episode ${episode} mode=${mode} epDir=${epDir}` +
  `\nscript=${script || '(none — using existing shot-list/audio)'}` +
  `\nsrc-audio=${srcAudio || '(none)'}`);
if (!script && !fs.existsSync(shotList)) {
  console.error(`ERROR: no script found (${scriptCandidates.join(', ')}) ` +
    `and no existing ${shotList}. Pass --script.`);
  process.exit(2);
}
if (!dryRun) fs.mkdirSync(audioDir, {recursive: true});

// 1. gen-audio: script -> audio/001_<speaker>.wav + manifest + envelopes
if (script) {
  const a = [path.join(TOOLS, 'gen-audio.mjs'), script, '--out', audioDir];
  if (srcAudio) a.push('--src', srcAudio);
  if (!step('gen-audio', path.join(TOOLS, 'gen-audio.mjs'), 'node', a)) finish(1);
} else {
  skipStep('gen-audio', 'no script; keeping existing audio/');
}

// 2. rhubarb: mouth cues per WAV (optional lip-sync refinement)
if (fs.existsSync(audioDir) || dryRun) {
  if (!step('rhubarb', path.join(TOOLS, 'rhubarb.py'),
      'python3', [path.join(TOOLS, 'rhubarb.py'), audioDir])) {
    console.log('WARN: rhubarb failed; continuing (envelope lip-sync still works)');
  }
} else skipStep('rhubarb', 'no audio dir');

// 3. make-shotlist: script + audio durations -> shot-list.json
if (script && !(flag('keep-shotlist') && fs.existsSync(shotList))) {
  if (fs.existsSync(shotList) && !dryRun) {
    console.log('NOTE: regenerating existing shot-list.json ' +
      '(use --keep-shotlist to preserve hand-tuned shots)');
  }
  if (!step('shotlist', path.join(TOOLS, 'make-shotlist.py'), 'python3',
      [path.join(TOOLS, 'make-shotlist.py'), script,
       '--audio-dir', audioDir, '--out', shotList])) finish(1);
} else {
  skipStep('shotlist', script ? '--keep-shotlist' : 'no script');
}
// envelopes: gen-audio writes audio/envelopes.json; engine reads epDir/
if (!dryRun) {
  const genEnv = path.join(audioDir, 'envelopes.json');
  const epEnv = path.join(epDir, 'envelopes.json');
  if (fs.existsSync(genEnv)) fs.copyFileSync(genEnv, epEnv);
  else if (!fs.existsSync(epEnv)) {
    fs.writeFileSync(epEnv, JSON.stringify({fps: 24, envelopes: {}}, null, 1));
    console.log('WARN: no envelopes found; wrote empty envelopes.json ' +
      '(mouths will stay closed)');
  }
}

// 4. validate before spending render time
{
  const a = [path.join(TOOLS, 'validate-shotlist.py'), shotList];
  if (fs.existsSync(audioDir)) a.push('--audio-dir', audioDir);
  if (!step('validate', path.join(TOOLS, 'validate-shotlist.py'),
      'python3', a)) finish(1);
}

// 5. mix-audio: dialogue + SFX + ducked BGM -> audio-mix.wav
const mixOut = path.join(epDir, 'audio-mix.wav');
if (!step('mix', path.join(TOOLS, 'mix-audio.py'), 'python3',
    [path.join(TOOLS, 'mix-audio.py'), '--shot-list', shotList,
     '--audio-dir', audioDir, '--out', mixOut])) finish(1);

if (mode === 'audio-only') {
  skipStep('render', 'audio-only mode');
  skipStep('thumbnail', 'audio-only mode');
  finish(0);
}

// 6. render preview (scale 0.5) or full, via engine/render.mjs
const isPreview = mode !== 'full'; // dry-run plans a preview
const videoOut = path.join(epDir, isPreview ? 'preview.mp4' : 'video-only.mp4');
{
  const a = [path.join(ENGINE, 'render.mjs'), episode,
    '--mode', isPreview ? 'preview' : 'video', '--out', videoOut];
  if (isPreview) a.push('--seconds', String(seconds), '--scale', '0.5');
  if (!step('render', path.join(ENGINE, 'render.mjs'), 'node', a)) finish(1);
}
// full mode: mux mixed audio onto the muted render
if (!isPreview && !dryRun && fs.existsSync(mixOut) && fs.existsSync(videoOut)) {
  const finalOut = path.join(epDir, `${episode}-final.mp4`);
  if (!step('mux', null, 'ffmpeg',
      ['-y', '-loglevel', 'error', '-i', videoOut, '-i', mixOut,
       '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', finalOut])) {
    finish(1);
  }
  console.log(`FINAL ${finalOut}`);
}

// 7. thumbnail: ffmpeg frame from the render, else engine still
const thumbOut = path.join(epDir, 'thumbnail.png');
if (dryRun || fs.existsSync(videoOut)) {
  const at = Math.min(3.2, seconds / 2).toFixed(1);
  if (!step('thumbnail', null, 'ffmpeg',
      ['-y', '-loglevel', 'error', '-ss', at, '-i', videoOut,
       '-frames:v', '1', thumbOut])) {
    console.log('WARN: ffmpeg thumbnail failed; trying engine still');
    thumbnailViaStill();
  }
} else {
  thumbnailViaStill();
}
function thumbnailViaStill() {
  const ok = step('thumbnail', path.join(ENGINE, 'render.mjs'), 'node',
    [path.join(ENGINE, 'render.mjs'), episode, '--mode', 'stills',
     '--stills', 'thumb:3.2', '--out', epDir]);
  const still = path.join(epDir, 'still-thumb.png');
  if (ok && !dryRun && fs.existsSync(still)) fs.renameSync(still, thumbOut);
}

finish(0);
function finish(code) {
  console.log(`\nmake-episode ${episode} ${dryRun ? '(dry-run) ' : ''}summary:`);
  for (const r of results) console.log(`  ${r.name}: ${r.status}`);
  if (!dryRun && code === 0) console.log(`outputs in ${epDir}`);
  process.exit(code);
}
