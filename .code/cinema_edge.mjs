import {spawn} from 'node:child_process';
import {createReadStream} from 'node:fs';
import {stat} from 'node:fs/promises';
import {createServer} from 'node:http';
import {extname, resolve, sep} from 'node:path';
import {once} from 'node:events';

const MIME = {'.html':'text/html', '.js':'application/javascript', '.png':'image/png', '.wav':'audio/wav'};

export async function renderWithEdge({serveUrl, output, inputProps, browserExecutable, proof}) {
  const {chromium} = await import('../data/browser-tools/node_modules/playwright-core/index.mjs');
  const server = createServer(async (request, response)=>{
    const url = new URL(request.url, 'http://127.0.0.1');
    const path = resolve(serveUrl, '.'+url.pathname+(url.pathname.endsWith('/') ? 'index.html' : ''));
    if (!path.startsWith(serveUrl+sep)) {response.writeHead(403).end();return;}
    try {
      const file = await stat(path);
      if (!file.isFile()) {response.writeHead(404).end();return;}
      response.writeHead(200, {'Content-Type':MIME[extname(path)] ?? 'application/octet-stream',
        'Content-Length':file.size});
      createReadStream(path).pipe(response);
    } catch {
      response.writeHead(404).end();
    }
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  let browser, encoder;
  try {
    browser = await chromium.launch({headless:true, executablePath:browserExecutable});
    const width = 936, height = 1170, fps = 24;
    const frames = inputProps.shots.reduce((total, shot)=>total+shot.frames,0);
    const page = await browser.newPage({viewport:{width,height}, deviceScaleFactor:1});
    page.on('pageerror', error=>console.error(error.message));
    await page.addInitScript(props=>{window.cinemaInput = props;}, inputProps);
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.waitForFunction(()=>typeof window.seekCinema === 'function' &&
      document.querySelector('img[src*="subject.png"]')?.naturalWidth>0);
    if (!proof) {
      encoder = spawn('ffmpeg', ['-hide_banner','-loglevel','error','-y','-f','image2pipe',
        '-framerate',String(fps),'-c:v','mjpeg','-i','pipe:0','-i',resolve(output,'media/score.wav'),
        '-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',
        '-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest',resolve(output,'animatic-20s.mp4')],
        {stdio:['pipe','inherit','inherit'],windowsHide:true});
    }
    const finished = encoder && once(encoder,'exit');
    for (let frame=0;frame<frames;frame+=proof ? 48 : 1) {
      await page.evaluate(async current=>{
        window.seekCinema(current);
        await new Promise(requestAnimationFrame);
        await new Promise(requestAnimationFrame);
      }, frame);
      const raster = await page.screenshot({type:'jpeg',quality:93,
        path:proof ? resolve(output,`frame-${frame}.jpg`) : undefined});
      if (encoder && !encoder.stdin.write(raster)) await once(encoder.stdin,'drain');
      if (frame%48===0) console.log(`Rendered frame ${frame} / ${frames}`);
    }
    if (encoder) {
      encoder.stdin.end();
      const [code] = await finished;
      if (code!==0) throw new Error(`FFmpeg exited with ${code}`);
    }
  } finally {
    if (encoder?.exitCode === null) encoder.kill();
    await browser?.close();
    server.close();
  }
}
