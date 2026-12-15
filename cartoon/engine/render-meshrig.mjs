// Body-part rig prototype render: stills + short test clip.
Object.assign(process.env, {ORT_DISABLE_TELEMETRY:'1', DO_NOT_TRACK:'1',
  REMOTION_TELEMETRY_DISABLED:'1', HF_HUB_OFFLINE:'1'});
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';

const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(here, '..', 'assets-library', 'mesh-rig', 'prototype');
fs.mkdirSync(out, {recursive: true});
const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts'),
  publicDir: path.join(here, 'public'), webpackOverride: (c) => c});
const composition = await selectComposition({serveUrl, id: 'MeshRigTest'});
const opts = {composition, serveUrl, chromiumOptions: {gl: 'angle', enableMultiProcessOnLinux: true},
  browserExecutable: process.env.CHROME_EXECUTABLE || '/home/hatch/workspace/video-tools/chrome-webgl.sh'};
for (const [name, frame] of [['wave',30],['run',72],['talk',120],['jump',168]]) {
  await renderStill({...opts, output: path.join(out, `still-${name}.png`), frame});
  console.log('still', name, frame);
}
await renderMedia({...opts, codec: 'h264', crf: 20, concurrency: 1,
  outputLocation: path.join(out, 'mesh-rig-test.mp4')});
console.log('clip done');
