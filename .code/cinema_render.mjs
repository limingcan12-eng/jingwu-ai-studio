import {createRequire} from 'node:module';
import {mkdir, readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const installation = process.env.JINGWU_REMOTION_HOME ?? 'D:/Remotion';
const browserExecutable = process.env.JINGWU_RENDER_BROWSER ??
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const output = resolve(process.argv[2] ?? 'data/cinema-review');
const require = createRequire(resolve(installation, 'package.json'));
const cache = resolve(output, 'temp');
await mkdir(cache, {recursive:true});
process.env.TEMP = cache;
process.env.TMP = cache;
const {bundle} = require('@remotion/bundler');
const {renderFrames, renderMedia, selectComposition} = require('@remotion/renderer');
const inputProps = JSON.parse(await readFile(resolve(output, 'storyboard.json'), 'utf-8'));

const serveUrl = await bundle({
  entryPoint: fileURLToPath(new URL('./cinema_sequence.tsx', import.meta.url)),
  publicDir: resolve(output, 'media'),
  outDir: resolve(cache, 'bundle'),
  enableCaching: false,
  webpackOverride(config) {
    config.resolve.modules = [resolve(installation, 'node_modules'), ...(config.resolve.modules ?? ['node_modules'])];
    return config;
  },
});
const browser = {browserExecutable, chromeMode:'chrome-for-testing',
  logLevel:process.env.JINGWU_RENDER_LOG ?? 'info', chromiumOptions:{enableMultiProcessOnLinux:true, gl:'swangle'}};
if (process.argv.includes('--edge')) {
  const {renderWithEdge} = await import('./cinema_edge.mjs');
  await renderWithEdge({serveUrl, output, inputProps, browserExecutable, proof:process.argv.includes('--proof')});
} else {
const composition = await selectComposition({serveUrl, id:'JingwuCinema', inputProps, ...browser});
if (process.argv.includes('--proof')) {
  const frames = resolve(output, 'storyboard-frames');
  await mkdir(frames, {recursive:true});
  await renderFrames({serveUrl, composition, inputProps, ...browser, outputDir:frames,
    imageFormat:'jpeg', everyNthFrame:48, concurrency:2,
  });
} else {
  let milestone = -1;
  await renderMedia({serveUrl, composition, inputProps, ...browser,
    codec:'h264', audioCodec:'aac', imageFormat:'jpeg', jpegQuality:92, x264Preset:'veryfast',
    outputLocation:resolve(output, 'animatic-20s.mp4'), concurrency:3, crf:17,
    onProgress:({progress})=>{
      const step = Math.floor(progress * 10);
      if (step > milestone) {console.log(`Rendered ${step * 10}%`);milestone = step;}
    },
  });
}
}
