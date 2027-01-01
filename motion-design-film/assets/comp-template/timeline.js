/* timeline.js — THE EDIT. A 120-second motion-design film about a product or an idea.
 *
 * Works with ZERO footage: every scene is pure motion graphics (type, shapes, mock UI,
 * charts, people as emoji avatars). If you do have footage — a screen capture of the
 * product, a game, photos turned into clips — name it in CLIPS and it appears inside the
 * mock windows/phone instead of the mock UI.
 *
 * Story spine (the classic one that works for products, apps, services, research, ideas):
 *   0–8    HOOK      a question the viewer feels in their gut
 *   8      NAME      logo slam on the first musical impact
 *   8–20   PROBLEM   the messy "before": chaos of notifications/tasks/noise, a counter of pain
 *   20–24  TURN      the chaos collapses into one point → "there is a better way"
 *   24–40  HOW       three numbered steps along a drawn line, each with a mock screen
 *   40–56  WHAT      features: a word per beat, then a grid of tiles flipping in
 *   56–64  FEELING   one calm sentence, words highlighted by a marker (the breakdown)
 *   64     PROOF     big numbers roll in on the second impact
 *   64–88  GROWTH    a chart growing + a line, then a route across a map
 *   88–104 PEOPLE    avatars connect into a network around the product
 *   104–112 PULSE    rapid-fire words on every beat
 *   112–120 ACTION   logo, tagline, call-to-action button, URL, fade out
 *
 * Change TEXT (any language — fonts cover Latin and Cyrillic), COLORS, CLIPS, and the times.
 * Keep cuts on bars (2 s at 120 BPM) and the big hits on music impacts (8, 64, 112).
 */

const TEXT = {
  hook: ['What if', 'your day had', 'ONE CALM PLACE?'],
  name: 'ORBIT',
  tagline: 'all your plans in one calm place',
  problemTitle: 'TODAY',
  problems: [['📬', '43 unread'], ['📅', 'Meeting moved'], ['✅', 'Task overdue'], ['💬', '12 new messages'], ['📎', 'Where is that file?'], ['⏰', 'Reminder ×3'], ['📝', 'Notes in 5 apps'], ['🔔', 'Ping!'], ['📊', 'Report due'], ['🛒', 'Buy milk'], ['📞', 'Missed call'], ['🗂️', '17 tabs open']],
  painCounter: 17, painLabel: 'apps you juggle every day',
  turn: 'THERE IS A BETTER WAY',
  howTitle: 'HOW IT WORKS',
  steps: [['Collect', 'everything lands in one inbox'], ['Plan', 'drag tasks onto your week'], ['Focus', 'one thing at a time']],
  beats: ['SIMPLE', 'FAST', 'PRIVATE', 'YOURS'],
  features: [['🧠', 'Smart\ninbox'], ['📆', 'Week\nplanner'], ['🎯', 'Focus\nmode'], ['🔁', 'Habits'], ['🤝', 'Shared\nlists'], ['🌙', 'Calm\nreminders']],
  feeling: ['Less noise.', 'More of', 'what matters.'], highlight: [2, 0], // [line, word] gets the marker
  stats: [['120K', 'people'], ['4.9', 'rating'], ['2h', 'saved weekly']],
  chartTitle: 'GROWING EVERY MONTH',
  routeFrom: '🏠 Home', routeTo: '🏢 Work',
  peopleTitle: 'BETTER TOGETHER',
  people: ['👩', '👨🏽', '🧑🏻‍🦱', '👵', '👨‍💻', '👩🏾‍🎨', '🧑‍🚀', '👧'],
  pulse: ['PLAN', 'FOCUS', 'BREATHE', 'FINISH', 'SHARE', 'REST', 'GROW', 'REPEAT', 'ORBIT', '✦', 'CALM', 'CLEAR', 'DONE', 'NEXT', 'YOU', 'ORBIT'],
  cta: 'Try it free →',
  url: 'orbit.example.com',
  credits: 'Made with ♥ by Your Team · 2026',
};

// Optional footage (footage/<name>.mp4). Unset or missing → the mock UI is drawn instead.
const CLIPS = { step: ['', '', ''], feature: '', montage: [] };

const COLORS = { ink: '#0b0d1c', hero: '#ffb238', a: '#ff5e5b', b: '#3ddc97', c: '#4cc9ff', d: '#7b5cff', e: '#ff4fa3' };
const PALETTE = [COLORS.hero, COLORS.a, COLORS.b, COLORS.c, COLORS.d, COLORS.e];

CONFIG.noSubs = [[0, 4.4], [111.9, 120]]; // the giant hook and the end card already say it

// ───────────────────────────────────────────── recipe helpers
const centered = (top, size, extra = {}) => ({ position: 'absolute', left: '0', right: '0', textAlign: 'center', top: `${top}px`, fontSize: `${size}px`, ...extra });
const has = (name) => name && AVAILABLE.has(name);

/** Living brand background: soft colour blobs drifting on dark ink (seeded, deterministic). */
function blobs(L, cols = PALETTE, seedN = 5) {
  const cv = el('canvas', 'full', L);
  cv.width = 960; cv.height = 540;
  const g = cv.getContext('2d');
  const r = mulberry(seedN);
  const B = cols.map((c) => ({ c, x: r(), y: r(), s: 0.25 + r() * 0.3, sp: 0.05 + r() * 0.08, ph: r() * 6 }));
  return (t, alpha = 1) => {
    g.fillStyle = COLORS.ink;
    g.fillRect(0, 0, 960, 540);
    g.globalCompositeOperation = 'lighter';
    for (const b of B) {
      const x = (b.x + 0.18 * Math.sin(t * b.sp * 6 + b.ph)) * 960, y = (b.y + 0.18 * Math.cos(t * b.sp * 5 + b.ph)) * 540;
      const rad = b.s * 700;
      const grd = g.createRadialGradient(x, y, 0, x, y, rad);
      grd.addColorStop(0, b.c + Math.round(0x55 * alpha).toString(16).padStart(2, '0'));
      grd.addColorStop(1, b.c + '00');
      g.fillStyle = grd;
      g.fillRect(0, 0, 960, 540);
    }
    g.globalCompositeOperation = 'source-over';
  };
}

/**
 * A product window: real footage if CLIPS provides it, else an animated skeleton UI
 * (sidebar, header, rows sliding in, a progress bar filling, a check popping) — reads as
 * "software" without pretending to be a specific screen.
 */
function mockWindow(parent, x, y, w, h, clip, seedN = 1) {
  const win = css(el('div', 'win', parent), { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` });
  const bar = el('div', 'bar', win);
  ['#ff5f57', '#febc2e', '#28c840'].forEach((c) => css(el('i', '', bar), { background: c }));
  if (has(clip)) return { win, v: vid(clip, win, ''), parts: [] };
  const r = mulberry(seedN);
  const parts = [];
  const add = (cls, l, t, ww, hh, delay) => parts.push({ e: css(el('div', `sk ${cls}`, win), { left: `${l}px`, top: `${t}px`, width: `${ww}px`, height: `${hh}px` }), delay, ww });
  add('', 24, 70, w * 0.22, h - 100, 0.0); // sidebar
  add('accent', w * 0.27, 70, w * 0.3, 34, 0.1); // header
  for (let i = 0; i < 5; i++) add(['', 'mint', '', 'sky', ''][i], w * 0.27, 130 + i * ((h - 200) / 5), (w * 0.66) * (0.6 + r() * 0.4), (h - 260) / 5 * 0.7, 0.2 + i * 0.12);
  add('coral', w * 0.27, h - 50, 10, 18, 0.9); // progress bar (grows)
  return { win, v: null, parts };
}
function drawMock(m, lt) {
  if (m.v) {
    seek(m.v, lt);
    return;
  }
  m.parts.forEach((p, i) => {
    const k = ramp(lt, p.delay, p.delay + 0.5, E.outC);
    if (i === m.parts.length - 1) css(p.e, { width: `${10 + 500 * ramp(lt, 1.0, 3.5, E.ioC)}px` });
    else css(p.e, { opacity: k, transform: `translateX(${(1 - k) * 40}px)` });
  });
}

// ════════════════════════════════════════════ 0–8 HOOK
section(0, 8.2, 10, (L) => {
  const bg = blobs(L, [COLORS.d, COLORS.c, COLORS.e], 3);
  const cv = el('canvas', 'full', L);
  cv.width = W; cv.height = H;
  const q = TEXT.hook.map((s, i) => kinetic(L, s, 'h1', centered(330 + i * 140, i === 2 ? 150 : 120, i === 2 ? { color: COLORS.hero } : {})));
  const iris = css(el('div', 'full', L), { background: `radial-gradient(circle at 50% 50%, ${COLORS.hero}, ${COLORS.a} 45%, ${COLORS.d})` });
  return { bg, g: cv.getContext('2d'), q, iris, fl: el('div', 'flash', L) };
}, (c, t) => {
  c.bg(t, 0.5 + 0.5 * ramp(t, 0, 3));
  const g = c.g;
  g.clearRect(0, 0, W, H);
  const rnd = mulberry(7);
  for (let i = 0; i < 220; i++) {
    const x = rnd() * W, y0 = rnd() * H, sp = 6 + rnd() * 26;
    g.fillStyle = `rgba(255,255,255,${(0.1 + 0.5 * (0.5 + 0.5 * Math.sin(t * (1 + rnd() * 3) + i))) * ramp(t, 0, 1.5)})`;
    g.fillRect(x, (y0 - t * sp + H * 4) % H, 2, 2);
  }
  c.q.forEach((q, i) => charsIn(q.chars, t, { delay: 0.5 + i * 0.6, stagger: 0.04, y: i === 2 ? 120 : 60, s: i === 2 ? 1.6 : 1, blur: 10, ease: i === 2 ? E.back2 : E.back }));
  c.q.forEach((q) => css(q.box, { opacity: 1 - ramp(t, 5.4, 5.8, E.inC), transform: `scale(${1 + 0.06 * ramp(t, 0, 5.8)})` }));
  // iris opens into the brand colour world, pulsing on the snare roll
  const r = lerp(0, 1300, ramp(t, 5.8, 7.6, E.ioC)) * (1 + 0.04 * Math.sin(t * 25) * ramp(t, 6.5, 7.8));
  css(c.iris, { clipPath: `circle(${r}px at 50% 50%)` });
  css(c.fl, { opacity: ramp(t, 7.85, 8.0) });
});

// ════════════════════════════════════════════ 8–12 NAME (logo slam)
section(7.95, 12.1, 20, (L) => {
  const bg = blobs(L);
  const ring = css(el('div', 'abs', L), { left: '960px', top: '500px', width: '10px', height: '10px', borderRadius: '50%', border: `10px solid ${COLORS.hero}` });
  const logo = kinetic(L, TEXT.name, 'h1', centered(380, 240, { textShadow: '0 12px 50px rgba(0,0,0,.45)' }));
  const tag = css(el('div', 'lbl', L, TEXT.tagline), centered(650, 46, { color: '#ffe3a8', textTransform: 'uppercase' }));
  return { bg, ring, logo, tag, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 8;
  c.bg(t);
  css(c.fl, { opacity: 1 - ramp(lt, 0, 0.45, E.outC) });
  const rr = ramp(lt, 0.02, 1.1, E.outX);
  css(c.ring, { transform: `translate(-50%,-50%) scale(${rr * 220})`, opacity: 1 - ramp(lt, 0.2, 1.1), borderWidth: `${lerp(10, 0.2, rr)}px` });
  charsIn(c.logo.chars, lt, { stagger: 0.05, y: 0, s: 3.2, blur: 24, dur: 0.5, ease: E.outX });
  css(c.logo.box, { opacity: 1 - ramp(lt, 3.6, 4.0, E.inC), transform: `scale(${1 + 0.04 * lt})` });
  css(c.tag, { opacity: inout(lt, 0.6, 4.0, 0.4, 0.3), letterSpacing: `${lerp(0.4, 0.12, ramp(lt, 0.6, 1.4, E.outC))}em` });
});

// ════════════════════════════════════════════ 12–24 PROBLEM → TURN
section(12.0, 24.2, 30, (L) => {
  css(el('div', 'full', L), { background: 'radial-gradient(ellipse at 50% 40%, #2a2f55, #07080f)' });
  const title = kinetic(L, TEXT.problemTitle, 'h1 outline', { position: 'absolute', left: '-30px', top: '700px', fontSize: '330px' });
  const r = mulberry(11);
  const cards = TEXT.problems.map(([e, s], i) => {
    const n = el('div', 'notif', L, `<span class="e">${e}</span>${s}`);
    let x = 120 + r() * 1500, y = 80 + r() * 760;
    if (x > 1150 && y < 360) y += 360; // keep clear of the counter
    return { n, x, y, rot: (r() - 0.5) * 18, d: i * 0.32, wob: r() * 6 };
  });
  const odo = css(el('div', 'abs', L), { right: '110px', top: '90px', textAlign: 'right' });
  const od = odometer(odo, String(TEXT.painCounter).length, { fontSize: '170px', color: COLORS.a });
  css(el('div', 'lbl', odo, TEXT.painLabel), { fontSize: '40px', color: '#fff', marginTop: '8px' });
  const dot = css(el('div', 'abs', L), { left: '960px', top: '540px', width: '40px', height: '40px', borderRadius: '50%', background: COLORS.hero, boxShadow: `0 0 80px ${COLORS.hero}` });
  const turn = kinetic(L, TEXT.turn, 'h1', centered(470, 110));
  return { title, cards, odo, od, dot, turn };
}, (c, t) => {
  const lt = t - 12;
  charsIn(c.title.chars, lt, { stagger: 0.06, y: 150, blur: 10 });
  css(c.title.box, { opacity: 0.9 * (1 - ramp(lt, 7.6, 8.0)) });
  // cards pop in one by one, shake more and more, then get sucked into the centre (8–8.8 s)
  const suck = ramp(lt, 8.0, 8.8, E.inC);
  c.cards.forEach((k) => {
    const pop = ramp(lt, k.d, k.d + 0.35, E.back2);
    const shake = Math.sin(lt * 30 + k.wob) * 6 * ramp(lt, 4, 7.5);
    const x = lerp(k.x, 940, suck), y = lerp(k.y, 520, suck);
    css(k.n, { transform: `translate(${x + shake}px,${y}px) rotate(${k.rot * (1 - suck) + shake * 0.3}deg) scale(${pop * (1 - suck)})`, opacity: pop > 0 ? 1 : 0 });
  });
  css(c.odo, { opacity: inout(lt, 2.0, 8.0, 0.3, 0.3) });
  c.od.set(TEXT.painCounter * ramp(lt, 2.2, 6.5, E.outC));
  // the turn: a glowing point grows, the sentence appears
  const dk = ramp(lt, 8.6, 9.2, E.back2);
  css(c.dot, { transform: `translate(-50%,-50%) scale(${dk * (1 + 0.15 * Math.sin(lt * 6))})`, opacity: lt > 8.6 ? 1 - ramp(lt, 11.4, 12.0) : 0 });
  charsIn(c.turn.chars, lt, { delay: 9.1, stagger: 0.03, y: 0, s: 0.5, blur: 14, ease: E.outX, dur: 0.5 });
  css(c.turn.box, { opacity: 1 - ramp(lt, 11.5, 12.1), transform: `translateY(${-90 * ramp(lt, 9.1, 9.6, E.outC)}px)` });
});

// ════════════════════════════════════════════ 24–40 HOW (three steps)
section(24.0, 40.2, 40, (L) => {
  const bg = blobs(L, [COLORS.c, COLORS.d, COLORS.b], 9);
  const title = kinetic(L, TEXT.howTitle, 'h2', { position: 'absolute', left: '100px', top: '70px', fontSize: '60px', color: COLORS.hero });
  const svg = el('div', 'full', L);
  svg.innerHTML = '<svg width="1920" height="1080"><path id="p" d="M 240 230 C 700 230, 600 230, 960 230 S 1300 230, 1680 230" fill="none" stroke="#ffffff55" stroke-width="6" stroke-dasharray="1500"/></svg>';
  const nums = TEXT.steps.map((_, i) => css(el('div', 'stepnum', L, String(i + 1)), { left: `${240 + i * 720 - 60}px`, top: '170px' }));
  const labels = TEXT.steps.map(([a, b], i) => css(el('div', '', L, `<div class="h2" style="font-size:52px">${a}</div><div class="lbl" style="font-size:30px;color:#ffffffcc;margin-top:8px">${b}</div>`), { position: 'absolute', left: `${240 + i * 720 - 200}px`, width: '400px', textAlign: 'center', top: '310px' }));
  const mocks = TEXT.steps.map((_, i) => mockWindow(L, 260, 420, 1400, 500, CLIPS.step[i], 20 + i)); // ends above the subtitles
  return { bg, title, path: svg.querySelector('#p'), nums, labels, mocks };
}, (c, t) => {
  const lt = t - 24;
  c.bg(t);
  charsIn(c.title.chars, lt, { stagger: 0.03, y: 40 });
  c.path.style.strokeDashoffset = `${(1 - ramp(lt, 0.3, 11, E.lin)) * 1500}`;
  c.nums.forEach((n, i) => {
    const a = 0.4 + i * 5.2;
    const k = ramp(lt, a, a + 0.45, E.back2);
    const active = lt >= a && lt < a + 5.2;
    css(n, { transform: `scale(${k * (active ? 1.12 : 0.9)})`, background: active ? COLORS.hero : '#ffffff', opacity: k });
    css(c.labels[i], { opacity: ramp(lt, a + 0.2, a + 0.6) * (active ? 1 : 0.45), transform: `translateY(${(1 - ramp(lt, a + 0.2, a + 0.6, E.outC)) * 30}px)` });
    const m = c.mocks[i];
    const mk = active ? ramp(lt, a + 0.3, a + 1.0, E.outX) : 0;
    const out = ramp(lt, a + 4.8, a + 5.2, E.inC);
    css(m.win, { display: active ? 'block' : 'none', transform: `translateY(${(1 - mk) * 500 - out * 80}px) rotateX(${8 - 8 * mk}deg)`, opacity: 1 - out });
    if (active) drawMock(m, lt - a);
  });
});

// ════════════════════════════════════════════ 40–56 WHAT (beats + feature tiles)
section(40.0, 56.2, 50, (L) => {
  const bg = blobs(L, [COLORS.e, COLORS.hero, COLORS.d], 13);
  const words = TEXT.beats.map((w, i) => css(el('div', 'h1', L, w), centered(400, 200, { color: i % 2 ? COLORS.hero : '#fff', textShadow: '0 10px 60px rgba(0,0,0,.4)' })));
  const tiles = TEXT.features.map(([e, s], i) => css(el('div', 'tile', L, `<span class="e">${e}</span><div class="t">${s.replace('\n', '<br>')}</div>`), { left: `${230 + (i % 3) * 500}px`, top: `${190 + Math.floor(i / 3) * 330}px`, background: `linear-gradient(135deg, ${PALETTE[i % 6]}, ${PALETTE[(i + 2) % 6]})` }));
  return { bg, words, tiles };
}, (c, t) => {
  const lt = t - 40;
  c.bg(t);
  // 0–4 s: one word per beat (0.5 s), twice through
  c.words.forEach((w, i) => {
    let o = 0, s = 1;
    for (const rep of [0, 2]) {
      const a = rep + i * 0.5;
      if (lt >= a && lt < a + 0.5) {
        o = 1;
        s = lerp(1.35, 1, ramp(lt, a, a + 0.18, E.outX));
      }
    }
    css(w, { opacity: o, transform: `scale(${s})` });
  });
  // 4–16 s: tiles flip in, then each one "lights up" in turn
  c.tiles.forEach((tile, i) => {
    const a = 4.2 + i * 0.18;
    const k = ramp(lt, a, a + 0.6, E.back);
    const hl = 7 + i * 1.2;
    const lit = lt >= hl && lt < hl + 1.2 ? ramp(lt, hl, hl + 0.2, E.outC) * (1 - ramp(lt, hl + 1.0, hl + 1.2)) : 0;
    css(tile, { opacity: lt > a ? 1 - ramp(lt, 15.6, 16.1) : 0, transform: `perspective(1200px) rotateY(${(1 - k) * 90}deg) scale(${1 + 0.08 * lit}) translateY(${-14 * lit}px)`, boxShadow: `0 30px 70px rgba(0,0,0,.35), 0 0 0 ${8 * lit}px #fff` });
  });
});

// ════════════════════════════════════════════ 56–64 FEELING (the breakdown)
section(56.0, 64.1, 60, (L) => {
  const bg = blobs(L, [COLORS.d, COLORS.c], 21);
  const lines = TEXT.feeling.map((s, i) => kinetic(L, s, 'h1', centered(290 + i * 170, 140, { position: 'absolute', isolation: 'isolate' })));
  const [hlLine, hlWord] = TEXT.highlight;
  const word = lines[hlLine].box.children[hlWord * 2];
  const marker = el('div', 'marker', word);
  css(word, { position: 'relative' });
  css(marker, { left: '-0.08em', right: '-0.08em', bottom: '0.06em' });
  return { bg, lines, marker, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 56;
  c.bg(t, 0.6);
  c.lines.forEach((ln, i) => charsIn(ln.chars, lt, { delay: 0.3 + i * 1.3, stagger: 0.035, y: 30, blur: 12, dur: 0.7, ease: E.outC }));
  css(c.marker, { transform: `scaleX(${ramp(lt, 4.4, 5.2, E.ioC)})` });
  c.lines.forEach((ln) => css(ln.box, { transform: `scale(${1 + 0.03 * ramp(lt, 0, 8)})`, opacity: 1 - ramp(lt, 7.4, 7.9) }));
  css(c.fl, { opacity: ramp(lt, 7.85, 8.0) });
});

// ════════════════════════════════════════════ 64–76 PROOF (numbers) + chart
section(63.95, 76.1, 70, (L) => {
  const bg = blobs(L, PALETTE, 31);
  const stats = TEXT.stats.map(([n, s], i) => css(el('div', 'abs', L, `<div class="h1" data-fit="520" style="font-size:170px;color:${PALETTE[i]}">${n}</div><div class="lbl" style="font-size:44px;letter-spacing:.12em;text-transform:uppercase">${s}</div>`), { left: `${130 + i * 600}px`, width: '540px', top: '340px', textShadow: '0 8px 30px rgba(0,0,0,.4)' }));
  const title = kinetic(L, TEXT.chartTitle, 'h2', { position: 'absolute', left: '160px', top: '110px', fontSize: '56px' });
  const bars = [];
  const r = mulberry(4);
  for (let i = 0; i < 12; i++) bars.push({ e: css(el('div', 'abs', L), { left: `${160 + i * 132}px`, bottom: '150px', width: '96px', borderRadius: '14px 14px 4px 4px', background: `linear-gradient(${PALETTE[i % 6]}, ${PALETTE[(i + 1) % 6]})`, transformOrigin: '50% 100%' }), h: 120 + i * 48 + r() * 60 });
  const svg = el('div', 'full', L);
  const pts = bars.map((b, i) => `${208 + i * 132},${930 - b.h - 40}`).join(' L ');
  svg.innerHTML = `<svg width="1920" height="1080"><path id="ln" d="M ${pts}" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="3000"/></svg>`;
  return { bg, stats, title, bars, ln: svg.querySelector('#ln'), svg, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 64;
  c.bg(t);
  css(c.fl, { opacity: 1 - ramp(lt, 0.05, 0.5, E.outC) });
  c.stats.forEach((b, i) => {
    const k = ramp(lt, 0.15 + i * 0.3, 0.65 + i * 0.3, E.back2);
    css(b, { opacity: clamp(k * 2) * (1 - ramp(lt, 4.6, 5.0)), transform: `translateY(${(1 - k) * 140}px) scale(${0.8 + 0.2 * k})` });
  });
  charsIn(c.title.chars, lt, { delay: 5.0, stagger: 0.025, y: 40 });
  c.bars.forEach((b, i) => {
    const k = ramp(lt, 5.3 + i * 0.12, 6.0 + i * 0.12, E.back);
    css(b.e, { height: `${b.h}px`, transform: `scaleY(${k})` });
  });
  c.ln.style.strokeDashoffset = `${(1 - ramp(lt, 6.4, 9.0, E.ioC)) * 3000}`;
  css(c.svg, { opacity: lt > 6.3 ? 1 : 0 });
});

// ════════════════════════════════════════════ 76–88 a journey (route across a map)
section(76.0, 88.1, 80, (L) => {
  const bg = blobs(L, [COLORS.b, COLORS.c], 41);
  const grid = css(el('div', 'full', L), { background: 'repeating-linear-gradient(0deg, rgba(255,255,255,.06) 0 2px, transparent 2px 90px), repeating-linear-gradient(90deg, rgba(255,255,255,.06) 0 2px, transparent 2px 90px)' });
  const svg = el('div', 'full', L);
  svg.innerHTML = '<svg width="1920" height="1080"><path id="r" d="M 300 800 C 600 300, 1000 950, 1250 520 S 1650 300, 1700 260" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-dasharray="2400"/></svg>';
  const runner = css(el('div', 'abs', L, '🚀'), { fontSize: '90px', left: '0', top: '0' });
  const a = css(el('div', 'chip', L, TEXT.routeFrom), { left: '200px', top: '840px' });
  const b = css(el('div', 'chip', L, TEXT.routeTo), { left: '1600px', top: '170px' });
  return { bg, grid, path: svg.querySelector('#r'), runner, a, b };
}, (c, t) => {
  const lt = t - 76;
  c.bg(t, 0.7);
  const k = ramp(lt, 0.6, 9.5, E.ioC);
  c.path.style.strokeDashoffset = `${(1 - k) * 2400}`;
  const L2 = c.path.getTotalLength();
  const p = c.path.getPointAtLength(k * L2), q = c.path.getPointAtLength(Math.min(L2, k * L2 + 4));
  css(c.runner, { transform: `translate(${p.x - 45}px,${p.y - 55}px) rotate(${(Math.atan2(q.y - p.y, q.x - p.x) * 180) / Math.PI + 45}deg)`, opacity: inout(lt, 0.5, 11.8, 0.3, 0.3) });
  css(c.a, { opacity: inout(lt, 0.4, 11.8, 0.3, 0.3) });
  css(c.b, { opacity: inout(lt, 9.2, 11.8, 0.2, 0.3), transform: `scale(${ramp(lt, 9.2, 9.6, E.back2)})` });
  css(c.grid, { transform: `scale(${1.1 - 0.08 * ramp(lt, 0, 12)})` });
});

// ════════════════════════════════════════════ 88–104 PEOPLE (network)
section(88.0, 104.1, 90, (L) => {
  const bg = blobs(L, [COLORS.hero, COLORS.e, COLORS.d], 51);
  const title = kinetic(L, TEXT.peopleTitle, 'h1', centered(70, 100));
  const hub = css(el('div', 'h1', L, TEXT.name), { position: 'absolute', left: '960px', top: '560px', fontSize: '80px', padding: '30px 50px', borderRadius: '999px', background: '#fff', color: COLORS.ink, transform: 'translate(-50%,-50%)', boxShadow: '0 20px 60px rgba(0,0,0,.4)' });
  const svg = el('div', 'full', L);
  const N = TEXT.people.length;
  const pos = TEXT.people.map((_, i) => ({ x: 960 + Math.cos((i / N) * Math.PI * 2 - Math.PI / 2) * 620, y: 580 + Math.sin((i / N) * Math.PI * 2 - Math.PI / 2) * 330 }));
  svg.innerHTML = `<svg width="1920" height="1080">${pos.map((p, i) => `<line id="l${i}" x1="960" y1="560" x2="${p.x}" y2="${p.y}" stroke="#ffffffaa" stroke-width="5" stroke-dasharray="800"/>`).join('')}</svg>`;
  const av = TEXT.people.map((e, i) => css(el('div', 'avatar', L, e), { left: `${pos[i].x - 55}px`, top: `${pos[i].y - 55}px`, borderColor: PALETTE[i % 6] }));
  const pulses = pos.map(() => css(el('div', 'abs', L), { width: '22px', height: '22px', borderRadius: '50%', background: COLORS.hero, boxShadow: `0 0 20px ${COLORS.hero}` }));
  return { bg, title, hub, svg, pos, av, pulses };
}, (c, t) => {
  const lt = t - 88;
  c.bg(t);
  charsIn(c.title.chars, lt, { stagger: 0.03, y: 50, blur: 8 });
  css(c.hub, { transform: `translate(-50%,-50%) scale(${ramp(lt, 0.4, 0.9, E.back2) * (1 + 0.03 * Math.sin(lt * 4))})` });
  c.av.forEach((a, i) => {
    const s = 1.0 + i * 0.35;
    const k = ramp(lt, s, s + 0.45, E.back2);
    css(a, { transform: `scale(${k})`, opacity: k > 0 ? 1 : 0 });
    const ln = c.svg.querySelector(`#l${i}`);
    ln.style.strokeDashoffset = `${(1 - ramp(lt, s + 0.2, s + 0.9, E.outC)) * 800}`;
    // a data pulse travels from each person to the hub, forever
    const ph = ((lt - s - 1) * 0.6 + i * 0.13) % 1;
    const p = c.pos[i];
    css(c.pulses[i], { opacity: lt > s + 1 ? 1 : 0, transform: `translate(${lerp(p.x, 960, ph) - 11}px,${lerp(p.y, 560, ph) - 11}px)` });
  });
  css(c.svg, { opacity: 1 });
});

// ════════════════════════════════════════════ 104–112 PULSE (a word per beat)
section(104.0, 112.05, 100, (L) => {
  const bgs = PALETTE.map((col) => css(el('div', 'full', L), { background: col }));
  const word = css(el('div', 'h1', L, ''), centered(420, 230, { color: COLORS.ink }));
  return { bgs, word, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 104;
  const i = Math.min(TEXT.pulse.length - 1, Math.floor(lt / 0.5));
  c.bgs.forEach((b, j) => css(b, { display: j === i % c.bgs.length ? 'block' : 'none' }));
  c.word.textContent = TEXT.pulse[i];
  css(c.word, { transform: `scale(${lerp(1.25, 1, ramp(lt % 0.5, 0, 0.2, E.outX))}) rotate(${(i % 2 ? 1 : -1) * 2}deg)` });
  css(c.fl, { opacity: ramp(lt, 7.85, 8.0) });
});

// ════════════════════════════════════════════ 112–120 ACTION (end card)
section(111.95, 120.1, 110, (L) => {
  const bg = blobs(L);
  const logo = kinetic(L, TEXT.name, 'h1', centered(260, 220, { textShadow: '0 12px 60px rgba(0,0,0,.5)' }));
  const tag = kinetic(L, TEXT.tagline, 'h2', centered(520, 50, { color: COLORS.hero }));
  const cta = css(el('div', 'cta', L, TEXT.cta), { left: '50%', top: '640px' });
  const url = css(el('div', 'lbl', L, TEXT.url), centered(790, 40, { color: '#ffffffcc' }));
  const by = css(el('div', 'lbl', L, TEXT.credits), centered(990, 28, { color: '#ffffff88' }));
  const black = css(el('div', 'full', L), { background: '#000' });
  return { bg, logo, tag, cta, url, by, black, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 112;
  c.bg(t);
  css(c.fl, { opacity: 1 - ramp(lt, 0.05, 0.6, E.outC) });
  charsIn(c.logo.chars, lt, { delay: 0.3, stagger: 0.05, y: 120, s: 0.6, blur: 10, ease: E.back2, dur: 0.6 });
  charsIn(c.tag.chars, lt, { delay: 1.3, stagger: 0.02, y: 30, dur: 0.4 });
  const ck = ramp(lt, 2.2, 2.7, E.back2);
  css(c.cta, { opacity: clamp(ck * 2), transform: `translateX(-50%) scale(${(0.6 + 0.4 * ck) * (1 + 0.03 * Math.sin(lt * 5) * ramp(lt, 3, 4))})` });
  css(c.url, { opacity: ramp(lt, 3.0, 3.5) });
  css(c.by, { opacity: ramp(lt, 3.6, 4.2) });
  css(c.black, { opacity: ramp(lt, 6.6, 8.0, E.inQ) });
});
