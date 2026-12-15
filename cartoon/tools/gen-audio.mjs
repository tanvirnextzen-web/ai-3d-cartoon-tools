#!/usr/bin/env node
// gen-audio.mjs — Phase 3.1/3.2: per-line dialogue WAVs from a script.
//
// Usage:
//   node tools/gen-audio.mjs <script.json> --out <dir> [--src <dir>] [--fps 24]
//
// script.json is either an array of lines or {lines: [...]} where each line is
//   {speaker, text, emotion?, file?}
// `file` names the real AI Studio WAV for that line (basename inside --src,
// or a path). Without `file`, sources in --src are matched by, in order:
//   1. numbered naming        001.wav / 1_arif.wav / 01-puchu.wav ...
//   2. speaker-n naming       arif-1.wav / arif_2.wav (n = nth line of speaker)
//   3. sorted order           remaining .wav files in --src, alphabetically
// A source file is never reused for two lines (explicit `file` excepted).
//
// If no source is found (or an explicit `file` is missing) a PLACEHOLDER
// silence WAV is written, its duration estimated from the text length, and
// flagged placeholder:true in manifest.json. Drop the real AI Studio WAVs
// into --src and re-run to replace placeholders; nothing else changes.
//
// Real sources are silence-trimmed (ffmpeg silenceremove, ~0.05s kept at
// head and tail) and normalised to 44.1kHz mono pcm_s16le.
// Outputs in --out: 001_<speaker>.wav ..., manifest.json, envelopes.json
// ({fps, normalization, envelopes: {"001_arif.wav": [rms, ...]}} at --fps,
// per-line RMS normalised by that line's max frame RMS, as in yt02 v3).
//
// Telemetry opt-out (Tanvir 2026-12-13: deny microsoft.com telemetry cards)
Object.assign(process.env, {ORT_DISABLE_TELEMETRY:'1', DOTNET_CLI_TELEMETRY_OPTOUT:'1', POWERSHELL_TELEMETRY_OPTOUT:'1', POWERSHELL_UPDATECHECK:'Off', AZURE_CORE_COLLECT_TELEMETRY:'0', VSCODE_TELEMETRY_DISABLED:'1', DO_NOT_TRACK:'1', REMOTION_TELEMETRY_DISABLED:'1', HYPERFRAMES_TELEMETRY_DISABLED:'1'});

import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const args = process.argv.slice(2);
const opt = (name, dflt = null) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] !== undefined ? args[i + 1] : dflt;
};
if (args.includes('--help') || args.includes('-h')) {
  console.log('Usage: node tools/gen-audio.mjs <script.json> --out <dir> [--src <dir>] [--fps 24]');
  process.exit(0);
}
const scriptPath = opt('script') || args.find((a, i) => !a.startsWith('--') && !(args[i - 1] || '').startsWith('--'));
const outDir = opt('out');
const srcDir = opt('src');
const fps = parseInt(opt('fps', '24'), 10);
if (!scriptPath || !outDir || !(fps > 0)) {
  console.error('Usage: node tools/gen-audio.mjs <script.json> --out <dir> [--src <dir>] [--fps 24]');
  process.exit(2);
}

const run = (cmd, cmdArgs, {binary = false} = {}) => {
  const r = spawnSync(cmd, cmdArgs, {env: process.env, maxBuffer: 256 * 1024 * 1024});
  if (r.error) throw new Error(`${cmd} failed to start: ${r.error.message}`);
  if (r.status !== 0) {
    throw new Error(`${cmd} ${cmdArgs.join(' ')} exited ${r.status}\n${(r.stderr || '').toString().slice(-2000)}`);
  }
  return binary ? r.stdout : r.stdout.toString();
};
const probeDuration = (file) => {
  const out = run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration',
    '-of', 'csv=p=0', file]).trim();
  const d = parseFloat(out);
  if (!Number.isFinite(d)) throw new Error(`ffprobe gave no duration for ${file}`);
  return d;
};

// --- script -----------------------------------------------------------------
const raw = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
const lines = Array.isArray(raw) ? raw : raw.lines;
if (!Array.isArray(lines) || lines.length === 0) {
  console.error(`${scriptPath}: expected an array of lines or {lines: [...]}, got none`);
  process.exit(2);
}
const sanitize = (s) => String(s || 'speaker').toLowerCase().replace(/[^a-z0-9_-]+/g, '-')
  .replace(/^-+|-+$/g, '') || 'speaker';

// --- source matching ----------------------------------------------------------
const srcFiles = srcDir && fs.existsSync(srcDir)
  ? fs.readdirSync(srcDir).filter((f) => /\.wav$/i.test(f)).sort()
  : [];
if (srcDir && !fs.existsSync(srcDir)) console.error(`WARN --src ${srcDir} does not exist; all lines will be placeholders`);
const used = new Set();
const speakerCount = new Map();

function matchSource(line, index) {
  const speaker = sanitize(line.speaker);
  const nthOfSpeaker = (speakerCount.get(speaker) || 0) + 1;
  speakerCount.set(speaker, nthOfSpeaker);

  if (line.file) {
    // Explicit file: as given, else inside --src. Missing => placeholder
    // (never silently steal another line's WAV via the fallbacks below).
    const candidates = [line.file, srcDir && path.join(srcDir, line.file),
      srcDir && path.join(srcDir, path.basename(line.file))].filter(Boolean);
    const found = candidates.find((c) => fs.existsSync(c));
    if (found) { used.add(path.basename(found)); return {source: found, matchedBy: 'file'}; }
    return {source: null, matchedBy: 'file-missing'};
  }
  if (!srcDir) return {source: null, matchedBy: 'no-src'};

  const free = srcFiles.filter((f) => !used.has(f));
  const n = index + 1;
  const patterns = [
    ['numbered', new RegExp(`^0*${n}(?:[_\\-.]|$)`, 'i')],
    ['speaker-n', new RegExp(`^${speaker}[-_]?0*${nthOfSpeaker}(?:[_\\-.]|$)`, 'i')],
    ['speaker-n', new RegExp(`^${speaker}[-_]0*${n}(?:[_\\-.]|$)`, 'i')],
  ];
  for (const [how, re] of patterns) {
    const hit = free.find((f) => re.test(f));
    if (hit) { used.add(hit); return {source: path.join(srcDir, hit), matchedBy: how}; }
  }
  if (free.length > 0) { used.add(free[0]); return {source: path.join(srcDir, free[0]), matchedBy: 'sorted'}; }
  return {source: null, matchedBy: 'none-left'};
}

// Placeholder length from text: ~11 non-space chars/sec of Bangla dialogue
// (yt02 lines run 8-11 chars/s) plus a small lead-in, clamped to [0.8, 12]s.
const estimateDuration = (text) => {
  const chars = [...String(text || '')].filter((c) => !/\s/.test(c)).length;
  return Math.min(12, Math.max(0.8, 0.35 + chars / 11));
};

// Trim head/tail silence, keeping ~0.05s at each end (Phase 3.2).
const TRIM = 'silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB,' +
  'areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-50dB,areverse';

function rmsEnvelope(file) {
  const pcm = run('ffmpeg', ['-v', 'error', '-i', file, '-ac', '1', '-ar', '44100',
    '-f', 's16le', '-'], {binary: true});
  const samples = Math.floor(pcm.length / 2);
  const perFrame = 44100 / fps;
  const frames = Math.max(1, Math.ceil(samples / perFrame));
  const env = [];
  let max = 0;
  for (let f = 0; f < frames; f++) {
    const start = Math.floor(f * perFrame);
    const end = Math.min(samples, Math.floor((f + 1) * perFrame));
    let sum = 0;
    for (let i = start; i < end; i++) {
      const v = pcm.readInt16LE(i * 2) / 32768;
      sum += v * v;
    }
    const rms = end > start ? Math.sqrt(sum / (end - start)) : 0;
    env.push(rms);
    if (rms > max) max = rms;
  }
  return env.map((v) => Math.round((max > 0 ? v / max : 0) * 10000) / 10000);
}

// --- generate -----------------------------------------------------------------
fs.mkdirSync(outDir, {recursive: true});
const manifestLines = [];
const envelopes = {};
let placeholders = 0;

lines.forEach((line, index) => {
  const speaker = sanitize(line.speaker);
  const outName = `${String(index + 1).padStart(3, '0')}_${speaker}.wav`;
  const outPath = path.join(outDir, outName);
  const {source, matchedBy} = matchSource(line, index);
  let placeholder = false;
  let estimatedDuration = null;

  if (source) {
    run('ffmpeg', ['-y', '-v', 'error', '-i', source, '-af', `${TRIM},aresample=44100`,
      '-ac', '1', '-c:a', 'pcm_s16le', outPath]);
    if (probeDuration(outPath) < 0.05) {
      // Trim ate (nearly) everything — source is silent/very quiet; keep it
      // untrimmed rather than emitting an empty line.
      console.error(`WARN ${outName}: silence trim left <0.05s from ${path.basename(source)}; keeping untrimmed`);
      run('ffmpeg', ['-y', '-v', 'error', '-i', source, '-af', 'aresample=44100',
        '-ac', '1', '-c:a', 'pcm_s16le', outPath]);
    }
  } else {
    placeholder = true;
    placeholders++;
    estimatedDuration = Math.round(estimateDuration(line.text) * 1000) / 1000;
    run('ffmpeg', ['-y', '-v', 'error', '-f', 'lavfi',
      '-i', `anullsrc=channel_layout=mono:sample_rate=44100`,
      '-t', String(estimatedDuration), '-c:a', 'pcm_s16le', outPath]);
    console.error(`WARN ${outName}: PLACEHOLDER silence ${estimatedDuration}s (${matchedBy}) — drop the real WAV in --src and re-run`);
  }

  const duration = Math.round(probeDuration(outPath) * 1000) / 1000;
  envelopes[outName] = rmsEnvelope(outPath);
  manifestLines.push({
    index, file: outName, speaker: line.speaker ?? speaker, text: line.text ?? '',
    ...(line.emotion !== undefined ? {emotion: line.emotion} : {}),
    sourceFile: source ? path.basename(source) : null,
    matchedBy, placeholder,
    ...(estimatedDuration !== null ? {estimatedDuration} : {}),
    duration,
  });
  console.log(`${outName}  ${duration.toFixed(3)}s  ${placeholder ? 'PLACEHOLDER' : `from ${path.basename(source)} (${matchedBy})`}`);
});

fs.writeFileSync(path.join(outDir, 'manifest.json'), JSON.stringify({
  script: path.basename(scriptPath), fps, lines: manifestLines,
  totalLines: manifestLines.length, placeholders,
  totalDuration: Math.round(manifestLines.reduce((a, l) => a + l.duration, 0) * 1000) / 1000,
}, null, 1) + '\n');
fs.writeFileSync(path.join(outDir, 'envelopes.json'), JSON.stringify({
  fps, normalization: 'per-line divide by max frame RMS', envelopes,
}) + '\n');

console.log(`gen-audio: ${manifestLines.length} lines -> ${outDir} ` +
  `(${placeholders} placeholder${placeholders === 1 ? '' : 's'}), ` +
  `manifest.json + envelopes.json @${fps}fps`);
if (placeholders > 0) console.error(`gen-audio: ${placeholders} PLACEHOLDER line(s) — not publishable until real WAVs are dropped in and this is re-run`);
