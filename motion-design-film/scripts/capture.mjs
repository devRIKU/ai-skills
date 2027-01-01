// Deterministic footage capture from a running web app/game (headless Chrome).
//
//   import { openPage, record, hideUI, tap, stepFrames, withLock } from './capture.mjs';
//   const { browser, page } = await openPage('http://localhost:5173/?demo=1');
//   await record(page, 'city_sunset', 240, ({ t }) => { /* move camera for time t (s) */ });
//   await browser.close();
//
// Every frame: run `each(i, t)` in the page → advance the app exactly 1/FPS → screenshot →
// pipe JPEG into ffmpeg. The resulting clip is ALL-INTRA H.264 (-g 1) so the compositor
// can seek to any frame instantly and exactly.
//
// Env: TRAILER_FOOTAGE (output dir, default ./footage), TRAILER_FPS (30),
//      TRAILER_W/H (1920×1080), CHROME_CHANNEL (chrome), TRAILER_LOCK (lock dir, optional).
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, statSync, writeFileSync, utimesSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

let chromium;
try {
  ({ chromium } = await import('playwright-core'));
} catch {
  ({ chromium } = await import('playwright'));
}

const HERE = dirname(fileURLToPath(import.meta.url));
export const FPS = +(process.env.TRAILER_FPS || 30);
export const W = +(process.env.TRAILER_W || 1920);
export const H = +(process.env.TRAILER_H || 1080);
export const OUT = resolve(process.env.TRAILER_FOOTAGE || 'footage') + '/';
mkdirSync(OUT, { recursive: true });
export const CLOCK = readFileSync(resolve(HERE, 'clock.js'), 'utf8');

/** WebGPU/WebGL-friendly headless Chrome. No vsync/frame cap: capture is not real-time anyway. */
export async function launch(extra = []) {
  return chromium.launch({
    channel: process.env.CHROME_CHANNEL || 'chrome',
    headless: true,
    args: ['--enable-unsafe-webgpu', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--disable-frame-rate-limit',
      ...(process.platform === 'darwin' ? ['--use-angle=metal'] : []), ...extra],
  });
}

/**
 * Open the app with the virtual clock injected before any app code.
 * `storage` — localStorage entries to preset (graphics level, saves…).
 */
export async function openPage(url, { browser, storage = {}, viewport = { width: W, height: H }, initScripts = [] } = {}) {
  browser = browser || (await launch());
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1 });
  await ctx.addInitScript({ content: CLOCK });
  await ctx.addInitScript((st) => { for (const [k, v] of Object.entries(st)) localStorage.setItem(k, v); }, storage);
  for (const s of initScripts) await ctx.addInitScript(s);
  const page = await ctx.newPage();
  page.on('pageerror', (e) => console.log('  [pageerror]', String(e.stack || e).slice(0, 400)));
  page.on('console', (m) => { if (m.type() === 'error') console.log('  [console]', m.text().slice(0, 240)); });
  await page.goto(url);
  return { browser, ctx, page };
}

/** Hide UI for cinematic shots (any CSS selectors). Pass hide=false to show again. */
export async function hideUI(page, selectors = ['#ui'], hide = true) {
  await page.evaluate(([sel, h]) => {
    let st = document.getElementById('__trailer_hide');
    if (h && !st) {
      st = document.createElement('style');
      st.id = '__trailer_hide';
      st.textContent = `${sel.join(',')} { visibility: hidden !important; }`;
      document.head.append(st);
    } else if (!h && st) st.remove();
  }, [selectors, hide]);
}

/** Advance the app n frames instantly (warm-up, time-lapse, waiting in virtual time). */
export async function stepFrames(page, n) {
  await page.evaluate((n) => { window.__cap.stepMode(); window.__cap.step(n); window.__cap.realMode(); }, n);
}

/** A key press that lands inside exactly one virtual frame (apps that poll "pressed this frame"). */
export async function tap(page, code) {
  await page.keyboard.down(code);
  await page.evaluate(() => window.__cap.step(1));
  await page.keyboard.up(code);
}

/**
 * Record `frames` frames into <OUT>/<name>.mp4.
 * each({ i, t }) runs IN THE PAGE before each frame (it is serialized — no closures over Node vars;
 * share data via window.* set earlier). `warm` frames are stepped first and not recorded:
 * temporal AA, shadows, GI and particles need a few frames to settle.
 */
export async function record(page, name, frames, each = null, { warm = 8, quality = 92, crf = 17 } = {}) {
  const file = `${OUT}${name}.mp4`;
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', String(crf), '-g', '1', '-pix_fmt', 'yuv420p', file]);
  ff.stderr.on('data', (d) => process.stdout.write('  [ffmpeg] ' + d));
  await page.evaluate(() => window.__cap.stepMode());
  for (let i = 0; i < warm; i++) {
    if (each) await page.evaluate(each, { i: 0, t: 0 });
    await page.evaluate(() => window.__cap.step(1));
  }
  const t0 = Date.now();
  for (let i = 0; i < frames; i++) {
    if (each) await page.evaluate(each, { i, t: i / FPS });
    await page.evaluate(() => window.__cap.step(1));
    const buf = await page.screenshot({ type: 'jpeg', quality });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await page.evaluate(() => window.__cap.realMode());
  console.log(`  ✓ ${name}.mp4 — ${frames} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  return file;
}

/**
 * Optional cross-process lock so parallel capture jobs don't fight over one GPU.
 * Uses a directory as the lock (atomic mkdir), with a heartbeat and a stale timeout.
 */
export async function withLock(owner, fn, { dir = process.env.TRAILER_LOCK || resolve('.trailer-gpu.lock'), staleMs = 9 * 60_000 } = {}) {
  for (;;) {
    try {
      mkdirSync(dirname(dir), { recursive: true });
      mkdirSync(dir);
      writeFileSync(`${dir}/owner`, `${owner} pid=${process.pid}\n`);
      break;
    } catch {
      try {
        if (Date.now() - statSync(dir).mtimeMs > staleMs) rmSync(dir, { recursive: true, force: true });
      } catch { /* released meanwhile */ }
      await new Promise((r) => setTimeout(r, 2000));
    }
  }
  const beat = setInterval(() => { try { const t = new Date(); utimesSync(dir, t, t); } catch {} }, 20_000);
  try {
    return await fn();
  } finally {
    clearInterval(beat);
    rmSync(dir, { recursive: true, force: true });
  }
}
