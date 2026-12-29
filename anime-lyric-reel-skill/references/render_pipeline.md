# Render Pipeline — internals, speed, troubleshooting

This skill drives **ffmpeg directly** rather than MoviePy. Filter-heavy work
(grain, bloom, zoompan, subtitles) is compiled C inside ffmpeg; a Python frame
loop is 10–50× slower and loses frames on long timelines.

```
frames/*.png
   │  animate.py      per-shot: scale(2×) → crop → zoompan → x264 intermediate
   ▼
clips/*.mp4  ──concat demuxer──►  timeline.mp4  (silent, exact timings)
                                      │
                     grade.py  (one pass: eq → colourbalance → bloom →
                                noise → vignette → bars → subtitles
                                + loudnorm + fades + faststart)
                                      ▼
                                   reel.mp4
```

---

## 1. Motion (`animate.py`)

Each still is upscaled to 2× target before moving, so `zoompan` crops from a
larger source and never softens the image:

```
scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,
zoompan=z='1+0.10000*on/72':x='clip((iw/2-(iw/zoom/2))+6*sin(on/13),0,iw-iw/zoom)':…
d=1:s=1080x1920:fps=30
```

- `on` = output frame index, so every move is a function of time (`d=1` keeps the
  mapping 1:1 with input frames).
- `clip()` keeps the crop inside the upscaled frame — without it a drift move
  smears the edge.
- Move vocabulary: `push_in`, `pull_out`, `drift_left/right`, `tilt_up`, `sway`
  (default breath), `snap_zoom` (accent only).
- `handheld` adds a small sine wobble on top of any move; 0 = tripod, 1 = shaky.

Because clips are encoded identically, assembly is `-f concat -c copy` — no
second generation, and cut placement is frame-exact.

`--soft` instead builds an `xfade` chain (`fade`, or `fadewhite` for planned
flashes). It re-encodes the whole thing and total duration shortens by
`(n−1) × fade`, which is why hard cuts are the default.

---

## 2. Grade (`grade.py`)

One filter chain, in this order:

| Step | Filter | Why here |
|---|---|---|
| Scale | `scale=W:H:flags=lanczos` | Only when the timeline is a different size (e.g. `--preview` at 0.5) |
| Tone | `eq=contrast≈1.06:saturation≈1.05:brightness≈0.012` | Small moves; the artwork is already graded |
| Warmth | `colorbalance=rs=+0.06:bs=−0.048` | Pushes sepia without wrecking skin |
| Bloom | `split` → `gblur` → `blend=screen` | Cheap halation; after tone so the glow inherits the grade |
| Grain | `noise=alls=6:allf=t+u` | Temporal + uniform: real film grain, not static |
| Vignette | `vignette=angle=PI/5.4` | Draws the eye centre; smaller angle = stronger |
| Letterbox | two `drawbox` fills | Bars *before* subtitles so text sits on black |
| Subtitles | `subtitles=filename=lyrics.ass` | libass; needs a build compiled with libass |
| Output | `format=yuv420p` | Player compatibility |

Audio (same pass): `loudnorm` → fade in → fade out → `-shortest`.

Encoder: `libx264 -crf 20 -preset medium -profile:v high -pix_fmt yuv420p
-movflags +faststart`. Faststart moves the moov atom up so Reels/WhatsApp start
playing immediately.

---

## 3. Canvas

`format.width/height` sets the canvas; `--width/--height` overrides it per run for
4:5 (1080×1350) or 1:1 (1080×1080) placements. Subtitle margin, font size and bar
height all scale from these numbers, and `check.py` compares each frame's aspect
ratio against them — so if you change the canvas, generate the frames at the same
shape rather than letting the renderer crop.

## 4. Mock mode (the speed trick)

| Run | What it does | Time for a 32 s / 19-shot reel |
|---|---|---|
| `--mock` | placeholder cards + click track, 540×960, CRF 28 | ~50 s |
| `--mock` at `--scale 0.35` | same, smaller | ~35 s |
| Real frames, `--preview 8` | first 8 s, half res | ~15 s |
| Real frames, full | 1080×1920, CRF 20 | 1–3 min |

Mock exists so the *edit* is finished before any image credits are spent. The
placeholder art is deliberately crude — look at rhythm, not pixels.

`--mock-frames` is the middle path: real plan, placeholder art only where a frame
is missing, so you can render the whole timeline while generation is in progress.

---

## 5. Where the time goes (1080×1920, 30 fps)

| Stage | ~Cost per shot | Notes |
|---|---|---|
| Frame generation | model-dependent (seconds) | Network-bound; parallelise |
| animate clip | 0.4–0.8 s | x264 veryfast, CRF 18 |
| concat | ~0.05 s | stream copy |
| grade + subtitles | 1–2× realtime | bloom and libass dominate |

A 60-second reel is ~2 minutes of encode on a laptop core. If it is much slower,
check that you are not accidentally rendering at 60 fps or 4K.

---

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `No such filter: subtitles` | ffmpeg built without libass | Use a system build (`brew install ffmpeg`, `apt install ffmpeg`) or keep `lyrics.srt` and burn on upload; `render.py` detects and warns |
| `No ffmpeg found` | Nothing on PATH | `pip install imageio-ffmpeg` (auto-detected) or set `$FFMPEG` |
| Static/black frames | Missing PNG for that shot | `check.py` lists them; `--mock-frames` fills gaps |
| Cut feels late/early by a constant | Beat phase off | `--beat-offset ±0.1` |
| Subtitle over a face instead of the bar | `letterbox` too small for the font size | Raise `format.letterbox` or lower `subtitles.size_ratio` |
| Output soft | Frames generated below 720 px wide | Regenerate ≥1080 px; `check.py` warns |
| Audio clips / distorts | Loudness target fought the master | `loudnorm` should prevent this; verify the source isn't already clipped |
| Video longer than music | Tail padding | Plan covers the full song by design; trim with `--preview` or a shorter lyric window |
| Grain looks like TV static | `noise` too high for the resolution | Keep 5–8 at 1080p; go 4–5 at 720p |
| `xfade` output drifts from audio | Soft mode shortens total duration | Trim audio to the video length, or prefer hard cuts |

---

## 7. QA checklist before delivery

- [ ] `check.py` exits 0 (warnings understood, not ignored).
- [ ] First frame is a tableau, not a mid-lyric face.
- [ ] Last word lands at least 1 s before the fade-out ends.
- [ ] Every subtitle is 1–5 words, inside the bar, no wrapping.
- [ ] No text baked into any generated frame.
- [ ] Devices alternate; no three identical in a row.
- [ ] Real song used (not `mock_song.wav`).
- [ ] −14 LUFS, no clipping, fades present.
- [ ] Output is 1080×1920, 30 fps, H.264, `+faststart`.
- [ ] Delivered with `storyboard.png` and `lyrics.srt` for review/captions.
