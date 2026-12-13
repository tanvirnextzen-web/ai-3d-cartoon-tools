
import path from 'node:path'; import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia,renderStill,selectComposition} from '@remotion/renderer';
import timeline from './src/timeline.json' with {type:'json'};
const here=path.dirname(fileURLToPath(import.meta.url));
const serveUrl=await bundle({entryPoint:path.join(here,'src/index.ts')});
const browserExecutable='/home/hatch/workspace/video-tools/chrome-webgl.sh';
const chromiumOptions={gl:'angle',enableMultiProcessOnLinux:true};
const L=timeline.lines;
if(process.argv[2]==='stills'||process.argv[2]==='thumb'){
 const comp=await selectComposition({serveUrl,id:'CartoonTV'});
 const times=[1.2,L[6].end+1.35,L[15].start+1.2,L[17].end+1.0,L[22].start+0.8,L[24].end+0.3,L[27].start+0.8,L[28].end+0.6,L[32].start+1.0,timeline.events.outroStart+1.8];
 for(const t of times){const frame=Math.min(timeline.totalFrames-1,Math.round(t*timeline.fps));
  await renderStill({composition:comp,serveUrl,frame,output:path.join(here,`still-${t.toFixed(1)}s.png`),browserExecutable,chromiumOptions});
  console.log('still',t.toFixed(1));}
 const thumb=await selectComposition({serveUrl,id:'Thumbnail'});
 await renderStill({composition:thumb,serveUrl,frame:0,output:path.join(here,'thumbnail.png'),browserExecutable,chromiumOptions});
 console.log('STILLS_DONE');
}else{
 const composition=await selectComposition({serveUrl,id:'CartoonTV'});
 composition.fps=15; composition.durationInFrames=Math.ceil(timeline.totalDuration*15); // 15fps limited animation, duplicated to 30 in mix
 let lastPct=-1;
 await renderMedia({composition,serveUrl,codec:'h264',muted:true,concurrency:4,scale:0.625,imageFormat:'jpeg',jpegQuality:82,
  outputLocation:path.join(here,'video-only.mp4'),browserExecutable,chromiumOptions,
  onProgress:({progress})=>{const pct=Math.floor(progress*100);
   if(pct!==lastPct&&pct%5===0){lastPct=pct;console.log(`  render ${pct}%`);}}});
 console.log('RENDER_DONE');
}
