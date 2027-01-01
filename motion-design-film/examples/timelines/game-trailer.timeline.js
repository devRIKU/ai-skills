/* Alternative timeline: a GAME TRAILER built around captured gameplay (copy over comp/timeline.js).
 * 120 seconds on a 120 BPM grid (bar = 2 s).
 *
 * Copy, then change three things:
 *   1. TEXT  — titles, chapter words, chips, end card (any language; fonts cover Latin + Cyrillic)
 *   2. CLIPS — which footage/<name>.mp4 goes where (missing clips render as labelled placeholders)
 *   3. Section times — keep cuts on bars (even seconds) and the big hits on music impacts
 *
 * Recipes used below (mix them, re-time them, invent new ones):
 *   intro      dark particles + kinetic question + iris reveal + flash cuts on the snare roll
 *   slam       white flash + shockwave ring + logo letters from huge/blurred to 1:1
 *   chapter    giant chapter word, kicker line, clip with slow push-in, chips popping in
 *   card       UI capture on a 3D-tilted rounded card over a grid background
 *   stats      odometer counter rolling to a number
 *   words      one word per beat over a clip, colour bars wipe to the next section
 *   trio       three cards rising with a stagger (product showcase)
 *   quick4     four 2-s shots with a caption each (breakdown)
 *   route      SVG route drawing + an emoji vehicle along a Bézier curve
 *   montage    16 half-second cuts on the beat
 *   endcard    blocks rising + logo + tagline + credits + URL, fade to black
 */

const TEXT = {
  question: ['What if', 'you had', 'A WHOLE CITY?'],
  notA: 'NOT A PICTURE.',
  notB: 'NOT A CARTOON.',
  logo: 'MY GAME',
  tagline: 'a game we made ourselves',
  ch1: 'BUILD', ch1kicker: '01 · BUILD YOUR CITY', counter: 1600, counterLabel: 'homes in one click',
  cardTitle: 'CITY BUILDER', cardChips: [['🏠', 'up to 1600 homes'], ['🏟️', 'stadiums'], ['🏪', 'shops'], ['🌆', 'new districts']],
  words: ['SCHOOLS', 'SHOPS', 'STADIUMS', 'PARKS'],
  ch2: 'LIVE', ch2kicker: '02 · LIFE IN THE CITY', ch2chips: [['👩', 'Mom'], ['👧', 'Sonya'], ['🐱', 'ten cats!']],
  ch3: 'DRIVE', ch3kicker: '03 · REAL CARS',
  trio: [['NEW CAR 1', 'detail'], ['NEW CAR 2', 'detail'], ['NEW CAR 3', 'detail']],
  quick: ['DAY AND NIGHT', 'IN THE RAIN', 'IN THE SNOW', 'AND IN THE FROST'],
  ch4: 'TRAVEL', stats: [['25', 'REGIONS'], ['15', 'CITIES'], ['400', 'KM OF ROADS']],
  routeFrom: '🏙️ Home', routeTo: '🏝️ Far away',
  ch5: 'PLAY WITH FRIENDS',
  endTag: 'BUILD · LIVE · TRAVEL',
  credits: 'Idea and game — Your Name · 2026',
  url: 'your-game.example.com',
};

const CLIPS = {
  introNight: 'city_night', flashes: ['city_sunset', 'city_grow', 'aerial', 'city_night'],
  grow: 'city_grow', builderUI: 'builder_ui', sunset: 'city_sunset', aerial: 'aerial',
  walk: 'walk_family', drive: 'drive', trio: ['car1', 'car2', 'car3'],
  quick: ['city_night', 'rain', 'snow', 'frost'], map: 'map', road: 'highway',
  takeoff: 'takeoff', far: 'destination', friends: 'friends',
  montage: ['city_grow', 'drive', 'destination', 'city_night', 'highway', 'walk_family', 'city_sunset', 'snow', 'takeoff', 'aerial', 'friends', 'rain', 'builder_ui', 'drive', 'city_sunset', 'destination'],
  end: 'city_sunset',
};

CONFIG.noSubs = [[0, 3.8], [111.9, 120]]; // big on-screen text already says it — keep subtitles off

const COLORS = ['#ffb238', '#ff5e5b', '#3ddc97', '#4cc9ff', '#7b5cff', '#ff4fa3'];
const centered = (top, size, extra = {}) => ({ position: 'absolute', left: '0', right: '0', textAlign: 'center', top: `${top}px`, fontSize: `${size}px`, ...extra });

// ── 0–8 intro: city lights in the dark, the question, iris reveal, flash cuts on the snare roll
section(0, 8.2, 10, (L) => {
  bgGradient(L, '#1b2350', '#05060f');
  const cv = el('canvas', 'full', L);
  cv.width = W; cv.height = H;
  const v = vid(CLIPS.introNight, L);
  css(v, { opacity: 0 });
  const q = TEXT.question.map((s, i) => kinetic(L, s, 'h1', centered(330 + i * 140, i === 2 ? 150 : 120, i === 2 ? { color: '#ffb238' } : {})));
  const flashes = CLIPS.flashes.map((n) => css(vid(n, L), { opacity: 0 }));
  const nA = kinetic(L, TEXT.notA, 'h1', centered(420, 130));
  const nB = kinetic(L, TEXT.notB, 'h1 outline', centered(560, 130));
  return { g: cv.getContext('2d'), v, q, flashes, nA, nB, fl: el('div', 'flash', L) };
}, (c, t) => {
  const g = c.g;
  g.clearRect(0, 0, W, H);
  const rnd = mulberry(7);
  for (let i = 0; i < 260; i++) {
    const x = rnd() * W, y0 = rnd() * H, sp = 6 + rnd() * 26, sz = 1 + rnd() * 3;
    const tw = 0.45 + 0.55 * Math.sin(t * (1 + rnd() * 3) + i);
    g.fillStyle = `rgba(255,210,120,${0.15 + 0.6 * tw * ramp(t, 0, 1.5)})`;
    g.fillRect(x, (y0 - t * sp + H * 4) % H, sz, sz);
  }
  c.q.forEach((q, i) => charsIn(q.chars, t, { delay: 0.5 + i * 0.6, stagger: 0.04, y: i === 2 ? 120 : 60, s: i === 2 ? 1.6 : 1, blur: 10, ease: i === 2 ? E.back2 : E.back }));
  const qo = 1 - ramp(t, 3.55, 3.9, E.inC);
  c.q.forEach((q) => css(q.box, { opacity: qo, transform: `scale(${1 + 0.06 * ramp(t, 0, 3.9)})` }));
  seek(c.v, t - 3.6);
  css(c.v, { opacity: ramp(t, 3.6, 4.0), clipPath: `circle(${lerp(0, 1300, ramp(t, 3.6, 5.8, E.ioC))}px at 50% 52%)`, transform: `scale(${1.25 - 0.15 * ramp(t, 3.6, 6)})` });
  for (const [k, d] of [[c.nA, 3.95], [c.nB, 4.6]]) {
    css(k.box, { display: t >= 3.9 && t < 6.2 ? 'block' : 'none' });
    charsIn(k.chars, t, { delay: d, stagger: 0.025, y: 0, s: 2.2, blur: 18, dur: 0.35, ease: E.outX });
    charsOut(k.chars, t, { delay: 5.75, stagger: 0.012 });
  }
  const cuts = [6.0, 6.5, 6.9, 7.2, 7.45, 7.65, 7.82];
  let idx = -1;
  cuts.forEach((x, i) => { if (t >= x) idx = i; });
  c.flashes.forEach((f, i) => {
    const on = idx >= 0 && idx % c.flashes.length === i;
    css(f, { opacity: on ? 1 : 0, transform: `scale(${1.15 + 0.1 * Math.sin(i + t)})` });
    if (on) seek(f, 2 + i * 1.3 + (t - cuts[idx]));
  });
  css(c.fl, { opacity: ramp(t, 7.85, 8.0) });
});

// ── 8–14 slam: logo over the growing city, then chapter 1 word + rolling counter
section(7.95, 14.1, 20, (L) => {
  const v = vid(CLIPS.grow, L);
  css(el('div', 'full', L), { background: 'linear-gradient(180deg, rgba(10,12,30,.55), rgba(10,12,30,.1) 40%, rgba(10,12,30,.6))' });
  const ring = css(el('div', 'abs', L), { left: '960px', top: '470px', width: '10px', height: '10px', borderRadius: '50%', border: '10px solid #ffb238' });
  const logo = kinetic(L, TEXT.logo, 'h1', centered(370, 200, { textShadow: '0 12px 50px rgba(0,0,0,.45)' }));
  const tag = css(el('div', 'lbl', L, TEXT.tagline), centered(620, 46, { color: '#ffe3a8', textTransform: 'uppercase' }));
  const word = kinetic(L, TEXT.ch1, 'h1 outline', { position: 'absolute', left: '-40px', top: '700px', fontSize: '330px' });
  const odo = css(el('div', 'abs', L), { right: '110px', top: '120px', textAlign: 'right' });
  const od = odometer(odo, String(TEXT.counter).length, { fontSize: '170px' });
  css(el('div', 'lbl', odo, TEXT.counterLabel), { fontSize: '40px', color: '#ffb238', marginTop: '8px' });
  return { v, ring, logo, tag, word, odo, od, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 8;
  seek(c.v, 1.0 + lt);
  css(c.v, { transform: `scale(${1.08 + 0.05 * Math.sin(lt * 0.3)})` });
  css(c.fl, { opacity: 1 - ramp(lt, 0, 0.45, E.outC) });
  const rr = ramp(lt, 0.02, 1.1, E.outX);
  css(c.ring, { transform: `translate(-50%,-50%) scale(${rr * 220})`, opacity: 1 - ramp(lt, 0.2, 1.1), borderWidth: `${lerp(10, 0.2, rr)}px` });
  charsIn(c.logo.chars, lt, { stagger: 0.04, y: 0, s: 3.2, blur: 24, dur: 0.5, ease: E.outX });
  css(c.logo.box, { opacity: 1 - ramp(lt, 2.7, 3.1, E.inC) });
  css(c.tag, { opacity: inout(lt, 0.6, 3.1, 0.4, 0.3), letterSpacing: `${lerp(0.4, 0.12, ramp(lt, 0.6, 1.4, E.outC))}em` });
  css(c.word.box, { opacity: inout(lt, 2.9, 6.1, 0.4, 0.3) * 0.9, transform: `translateX(${lerp(200, -120, ramp(lt, 2.9, 6.1))}px)` });
  charsIn(c.word.chars, lt, { delay: 2.9, stagger: 0.05, y: 140, blur: 10 });
  css(c.odo, { opacity: inout(lt, 3.2, 6.1, 0.3, 0.3) });
  c.od.set(TEXT.counter * ramp(lt, 3.3, 5.2, E.outC));
});

// ── 14–18 card: UI capture on a tilted card + chips
section(14.0, 18.1, 30, (L) => {
  bgGradient(L, '#2a2f6b', '#0b0d1c');
  css(el('div', 'full', L), { background: 'repeating-linear-gradient(0deg, rgba(255,255,255,.05) 0 2px, transparent 2px 80px), repeating-linear-gradient(90deg, rgba(255,255,255,.05) 0 2px, transparent 2px 80px)' });
  const card = css(el('div', 'card', L), { left: '420px', top: '150px', width: '1300px', height: '731px' });
  const v = vid(CLIPS.builderUI, card);
  const k = kinetic(L, TEXT.cardTitle, 'h2', { position: 'absolute', left: '90px', top: '80px', fontSize: '64px', color: '#ffb238' });
  const chips = TEXT.cardChips.map(([e, s], i) => css(el('div', 'chip', L, `<span class="e">${e}</span>${s}`), { left: `${110 + (i % 2) * 40}px`, top: `${330 + i * 120}px` }));
  return { v, card, k, chips };
}, (c, t) => {
  const lt = t - 14;
  seek(c.v, lt);
  const kin = ramp(lt, 0, 0.7, E.outX);
  css(c.card, { transform: `translateX(${(1 - kin) * 900}px) rotateY(${-16 + 6 * ramp(lt, 0, 4)}deg) rotateX(4deg) scale(${0.92 + 0.06 * ramp(lt, 0, 4)})` });
  charsIn(c.k.chars, lt, { delay: 0.2, stagger: 0.025, y: 50 });
  c.chips.forEach((ch, i) => {
    const k = ramp(lt, 0.7 + i * 0.25, 1.2 + i * 0.25, E.back2);
    css(ch, { opacity: clamp(k * 2), transform: `translateX(${(1 - k) * -200}px) scale(${0.6 + 0.4 * k})` });
  });
});

// ── 18–24 words: one word per half-bar over the sunset, wipe to an aerial, colour bars out
section(18.0, 24.2, 40, (L) => {
  const v = vid(CLIPS.sunset, L);
  const v2 = vid(CLIPS.aerial, L);
  const words = TEXT.words.map((w, i) => css(el('div', 'h1', L, w), centered(420, 170, { color: ['#fff', '#ffb238', '#3ddc97', '#4cc9ff'][i % 4], textShadow: '0 10px 60px rgba(0,0,0,.5)' })));
  const bars = ['#ff5e5b', '#ffb238', '#3ddc97', '#4cc9ff'].map((col) => css(el('div', 'bar', L), { background: col }));
  return { v, v2, words, bars };
}, (c, t) => {
  const lt = t - 18;
  seek(c.v, lt);
  css(c.v, { transform: `scale(${1.05 + 0.02 * lt})` });
  const s2 = ramp(lt, 3.6, 4.0, E.outC);
  seek(c.v2, Math.max(0, lt - 3.6));
  css(c.v2, { opacity: s2, clipPath: `inset(0 ${(1 - s2) * 100}% 0 0)` });
  c.words.forEach((w, i) => {
    const a = 0.3 + i * 0.5;
    const k = inout(lt, a, a + 0.5, 0.12, 0.12, E.outX, E.inC);
    css(w, { opacity: k, transform: `scale(${lerp(1.5, 1, ramp(lt, a, a + 0.2, E.outX))}) skewX(${-8 * (1 - k)}deg)` });
  });
  c.bars.forEach((b, i) => {
    const k = ramp(lt, 5.35 + i * 0.06, 6.2 + i * 0.06, E.ioC);
    css(b, { left: `${-500 + k * 3200 - i * 130}px`, transform: 'rotate(18deg)' });
  });
});

// ── 24–40 chapter 2 (+ chips), then chapter 3 — same recipe, different clip
function chapter(t0, t1, z, word, kicker, clip, chips, right = false) {
  section(t0, t1, z, (L) => {
    const v = vid(clip, L);
    const w = kinetic(L, word, 'h1', { position: 'absolute', [right ? 'right' : 'left']: '90px', top: '70px', fontSize: '210px', textShadow: '0 10px 50px rgba(0,0,0,.4)' });
    const kk = css(el('div', 'lbl', L, kicker), { position: 'absolute', [right ? 'right' : 'left']: '100px', top: '290px', fontSize: '34px', color: '#ffb238', letterSpacing: '.18em' });
    const cs = chips.map(([e, s], i) => css(el('div', 'chip', L, `<span class="e">${e}</span>${s}`), { [right ? 'left' : 'right']: `${120 + (i % 2) * 60}px`, top: `${300 + i * 120}px` }));
    return { v, w, kk, cs };
  }, (c, t) => {
    const lt = t - t0;
    seek(c.v, lt + 0.3);
    css(c.v, { transform: `scale(${1.04 + 0.01 * lt})` });
    charsIn(c.w.chars, lt, { delay: 0.05, stagger: 0.06, y: 0, s: 2.6, blur: 20, ease: E.outX, dur: 0.45 });
    css(c.w.box, { opacity: 1 - ramp(lt, 2.6, 3.0) });
    css(c.kk, { opacity: inout(lt, 0.4, 3.0, 0.3, 0.3), letterSpacing: `${lerp(0.5, 0.18, ramp(lt, 0.4, 1.0, E.outC))}em` });
    c.cs.forEach((ch, i) => {
      const k = ramp(lt, 3.0 + i * 0.35, 3.45 + i * 0.35, E.back2);
      css(ch, { opacity: clamp(k * 2) * (1 - ramp(lt, t1 - t0 - 0.5, t1 - t0 - 0.1)), transform: `translateX(${(1 - k) * (right ? -260 : 260)}px) rotate(${(1 - k) * 8}deg)` });
    });
  });
}
chapter(24.0, 32.1, 50, TEXT.ch2, TEXT.ch2kicker, CLIPS.walk, TEXT.ch2chips);
chapter(32.0, 49.1, 60, TEXT.ch3, TEXT.ch3kicker, CLIPS.drive, [], true);

// ── 49–56 trio: three cards rise with a stagger
section(49.0, 56.2, 80, (L) => {
  bgGradient(L, '#1d2766', '#06070f');
  const cards = TEXT.trio.map(([a, b], i) => {
    const card = css(el('div', 'card', L), { left: `${90 + i * 600}px`, top: '230px', width: '560px', height: '620px', opacity: 0 });
    vid(CLIPS.trio[i], card);
    css(el('div', '', card, `<div class="h2" style="font-size:40px">${a}</div><div class="lbl" style="font-size:28px;color:#ffb238;margin-top:6px">${b}</div>`), { position: 'absolute', left: '0', right: '0', bottom: '0', padding: '26px 28px', background: 'linear-gradient(transparent, rgba(0,0,0,.8))' });
    return card;
  });
  return { cards };
}, (c, t) => {
  const lt = t - 49;
  c.cards.forEach((card, i) => {
    const s = 0.3 + i * 0.18;
    const k = ramp(lt, s, s + 0.55, E.back);
    css(card, { opacity: clamp(k * 3) * (1 - ramp(lt, 6.9, 7.2)), transform: `translateY(${(1 - k) * 600}px) rotateY(${(i - 1) * -10}deg)` });
    const v = card.querySelector('video');
    if (v) seek(v, Math.max(0, lt - s) + 0.3);
  });
});

// ── 56–64 quick4: breakdown — four 2-s shots with a caption each, flash into the drop
section(56.0, 64.1, 90, (L) => {
  const shots = CLIPS.quick.map((n) => vid(n, L));
  const lines = TEXT.quick.map((s) => kinetic(L, s, 'h1', centered(440, 130, { textShadow: '0 8px 40px rgba(0,0,0,.6)' })));
  return { shots, lines, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 56;
  c.shots.forEach((v, i) => {
    const k = show(v, lt, i * 2, i * 2 + 2.05, 0.5);
    css(v, { transform: `scale(${1.1 - 0.05 * k})` });
  });
  c.lines.forEach((ln, i) => {
    css(ln.box, { display: lt >= i * 2 && lt < i * 2 + 2 ? 'block' : 'none' });
    charsIn(ln.chars, lt, { delay: i * 2 + 0.1, stagger: 0.03, y: 0, s: 0.4, blur: 12, ease: E.outX, dur: 0.5 });
  });
  css(c.fl, { opacity: ramp(lt, 7.85, 8.0) });
});

// ── 64–74 chapter 4 over the map + stats, then the road through an iris
section(63.95, 74.1, 100, (L) => {
  const map = vid(CLIPS.map, L);
  const word = kinetic(L, TEXT.ch4, 'h1', centered(400, 190, { textShadow: '0 10px 60px rgba(0,0,0,.5)' }));
  const stats = TEXT.stats.map(([n, s], i) => css(el('div', 'abs', L, `<div class="h1" style="font-size:150px;color:${COLORS[i]}">${n}</div><div class="lbl" style="font-size:40px;letter-spacing:.14em">${s}</div>`), { left: `${140 + i * 590}px`, top: '360px', textShadow: '0 8px 30px rgba(0,0,0,.5)' }));
  const road = vid(CLIPS.road, L);
  return { map, word, stats, road, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 64;
  css(c.fl, { opacity: 1 - ramp(lt, 0.05, 0.5, E.outC) });
  seek(c.map, lt * 0.9);
  css(c.map, { transform: `scale(${1.25 - 0.2 * ramp(lt, 0, 4.5, E.outC)})` });
  charsIn(c.word.chars, lt, { delay: 0.05, stagger: 0.035, y: 0, s: 2.4, blur: 20, ease: E.outX, dur: 0.45 });
  css(c.word.box, { opacity: 1 - ramp(lt, 1.9, 2.2) });
  c.stats.forEach((b, i) => {
    const k = ramp(lt, 2.2 + i * 0.3, 2.7 + i * 0.3, E.back2);
    css(b, { opacity: clamp(k * 2) * (1 - ramp(lt, 4.6, 4.9)), transform: `translateY(${(1 - k) * 120}px)` });
  });
  const h = ramp(lt, 4.8, 5.3, E.outX);
  seek(c.road, Math.max(0, lt - 4.8) + 0.5);
  css(c.road, { opacity: h, clipPath: `circle(${h * 1300}px at 50% 60%)` });
});

// ── 74–88 route: takeoff with a route line + plane along a Bézier, then the destination
section(74.0, 88.1, 110, (L) => {
  const v1 = vid(CLIPS.takeoff, L);
  const v2 = vid(CLIPS.far, L);
  const svg = el('div', 'full', L);
  svg.innerHTML = '<svg width="1920" height="1080"><path id="route" d="M 360 760 C 760 260, 1260 260, 1620 520" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-dasharray="1500"/><circle cx="360" cy="760" r="18" fill="#ffb238"/><circle cx="1620" cy="520" r="18" fill="#3ddc97"/></svg>';
  const plane = css(el('div', 'abs', L, '✈️'), { fontSize: '96px', left: '0', top: '0' });
  const a = css(el('div', 'chip', L, TEXT.routeFrom), { left: '250px', top: '800px' });
  const b = css(el('div', 'chip', L, TEXT.routeTo), { left: '1490px', top: '560px' });
  return { v1, v2, svg, path: svg.querySelector('#route'), plane, a, b };
}, (c, t) => {
  const lt = t - 74;
  const k1 = show(c.v1, lt, 0, 7.6, 0.5);
  css(c.v1, { transform: `scale(${1.04 + 0.04 * k1})` });
  const rk = ramp(lt, 1.0, 6.8, E.ioC);
  css(c.svg, { opacity: inout(lt, 0.8, 7.6, 0.3, 0.2) });
  c.path.style.strokeDashoffset = `${(1 - rk) * 1500}`;
  const P = (u) => {
    const p = [[360, 760], [760, 260], [1260, 260], [1620, 520]], m = 1 - u;
    return [0, 1].map((j) => m * m * m * p[0][j] + 3 * m * m * u * p[1][j] + 3 * m * u * u * p[2][j] + u * u * u * p[3][j]);
  };
  const [px, py] = P(rk), [qx, qy] = P(Math.min(1, rk + 0.01));
  css(c.plane, { transform: `translate(${px - 48}px,${py - 60}px) rotate(${(Math.atan2(qy - py, qx - px) * 180) / Math.PI + 45}deg)`, opacity: inout(lt, 1.0, 7.6, 0.2, 0.2) });
  css(c.a, { opacity: inout(lt, 0.9, 7.6, 0.3, 0.2) });
  css(c.b, { opacity: inout(lt, 6.4, 7.6, 0.2, 0.2), transform: `scale(${ramp(lt, 6.4, 6.7, E.back2)})` });
  const k2 = show(c.v2, lt, 7.6, 14.2, 0.5);
  css(c.v2, { transform: `scale(${1.12 - 0.08 * k2})` });
});

// ── 88–104 chapter 5 (friends) — reuse the chapter recipe with your multiplayer clip
chapter(88.0, 104.1, 120, TEXT.ch5, '', CLIPS.friends, []);

// ── 104–112 montage: 16 cuts of half a second, on the beat
section(104.0, 112.05, 130, (L) => {
  const vs = CLIPS.montage.map((n) => vid(n, L));
  const k = kinetic(L, TEXT.logo, 'h1', centered(420, 200, { textShadow: '0 10px 60px rgba(0,0,0,.6)' }));
  return { vs, k, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 104;
  const idx = Math.min(c.vs.length - 1, Math.floor(lt / 0.5));
  c.vs.forEach((v, i) => {
    const on = i === idx;
    css(v, { display: on ? 'block' : 'none', transform: `scale(${1.15 - 0.1 * ((lt % 0.5) / 0.5)}) rotate(${(i % 2 ? 1 : -1) * 0.6}deg)`, filter: 'saturate(1.25)' });
    if (on) seek(v, 1.2 + (lt % 0.5) + (i % 3));
  });
  charsIn(c.k.chars, lt, { delay: 0.3, stagger: 0.05, y: 0, s: 0.3, blur: 10, ease: E.outX, dur: 0.4 });
  css(c.k.box, { opacity: 0.95 * inout(lt, 0.3, 5.6, 0.3, 0.3) });
  css(c.fl, { opacity: ramp(lt, 7.85, 8.0) });
});

// ── 112–120 endcard: blocks rise, logo, tagline, credits, URL, fade to black
section(111.95, 120.1, 140, (L) => {
  const v = vid(CLIPS.end, L);
  css(el('div', 'full', L), { background: 'radial-gradient(ellipse at 50% 45%, rgba(10,12,30,.25), rgba(10,12,30,.85))' });
  const rnd = mulberry(3);
  const bl = [];
  for (let i = 0; i < 26; i++) {
    const h = 60 + rnd() * 240;
    const b = css(el('div', 'abs', L), { left: `${960 - 13 * 46 + i * 46}px`, top: `${300 - h}px`, width: `${34 + rnd() * 40}px`, height: `${h}px`, background: COLORS[i % 6], borderRadius: '8px 8px 2px 2px', transformOrigin: '50% 100%', backgroundImage: 'repeating-linear-gradient(0deg, transparent 0 14px, rgba(255,255,255,.45) 14px 22px)' });
    bl.push({ b, d: rnd() * 0.5 });
  }
  const logo = kinetic(L, TEXT.logo, 'h1', centered(330, 220, { textShadow: '0 12px 60px rgba(0,0,0,.6)' }));
  const tag = kinetic(L, TEXT.endTag, 'h2', centered(590, 56, { color: '#ffb238' }));
  const by = css(el('div', 'lbl', L, TEXT.credits), centered(700, 40, { color: '#ffffffcc' }));
  const url = css(el('div', 'chip', L, `<span class="e">🌐</span>${TEXT.url}`), { left: '50%', top: '800px' });
  const black = css(el('div', 'full', L), { background: '#000' });
  return { v, bl, logo, tag, by, url, black, fl: el('div', 'flash', L) };
}, (c, t) => {
  const lt = t - 112;
  seek(c.v, 1.0 + lt * 0.9);
  css(c.v, { transform: `scale(${1.2 - 0.12 * ramp(lt, 0, 8, E.outC)})`, filter: `blur(${(1 - ramp(lt, 0, 1.2, E.outC)) * 10}px)` });
  css(c.fl, { opacity: 1 - ramp(lt, 0.05, 0.6, E.outC) });
  c.bl.forEach(({ b, d }) => css(b, { transform: `scaleY(${ramp(lt, 0.1 + d, 0.6 + d, E.back2)})`, opacity: 1 - ramp(lt, 6.8, 7.4) }));
  charsIn(c.logo.chars, lt, { delay: 0.5, stagger: 0.05, y: 120, s: 0.6, blur: 10, ease: E.back2, dur: 0.6 });
  charsIn(c.tag.chars, lt, { delay: 1.6, stagger: 0.02, y: 30, dur: 0.4 });
  css(c.by, { opacity: ramp(lt, 2.6, 3.2) });
  css(c.url, { opacity: ramp(lt, 3.2, 3.7), transform: `translateX(-50%) scale(${0.7 + 0.3 * ramp(lt, 3.2, 3.7, E.back2)})` });
  css(c.black, { opacity: ramp(lt, 6.6, 8.0, E.inQ) });
});
