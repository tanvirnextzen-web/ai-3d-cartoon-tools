import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';

const here = path.dirname(fileURLToPath(import.meta.url));
const serveUrl = await bundle({entryPoint: path.join(here, 'src/index.ts'), publicDir: path.join(here, 'public')});
const composition = await selectComposition({serveUrl, id: 'Sample2'});

const browserExecutable = '/home/hatch/workspace/video-tools/chrome-webgl.sh';
const attempts = [
  {gl: 'angle', enableMultiProcessOnLinux: true},
  {gl: 'egl'},
  {gl: 'angle-egl'},
  {gl: 'vulkan'},
  {gl: 'swiftshader', enableMultiProcessOnLinux: true},
];

for (const chromiumOptions of attempts) {
  try {
    await renderStill({
      composition,
      serveUrl,
      frame: 150,
      output: path.join(here, `still-${chromiumOptions.gl}${chromiumOptions.enableMultiProcessOnLinux ? '-mp' : ''}.png`),
      chromiumOptions,
      browserExecutable,
    });
    console.log('OK', JSON.stringify(chromiumOptions));
    break;
  } catch (e) {
    console.log('FAIL', JSON.stringify(chromiumOptions), '-', String(e.message || e).split('\n')[0]);
  }
}
console.log('GL_TEST_DONE');
