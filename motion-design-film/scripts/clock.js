// Virtual clock for deterministic capture.
//
// Injected into the page BEFORE any app code (context.addInitScript). It replaces
// performance.now and requestAnimationFrame so the app believes it runs at an exact
// frame rate, no matter how slow the real machine renders. Capture then becomes:
//   __cap.stepMode()  →  each() → __cap.step(1) → screenshot  (repeat)  →  __cap.realMode()
//
// Two details that matter (both were real bugs):
//  • Time must never go backwards. After a time-lapse (many steps per frame) the
//    virtual clock is ahead of the real one; realMode() keeps an offset so the app's
//    next frame delta stays positive. A negative dt silently breaks cameras/physics
//    (black or white frames).
//  • In real mode, rAF timestamps are shifted by the same offset for consistency.
(() => {
  if (window.__cap) return;
  const realNow = performance.now.bind(performance);
  const realRAF = window.requestAnimationFrame.bind(window);
  let mode = 'real';
  let vt = 0;
  let off = 0;
  let queue = [];
  performance.now = () => (mode === 'real' ? realNow() + off : vt);
  window.requestAnimationFrame = (cb) => {
    if (mode === 'real') return realRAF((ts) => cb(ts + off));
    queue.push(cb);
    return queue.length;
  };
  window.__cap = {
    /** Freeze real time; from now on only step() advances the app. */
    stepMode() {
      if (mode === 'step') return;
      vt = realNow() + off;
      mode = 'step';
    },
    /** Back to real time without a backwards jump. */
    realMode() {
      if (mode === 'real') return;
      off = vt - realNow();
      mode = 'real';
      const q = queue;
      queue = [];
      for (const cb of q) realRAF((ts) => cb(ts + off));
    },
    /** Advance n frames of dtMs each, running every pending rAF callback per frame. */
    step(n = 1, dtMs = 1000 / 30) {
      for (let i = 0; i < n; i++) {
        vt += dtMs;
        const q = queue;
        queue = [];
        for (const cb of q) {
          try {
            cb(vt);
          } catch (e) {
            console.error('[cap]', e);
          }
        }
      }
    },
    get mode() {
      return mode;
    },
  };
})();
