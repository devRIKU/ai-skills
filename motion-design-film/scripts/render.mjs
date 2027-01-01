// Render the HTML composition frame-by-frame into a silent H.264 video.
//
//   node render.mjs                         # full film → video_silent.mp4
//   node render.mjs sheet 0 120 2.5         # contact sheet (one frame every 2.5 s) → contact_sheet.png
//   node render.mjs part 60 70              # render only 60–70 s → part_60_70.mp4 (fast iteration)
//
// Project layout (cwd = project root):
//   comp/index.html  comp/engine.js  comp/timeline.js  comp/comp.css   ← from assets/comp-template
//   footage/*.mp4    vo/subs.json
// The page must expose window.compReady (Promise), window.loadSubs(lines), window.renderAt(t) (Promise).
// Env: COMP_DURATION (120), COMP_FPS (30), COMP_PORT (8766), CHROME_CHANNEL (chrome).
import { spawn, execSync } from 'node:child_process';
import { readdirSync, readFileSync, existsSync, mkdirSync, rmSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

let chromium;
try {
  ({ chromium } = await import('playwright-core'));
} catch {
  ({ chromium } = await import('playwright'));
}

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve('.') + '/';
const FPS = +(process.env.COMP_FPS || 30);
const DUR = +(process.env.COMP_DURATION || 120);
// One port per project folder (stable hash), verified by asking the server for its root —
// a leftover server from another project on the same port would silently render the wrong film.
let PORT = +(process.env.COMP_PORT || 8800 + ([...ROOT].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % 150));
const [mode = 'full', a = '0', b = String(DUR), step = '3'] = process.argv.slice(2);

const rootAt = (p) => { try { return execSync(`curl -sf --max-time 2 http://localhost:${p}/__root`).toString(); } catch { return null; } };
for (let tries = 0; ; tries++) {
  const r = rootAt(PORT);
  if (r && resolve(r) + '/' === ROOT) break;
  if (r === null) {
    spawn('node', [resolve(HERE, 'serve.mjs'), ROOT, String(PORT)], { detached: true, stdio: 'ignore' }).unref();
    await new Promise((res) => setTimeout(res, 1200));
    if (rootAt(PORT)) continue;
  }
  if (tries > 20) throw new Error('could not start a static server for ' + ROOT);
  PORT++; // port taken by something else — try the next one
}

const clips = existsSync(ROOT + 'footage') ? readdirSync(ROOT + 'footage').filter((f) => f.endsWith('.mp4')).map((f) => f.replace(/\.mp4$/, '')) : [];
const subs = existsSync(ROOT + 'vo/subs.json') ? JSON.parse(readFileSync(ROOT + 'vo/subs.json', 'utf8')) : [];

const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL || 'chrome', headless: true, args: ['--autoplay-policy=no-user-gesture-required', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await ctx.addInitScript((c) => { window.__clips = c; }, clips);
const page = await ctx.newPage();
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 200)); });
await page.goto(`http://localhost:${PORT}/comp/index.html`);
const nv = await page.evaluate(() => window.compReady);
await page.evaluate((s) => window.loadSubs(s), subs);
console.log(`videos in edit: ${nv} · clips on disk: ${clips.length} · subtitle lines: ${subs.length}`);

if (mode === 'sheet') {
  const dir = '/tmp/trailer_sheet';
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const times = [];
  for (let t = +a; t < +b; t += +step) times.push(+t.toFixed(2));
  for (const t of times) {
    await page.evaluate((t) => window.renderAt(t), t);
    await page.screenshot({ path: `${dir}/f_${String(Math.round(t * 100)).padStart(6, '0')}.jpg`, type: 'jpeg', quality: 70 });
  }
  execSync(`ffmpeg -v error -y -pattern_type glob -i '${dir}/f_*.jpg' -vf "scale=384:-1,tile=5x${Math.ceil(times.length / 5)}:padding=4" -frames:v 1 contact_sheet.png`);
  console.log(`✓ contact_sheet.png — ${times.length} frames, every ${step} s`);
} else {
  const t0 = mode === 'part' ? +a : 0;
  const t1 = mode === 'part' ? +b : DUR;
  const out = mode === 'part' ? `${ROOT}part_${a}_${b}.mp4` : `${ROOT}video_silent.mp4`;
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]);
  ff.stderr.on('data', (d) => process.stdout.write('[ffmpeg] ' + d));
  const n0 = Math.round(t0 * FPS), n1 = Math.round(t1 * FPS);
  const start = Date.now();
  for (let n = n0; n < n1; n++) {
    await page.evaluate((t) => window.renderAt(t), n / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 94 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if ((n - n0) % 300 === 0) console.log(`  frame ${n - n0}/${n1 - n0} (${((Date.now() - start) / 1000).toFixed(0)} s)`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  console.log(`✓ ${out} in ${((Date.now() - start) / 1000).toFixed(0)} s`);
}
await browser.close();
