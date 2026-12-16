import path from 'node:path'; import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler'; import {renderMedia,selectComposition} from '@remotion/renderer';
const here=path.dirname(fileURLToPath(import.meta.url));
const serveUrl=await bundle({entryPoint:path.join(here,'src/index.ts'),publicDir:path.join(here,'public')});
const composition=await selectComposition({serveUrl,id:'Part2'});
console.log(composition.width,composition.height,composition.durationInFrames);
await renderMedia({composition,serveUrl,codec:'h264',muted:true,concurrency:2,videoBitrate:'10M',outputLocation:'/home/hatch/workspace/goals/daily-reel-series/hidden_files/story-3-rat-barotar-shakchunni/edit2/remotion.mp4',chromiumOptions:{gl:'angle',enableMultiProcessOnLinux:true},browserExecutable:'/home/hatch/workspace/video-tools/chrome-webgl.sh',onProgress:({progress})=>{if(Math.floor(progress*100)%25===0)console.log(Math.floor(progress*100))}});
console.log('DONE');
