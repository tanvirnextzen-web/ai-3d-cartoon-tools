import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
const here = path.dirname(fileURLToPath(import.meta.url));
const serveUrl = await bundle({entryPoint: path.join(here,'remotion/src/index.ts'),
  publicDir: path.join(here,'remotion/public'), webpackOverride: c => c});
const composition = await selectComposition({serveUrl, id:'Yt02V3'});
console.log('comp', composition.width, composition.height, composition.durationInFrames);
const mode = process.argv[2] || 'video';
if (mode === 'stills') {
  for (const [name, sec] of [['hook',3.2],['puchu-close',12],['sneak',40],['chadokan',54],['crash',64.5],['mud',85.6],['punch',97],['outro',102]]) {
    await renderStill({composition, serveUrl, output: path.join(here,`still-${name}.png`),
      frame: Math.floor(sec*30), chromiumOptions:{gl:'angle',enableMultiProcessOnLinux:true},
      browserExecutable:'/home/hatch/workspace/video-tools/chrome-webgl.sh'});
    console.log('still', name);
  }
} else {
  let last=-1;
  await renderMedia({composition, serveUrl, codec:'h264', muted:true, concurrency:4,
    outputLocation: path.join(here,'video-only.mp4'),
    chromiumOptions:{gl:'angle',enableMultiProcessOnLinux:true},
    browserExecutable:'/home/hatch/workspace/video-tools/chrome-webgl.sh',
    onProgress:({progress})=>{const pct=Math.floor(progress*100); if(pct!==last&&pct%5===0){last=pct;console.log('render',pct+'%');}}});
  console.log('RENDER_DONE');
}
