/* Trailer compositor engine — deterministic motion graphics in plain DOM.
 *
 * Every frame is a pure function of time: renderAt(t) positions everything for time t,
 * seeks every visible clip to the matching frame and resolves when the frame is ready.
 * No CSS animations, no setTimeout-driven motion — so frames can be rendered in any
 * order, at any speed, and always come out identical (that is what makes render.mjs work).
 *
 * timeline.js (loaded after this file) calls section(t0, t1, z, build, draw) for each
 * piece of the edit. Everything you need there is global:
 *   E (easings) · ramp · inout · lerp · clamp · mulberry (seeded random)
 *   el · css · bgGradient · vid · seek · kinetic · charsIn · charsOut · odometer · show
 */
'use strict';

const FPS = 30;
const W = 1920;
const H = 1080;
const CONFIG = { noSubs: [], grain: 0.06 }; // timeline.js may change these

// ───────────────────────────────────────────── math
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const E = {
  lin: (t) => t,
  outQ: (t) => 1 - (1 - t) * (1 - t),
  inQ: (t) => t * t,
  outC: (t) => 1 - Math.pow(1 - t, 3),
  inC: (t) => t * t * t,
  ioC: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  outX: (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
  inX: (t) => (t <= 0 ? 0 : Math.pow(2, 10 * t - 10)),
  back: (t) => 1 + 2.70158 * Math.pow(t - 1, 3) + 1.70158 * Math.pow(t - 1, 2),
  back2: (t) => 1 + 3.6 * Math.pow(t - 1, 3) + 2.6 * Math.pow(t - 1, 2),
  elastic: (t) => (t <= 0 ? 0 : t >= 1 ? 1 : Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1),
};
/** 0→1 over [a, b] with an easing. */
const ramp = (t, a, b, ease = E.lin) => ease(clamp((t - a) / (b - a)));
/** In over `fin`, hold, out over `fout`: the envelope of almost every on-screen element. */
const inout = (t, a, b, fin = 0.4, fout = 0.4, ein = E.outC, eout = E.inC) => Math.min(ramp(t, a, a + fin, ein), 1 - ramp(t, b - fout, b, eout));
/** Seeded random: same numbers every frame → particles don't flicker. */
function mulberry(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ───────────────────────────────────────────── DOM
const stage = document.getElementById('stage');
function el(tag, cls, parent, html) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html !== undefined) e.innerHTML = html;
  (parent || stage).appendChild(e);
  return e;
}
function css(e, o) {
  for (const k in o) e.style[k] = o[k];
  return e;
}
function bgGradient(L, a, b) {
  const g = el('div', 'full', L);
  g.style.background = `radial-gradient(ellipse at 50% 40%, ${a}, ${b})`;
  return g;
}

// ───────────────────────────────────────────── video
const AVAILABLE = new Set(window.__clips || []);
const pending = [];
/** A clip from footage/<name>.mp4 — or a labelled placeholder while it isn't shot yet. */
function vid(name, parent, cls = 'full') {
  if (!AVAILABLE.has(name)) {
    const ph = el('div', cls, parent, `<div style="position:absolute;inset:0;display:grid;place-items:center;background:linear-gradient(135deg,#223,#446);font:700 40px sans-serif;color:#fff8">${name}</div>`);
    ph.__missing = true;
    return ph;
  }
  const v = el('video', cls, parent);
  v.src = `../footage/${name}.mp4`;
  v.muted = true;
  v.preload = 'auto';
  v.playsInline = true;
  return v;
}
/** Put a clip on the frame at `sec` seconds; renderAt waits for all seeks of the frame. */
function seek(v, sec) {
  if (!v || v.__missing) return;
  const d = isFinite(v.duration) ? v.duration : 999;
  const target = clamp(Math.floor(sec * FPS) / FPS + 0.5 / FPS, 0, Math.max(0, d - 0.5 / FPS));
  if (Math.abs(v.currentTime - target) < 0.004 && v.readyState >= 2) return;
  pending.push(new Promise((res) => {
    let done = false;
    const fin = () => {
      if (done) return;
      done = true;
      v.removeEventListener('seeked', fin);
      res();
    };
    v.addEventListener('seeked', fin);
    setTimeout(fin, 1500);
    v.currentTime = target;
  }));
}
/**
 * Show clip v only while local time lt is in [a, b), playing from `off` seconds into the
 * clip. Returns progress 0..1 inside the window (0 when hidden) — handy for Ken Burns.
 */
function show(v, lt, a, b, off = 0) {
  const on = lt >= a && lt < b;
  css(v, { display: on ? 'block' : 'none' });
  if (on) seek(v, lt - a + off);
  return on ? (lt - a) / (b - a) : 0;
}

// ───────────────────────────────────────────── kinetic type
/** Split text into per-letter spans (words kept together). */
function kinetic(parent, text, cls, style = {}) {
  const box = el('div', cls, parent);
  css(box, style);
  box.dataset.fit = style.maxWidth || String(W - 160); // never wider than the frame minus margins
  const chars = [];
  for (const word of text.split(' ')) {
    const w = el('span', '', box);
    w.style.display = 'inline-block';
    w.style.whiteSpace = 'nowrap';
    for (const ch of [...word]) chars.push(el('span', 'ch', w, ch));
    el('span', '', box, ' ');
  }
  return { box, chars };
}
/** Letters fly in one by one. y/s/r/blur describe where they come FROM. */
function charsIn(chars, lt, { delay = 0, stagger = 0.035, dur = 0.55, y = 80, s = 1, r = 0, blur = 0, ease = E.back } = {}) {
  chars.forEach((c, i) => {
    const a = delay + i * stagger;
    const k = ramp(lt, a, a + dur, ease);
    c.style.transform = `translateY(${(1 - k) * y}px) scale(${lerp(s, 1, k)}) rotate(${(1 - k) * r}deg)`;
    c.style.opacity = clamp(ramp(lt, a, a + dur * 0.5));
    c.style.filter = blur ? `blur(${(1 - k) * blur}px)` : '';
  });
}
function charsOut(chars, lt, { delay = 0, stagger = 0.02, dur = 0.35, y = -60 } = {}) {
  chars.forEach((c, i) => {
    const k = ramp(lt, delay + i * stagger, delay + i * stagger + dur, E.inC);
    if (k <= 0) return;
    c.style.transform = `translateY(${k * y}px) scale(${1 - 0.3 * k})`;
    c.style.opacity = 1 - k;
  });
}

// ───────────────────────────────────────────── rolling counter
function odometer(parent, digits, style) {
  const box = el('div', 'odo h1', parent);
  css(box, style || {});
  const cols = [];
  for (let i = 0; i < digits; i++) {
    const c = el('div', 'col', box);
    for (let d = 0; d <= 10; d++) el('span', '', c, String(d % 10));
    cols.push(c);
  }
  return {
    box,
    set(v) {
      v = Math.max(0, v);
      for (let i = 0; i < digits; i++) {
        const p = Math.pow(10, digits - 1 - i);
        const whole = Math.floor(v / p);
        let pos = whole % 10;
        if (i === digits - 1) pos += v / p - whole;
        else {
          const lower = (v % p) / p;
          if (lower > 0.9) pos += (lower - 0.9) * 10; // carry rolls in with the last 10 %
        }
        cols[i].style.transform = `translateY(${-pos}em)`;
        cols[i].style.opacity = whole === 0 && i < digits - 1 ? 0 : 1;
      }
    },
  };
}

// ───────────────────────────────────────────── sections
const sections = [];
/**
 * A piece of the edit, alive in [t0, t1). build(L) creates its DOM once inside layer L
 * and returns a context; draw(ctx, t) positions everything for global time t.
 * Overlap neighbouring sections by ~0.1 s so cuts never show an empty frame.
 */
function section(t0, t1, z, build, draw) {
  const L = el('div', 'layer', stage);
  L.style.zIndex = z;
  sections.push({ t0, t1, L, ctx: build(L) || {}, draw });
}

// ───────────────────────────────────────────── subtitles, vignette, grain
const overlay = el('div', 'layer', stage); // `top` would clash with window.top
overlay.style.zIndex = 1000;
overlay.style.display = 'block';
const subBox = el('div', 'sub', overlay);
el('div', 'vign', overlay);
const grainCv = el('canvas', 'grain', overlay);
grainCv.width = 480;
grainCv.height = 270;
const gg = grainCv.getContext('2d');
let SUBS = [];

function drawSubs(t) {
  if (CONFIG.noSubs.some(([a, b]) => t >= a && t < b)) {
    subBox.style.opacity = 0;
    return;
  }
  let line = null;
  for (const s of SUBS) if (t >= s.start - 0.05 && t <= s.end + 0.35) line = s;
  if (!line) {
    subBox.style.opacity = 0;
    return;
  }
  const words = line.words;
  let i0 = 0;
  for (let i = 0; i < line.chunks.length; i++) if (t >= line.start + words[line.chunks[i]].t - 0.05) i0 = i;
  const from = line.chunks[i0];
  const to = i0 + 1 < line.chunks.length ? line.chunks[i0 + 1] : words.length;
  let html = '';
  for (let i = from; i < to; i++) {
    const w = words[i];
    const st = line.start + w.t;
    html += `<span class="${t >= st + w.d ? 'w on' : t >= st ? 'w now' : 'w'}">${w.w}</span> `;
  }
  if (subBox.__h !== html) {
    subBox.innerHTML = html;
    subBox.__h = html;
  }
  subBox.style.opacity = clamp((t - (line.start - 0.05)) / 0.15) * (1 - clamp((t - line.end - 0.2) / 0.15));
}

function drawGrain(t) {
  grainCv.style.opacity = CONFIG.grain;
  if (!CONFIG.grain) return;
  const img = gg.createImageData(480, 270);
  const rnd = mulberry(Math.floor(t * FPS) + 1);
  for (let i = 0; i < img.data.length; i += 4) {
    const v = rnd() * 255;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
    img.data[i + 3] = 255;
  }
  gg.putImageData(img, 0, 0);
}

// ───────────────────────────────────────────── public API (used by render.mjs)
/**
 * Auto-fit: elements with data-fit="<px>" shrink their font so the text fits that width.
 * Measured once, after web fonts are loaded (sizes depend on the real font).
 */
function fitAll() {
  if (document.fonts.status !== 'loaded') return;
  for (const e of document.querySelectorAll('[data-fit]')) {
    if (e.__fitted) continue;
    const max = +e.dataset.fit;
    const prevDisplay = e.style.display;
    const layer = e.closest('.layer');
    const prevLayer = layer ? layer.style.display : '';
    if (layer) layer.style.display = 'block';
    e.style.display = 'inline-block';
    e.style.width = 'auto';
    const w = e.scrollWidth;
    e.style.display = prevDisplay;
    e.style.width = '';
    if (layer) layer.style.display = prevLayer;
    if (w > max) e.style.fontSize = `${parseFloat(getComputedStyle(e).fontSize) * (max / w) * 0.98}px`;
    e.__fitted = true;
  }
}

window.renderAt = async function (t) {
  pending.length = 0;
  fitAll();
  for (const s of sections) {
    const on = t >= s.t0 && t < s.t1;
    if (on) {
      if (s.L.style.display !== 'block') s.L.style.display = 'block';
      s.draw(s.ctx, t);
    } else if (s.L.style.display !== 'none') s.L.style.display = 'none';
  }
  drawSubs(t);
  drawGrain(t);
  await Promise.all(pending);
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  return true;
};

/** Subtitle lines from vo/subs.json → chunks short enough for one line on screen. */
window.loadSubs = function (lines) {
  SUBS = lines.map((ln) => {
    const chunks = [0];
    let len = 0;
    ln.words.forEach((w, i) => {
      len += w.w.length + 1;
      if (i + 1 < ln.words.length && (len > 34 || (/[.!?…—:]$/.test(w.w) && len > 14))) {
        chunks.push(i + 1);
        len = 0;
      }
    });
    const last = ln.words[ln.words.length - 1];
    return { start: ln.start, end: ln.start + last.t + last.d, words: ln.words, chunks };
  });
};

window.compReady = new Promise((resolve) => {
  window.addEventListener('load', async () => {
    await document.fonts.ready;
    const vids = [...document.querySelectorAll('video')];
    await Promise.all(vids.map((v) => (v.readyState >= 1 ? 1 : new Promise((r) => {
      v.addEventListener('loadedmetadata', r, { once: true });
      setTimeout(r, 8000);
    }))));
    resolve(vids.length);
  });
});
