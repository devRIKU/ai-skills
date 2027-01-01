# Filming a live website, web app or game frame-perfectly

Optional: pure motion-graphics films need no footage at all. Use this when the product exists
and moving, real pixels make the film stronger.

## Why a virtual clock

Real-time screen recording of an animated site or a heavy WebGL/WebGPU game in headless Chrome gives 5–20 fps,
dropped frames and stutter. Instead `scripts/clock.js` (injected with `addInitScript` before any
game code) owns time:

- `performance.now()` returns virtual time in step mode;
- `requestAnimationFrame` callbacks are queued and only run when you call `__cap.step(n)`;
- each step advances exactly `1000/FPS` ms, so physics, animation and cameras move exactly as
  they would at 30 fps — no matter how long the real frame took to render.

`record()` = stepMode → (each → step(1) → screenshot) × N → realMode. A 240-frame shot of a city
with 1400 buildings takes ~10–30 s of real time and plays perfectly smooth.

## Shot recipe

```js
const { browser, page } = await openPage(URL + '/?demo=city');
await page.waitForFunction(() => window.game?.ready, null, { timeout: 180000 });
await page.evaluate(() => { game.graphics.adapt = () => {}; game.setTime(19.7); }); // freeze quality, golden hour
await hideUI(page, ['#ui', '.hud']);
await record(page, 'tower_sunset', 210, ({ t }) => {
  const cam = game.camera;                 // runs IN THE PAGE: use window.* data only
  cam.orbit(window.__tower, 260 - t * 6, 1.2 + t * 0.09, 0.12 + t * 0.012);
}, { warm: 20 });
```

- **Disable adaptive quality** (dynamic resolution, LOD by FPS): with a virtual clock the game
  thinks it runs at 30 fps, but real timing measurements can still be misread.
- **Warm-up frames** (`warm: 8–30`): temporal AA, shadow maps updated every other frame,
  screen-space GI, particle systems and fades all need frames to settle.
- **Camera moves**: compute from `t` (seconds since the shot started) with smoothstep easing;
  keep them slow — 2–5 % zoom or 10–20° of orbit per 6 s reads as cinematic.
- **Time-lapse**: call `__cap.step(k)` inside `each` to run k extra game frames per recorded
  frame (a city growing from nothing in 14 s).
- **Keys**: `page.keyboard.down('KeyW')` before `record()` holds a key for the whole shot.
  For edge-triggered keys ("pressed this frame") use `tap(page, 'KeyF')` — it lands inside exactly
  one virtual frame.
- **UI shots** (menus, phone screens, editors) are recorded the same way with the UI visible;
  clicks can be scripted inside `each` with `document.querySelector(...).click()` on chosen frames.

## Traps (each one cost real time)

1. **Time must never go backwards.** After a time-lapse, virtual time is ahead of real time. If
   real mode simply returned `performance.now()`, the game's next frame had a negative dt →
   cameras/physics exploded (pure white or black frames, frost overlays, NaNs). `clock.js` keeps
   an offset; don't "simplify" it.
2. **Pages that reload mid-shot** (level/region change, a flight that saves and reloads):
   `page.evaluate` throws "Execution context was destroyed". Don't record across it: record up
   to the reload, then `waitForFunction` for the new page's state, then record the next part.
   The init scripts (clock) are re-injected automatically on reload.
3. **Hidden UI that isn't under your selector** (overlays mounted outside `#ui`, labels drawn
   in 3D) shows up in "cinematic" shots — check the sheet, extend the selector list.
4. **The camera ends up inside geometry** on low passes through dense cities. Prefer higher
   pitch or clear spots; the contact sheet catches it instantly.
5. **Default colors/params ignored by dev helpers** (e.g. a lineup tool that ignores color) —
   verify on the sheet, don't assume.
6. **Multiplayer scenes**: run host and guest pages in one browser, both with the clock, and
   step them in lockstep (guest.step(1); host.step(1); host.screenshot()). Give the network a few
   real milliseconds between steps (`waitForTimeout(12)`).
7. **One GPU, many jobs**: wrap capture in `withLock()` so parallel scripts (or test agents)
   don't render at the same time; check the laptop is on power — on battery, Chrome's energy
   saver caps frame rates and machines sleep mid-render.
8. **Paths with spaces**: `new URL(...).pathname` keeps `%20` — use `fileURLToPath` (capture.mjs
   does). Otherwise footage silently lands in a sibling folder named `ML%20projects`.

## Output format

All-intra H.264 (`-g 1`, CRF 17, yuv420p): every frame is a keyframe so the compositor can
seek to any frame instantly and exactly. ~5–15 MB per second of 1080p — mind disk space
(a full trailer's footage is ~1–2 GB).
