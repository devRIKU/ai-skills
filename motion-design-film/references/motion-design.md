# Motion design: how to make it feel professional

The engine (`assets/comp-template/engine.js`) is small on purpose: layers, per-letter kinetic
text, easings, clip seeking, an odometer, subtitles, grain, auto-fit. Everything else is a
*recipe* you write in `timeline.js`. This file is the taste that makes recipes look like one
designed film instead of a slideshow.

## 1. Rhythm before everything

- **The grid is the music.** 120 BPM → bar 2 s, beat 0.5 s. Cuts on bars, accents on beats,
  the biggest moments on impacts. A cut 3 frames off the beat feels "cheap" even to people who
  can't say why.
- **Arrive fast, leave fast, hold calmly.** Ins: `E.outX` / `E.back` / `E.back2` (snappy,
  slight overshoot). Outs: `E.inC` (accelerate away). Holds: slow drift — 2–5 % scale or a few
  degrees of rotation per 6 s. Nothing on screen is ever perfectly still for more than ~1.5 s.
- **Stagger.** Letters 0.03–0.05 s apart, list items 0.15–0.35 s, columns 0.1–0.2 s. Stagger is
  what turns "things appearing" into choreography.
- **Anticipate and follow through.** Scale from 1.3→1 instead of 0→1 for punch; let elements
  overshoot (back easing) and settle; shake things *before* they break (the chaos scene).
- **Contrast of pace.** Fast sections need a slow one next to them (the breakdown/"feeling"
  beat). Energy is relative.

## 2. One idea per moment

- One focal point per frame: a word, a number, a screen — not all three.
- If the voice says it, the screen shows a *keyword*, not the sentence. Turn subtitles off
  (`CONFIG.noSubs`) where giant type already says the same words.
- 3–6 words per title, ≤ 2 lines. Numbers beat adjectives ("2 h saved weekly" > "saves time").

## 3. Hierarchy and depth

Layer order, back to front: living background (gradient blobs, grid) → giant outlined word
(context, 30–50 % opacity) → main content (screens, charts, tiles) → labels/chips → subtitles →
vignette + grain. 3D tilt (`rotateY/rotateX` 4–16°) on cards and windows adds depth without
effects. Shadows are long and soft (`0 30–50px 70–120px rgba(0,0,0,.35–.55)`).

## 4. Colour and type

- **Palette discipline**: one ink (`#0b0d1c`), one hero accent, 3–4 supporting colours. Text is
  white or the hero colour; never more than two text colours in a frame.
- **Gradients** read premium when they are between neighbouring hues (orange→pink, cyan→violet),
  cheap when between complements (red→green).
- **Two typefaces**: a heavy display face for titles (Unbounded 900) and a clear grotesk for
  labels and subtitles (Onest 800). Both cover Latin and Cyrillic. Tight tracking on big type
  (−0.02em), wide tracking on small caps kickers (0.12–0.2em).
- Every kinetic title auto-fits the frame (`data-fit`) — but still design for the longest
  translation.

## 5. Transitions that carry meaning

| transition | meaning | where in the template |
|---|---|---|
| white flash on an impact | "new chapter / big reveal" | 8 s, 64 s, 112 s |
| iris (circle clip-path) | "enter a world" | hook → logo |
| collapse to a point | "all this chaos becomes one thing" | problem → turn |
| line drawing (stroke-dashoffset) | "a path / a process" | steps, route, chart line |
| tiles flipping (rotateY) | "many options, neatly organized" | features |
| marker sweep behind a word | "this is the point" | feeling |
| colour-field cuts on every beat | "energy, momentum" | pulse |
| colour bars wipe (rotated stripes) | "next!" between chapters | (game example) |

Prefer transitions that *mean* something about the story over generic ones.

## 6. Scenes without footage

You can explain almost anything with: kinetic type, mock UI (skeleton windows and phones —
honest "this is software" without faking a real screen), charts (bars, lines, donuts), maps
and routes, emoji avatars and networks, icons in tiles, counters. Abstract beats literal for
ideas; literal (real captures) beats abstract for products that exist.

## 7. Using real visuals

- Live web product or game: `scripts/capture.mjs` (frame-perfect; see `capture.md`).
- Screenshots/photos: `<img>` inside a `.win`/`.phone`/`.card`, Ken Burns 3–8 %, never static.
- Put UI captures on tilted cards over a designed background — a raw full-screen UI looks like a
  screen recording, a tilted card looks like a film.

## 8. Deterministic rules (or render.mjs breaks)

- Everything is a function of `t`: no `Math.random()` (use `mulberry(seed)`), no `Date.now()`, no
  CSS transitions/animations, no timers driving motion.
- Every visible clip is positioned with `seek()` / `show()` in that frame's draw.
- Overlap neighbouring sections by ~0.05–0.1 s so cuts never show an empty frame.
- Canvas scenes redraw from scratch each frame.

## 9. Reviewing a contact sheet like a director

Text cut at frame edges · two big texts fighting · subtitle on top of a title · a placeholder
still visible · a clip frozen on frame 0 · dead moments (nothing moves for > 2 s) · colour clash
between neighbouring scenes · the same transition used three times in a row · the big hit not
on the impact. Fix, re-render the sheet, look again.
