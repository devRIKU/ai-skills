---
name: anime-lyric-reel
description: Turn any song into a vertical (9:16) anime-style lyric reel — one painterly illustrated tableau per lyric fragment, generated with an image model, given slow camera moves, cut exactly on the beat, and finished with small warm subtitles in the letterbox bar. Use when the user wants a "musical edit", an anime/animated edit of a song, a lyric reel for Reels/TikTok/Shorts, or a storyboard-driven illustrated music video built from AI images.
---

# Anime Lyric Reel

Take a song, a lyric sheet, and an image model, and come back with the thing the
reference frames show: warm sepia-maroon painterly anime tableaux, one per tiny
lyric fragment, each one a surreal literal reading of the words ("Zakhm Pe
Marham" → a single green leaf resting on an open palm; "Naina" → a giant kohl
eyeliner eye with a tiny figure falling through its reflection), cut on the beat,
with a small serif subtitle sitting inside the bottom black bar.

Nothing is rendered blind. The plan is data, the frames are files, the edit is a
timeline — so you can rehearse the whole cut in seconds before spending a single
image generation, and fix one shot without redoing the reel.

```
lyrics + song ──► reel_plan.py ──► plan.json + prompts.jsonl
                                        │
                        image model ◄───┘   (one call per shot)
                              │
                              ▼
                        frames/*.png ──► render.py ──► reel.mp4
                                     (animate → grade → mux)
```

---

## When to use this

- *"Make a musical edit of this song in this style"* (with reference screenshots).
- *"Anime edit of my song"*, *"lyric reel"*, *"aesthetic edit for Reels"*.
- *"Turn these lyrics into illustrated scenes and put them to the track."*
- The user wants a **9:16 vertical** music edit built from generated stills.

**Not this skill** if: they have live-action footage to grade (that is a footage
edit, not a generated tableau reel), they only want plain subtitles, or they want
a full animation with motion in the artwork itself (here the *camera* moves, not
the characters).

---

## Inputs

| Input | Needed? | Notes |
|---|---|---|
| **Song file** | **required** | `.mp3`/`.wav`/`.m4a`. This skill does **not** generate music — if the user gives a link, ask them to upload the file. Never ship a render with the mock click track. |
| **Lyrics** | required | timed `.json`/`.lrc`/`.srt` preferred; plain text works and gets distributed + beat-snapped. Ask the user to paste the words rather than fetching them yourself. |
| **Reference frames** | optional | If they attach screenshots (like the ones this skill was built from), read them for palette, cast, framing and subtitle placement — see `references/visual_language.md`. |
| **Cast / look** | optional | Default is the two-lead Hinglish romance cast in `config/cast.default.json`. Edit it for a different culture, era or pairing. |

---

## The look, in six lines

1. **Palette:** burnt sienna, oxblood, amber lamplight, cream highlights; a cool
   indigo variant for night/sky shots. Never pure black, never neon.
2. **Medium:** hand-painted anime cel with visible gouache brushwork, paper
   fibre, halation and fine grain. Not 3D, not vector, not photoreal.
3. **Cast:** the same two leads every frame — long wavy hair, bindi, gold
   jhumkas, maroon saree; white kurta and maroon shawl. Consistency is the whole
   illusion.
4. **Device:** every shot has one deliberate trick — macro detail, two-shot,
   torn photographic collage, cosmic scale shift, bazaar tableau, eye surrealism,
   sticker pop.
5. **Subtitle:** one fragment, 1–5 words, warm cream serif, small, centred inside
   the bottom bar, gentle fade. Never baked into the artwork.
6. **Motion:** slow push/pull/drift/sway on every still — a breath, not a
   slideshow. Cuts are hard and land on beats.

---

## Pipeline

### 0. Rehearse before you spend (`--mock`)

Always do this first, even if the user gave you everything. It takes seconds and
it is how you catch a bad cue split before generating 40 images.

```bash
cd anime-lyric-reel-skill
python scripts/render.py --lyrics examples/demo_lyrics.json --duration 32 \
    --mock --out /tmp/rehearsal.mp4 --build /tmp/reel_build
```

Then look at `/tmp/reel_build/storyboard.png` (contact sheet with timings) and
`prompts.md` (the shot list). Mock mode = placeholder cards + a click track at
half resolution, clearly labelled. Timing, cut rhythm, subtitle phrasing and
device variety are all decided here.

### 1. Plan the edit

```bash
python scripts/reel_plan.py \
    --lyrics song.lrc --audio song.mp3 \
    --style config/style.default.json --cast config/cast.default.json \
    --out build
```

Produces `build/plan.json` (the single source of truth), `build/prompts.jsonl`
(one line per shot), `build/prompts.md` (readable storyboard), `build/beats.json`.
Each shot gets a beat-snapped window, an energy value, a motif matched from its
own words, a device, a camera move, and a full image prompt.

### 2. Art-direct the plan (the part that makes it *good*)

Read `prompts.md` and override what the keyword matcher can only guess. Write
`build/direction.todo.json` (see `examples/demo_direction.json`) and re-run with
`--direction build/direction.todo.json`. Any field wins over the planner:
`scene`, `object`, `gesture`, `surreal`, `device`, `palette`, `subtitle`, `motion`,
or a wholesale `prompt`.

This is where a lyric like *"Tere Naam Likhi Ek Chitthi"* becomes a specific
picture instead of a generic portrait. You understand the language and the song —
the lexicon only knows keywords.

### 3. Generate the frames — one image call per shot

Read `build/prompts.jsonl`. For **each** line, call the environment's image
generation tool with the prompt and write it to the exact `image` path in the
line (relative to the build dir):

```
build/prompts.jsonl line →
  {"id":"shot_007","image":"frames/007_naina.png","prompt":"...","negative_prompt":"...","aspect":"9:16"}
```

Rules that matter:

- **9:16, one shot per file, exact path.** The renderer looks for
  `build/frames/<basename>`. A 1:1 or 16:9 image will be centre-cropped and
  `check.py` will flag it.
- **Batch in parallel** where the tool allows it (several calls in one turn).
  Keep the plan order; do not rename files.
- **Never ask for text in the image.** Subtitles are burned later; baked-in words
  cannot be retimed, and models mangle Hinglish. `negative_prompt` already says
  no text — keep it.
- **Consistency pass:** generate the first 3–4 shots, pick the best frame as a
  style/cast reference, then pass it as a reference image (where the tool
  supports references/edits) for the rest. That single trick does more for the
  "same two people" illusion than any prompt wording.
- **Regenerate, don't redo the reel.** Overwrite the one bad file, then
  `render.py --skip-plan`. `--preview 8` is a fast proof of the first seconds.
- Optional, when the style calls for it: `image_search` for a **real photographic
  plate** to layer under a `torn_collage` shot (the torn-paper seam between photo
  and paint is one of the signature devices). Check rights before publishing.

Two or three attempts per shot is normal. Rerun `check.py` after each batch.

### 4. Gate before the slow render

```bash
python scripts/check.py --plan build/plan.json --frames build/frames --audio song.mp3
```

Blocks on: missing frames, wrong aspect, timeline holes, plan/song length
mismatch. Warns on: flicker-length shots, overlong subtitles, three identical
devices in a row, thin prompts. Exit code 1 on blocking issues, so it chains.

### 5. Animate, grade, mux

```bash
python scripts/render.py --lyrics song.lrc --audio song.mp3 \
    --build build --out reel.mp4 --skip-plan
```

which is `animate.py` (zoompan moves + beat-accurate assembly) → `grade.py`
(palette, bloom, grain, vignette, letterbox, subtitles, loudness −14 LUFS, fades,
faststart mp4). `--soft` swaps hard cuts for crossfades/flashes. `--preview 8`
renders the first 8 seconds for a vibe check.

Deliver `reel.mp4` plus `build/storyboard.png` (review artefact) and
`build/lyrics.srt` (platform captions) if useful.

---

## Media tools in this skill

| Tool | Role |
|---|---|
| **Image generation** (Arena `generate_image`, Gemini/Imagen, DALL·E, SDXL…) | The artwork. One call per line of `prompts.jsonl`. This is the whole visual budget. |
| **Image reference / editing** | Pass an approved frame back in to lock cast, palette and brushwork across shots. |
| **Image search** | Optional real-photo plates for `torn_collage` shots. Verify rights. |
| **Speech generation** | Optional only — a spoken hook or outro over the intro/outro instrumental shot. Never over the sung verses. |
| **No music generation** | Ask the user for the track. `mock_audio.py` exists purely to rehearse timing. |

---

## Budget & scaling

| Song length | Shots (≈2s each) | Rehearsal | Frame generation | Final render |
|---|---|---|---|---|
| 30 s | 15–20 | ~1 min | 15–20 calls | ~1 min |
| 60 s | 30–40 | ~1 min | 30–40 calls | ~2 min |
| 3 min | 80–100 | ~2 min | 80–100 calls | ~4–6 min |

For anything over a minute, agree on a **30-second highlight cut** first: intro
or chorus only, `--preview`-style. Ship that, then extend if they love it. Do not
silently generate 100 images.

---

## Guardrails

- **No baked text, ever.** Words come from `overlay.py` only.
- **Vertical by default** (1080×1920, 30 fps, `+faststart`). `--width/--height`
  switches to 4:5 or 1:1 safely; ask before shipping 16:9 — the framing logic
  assumes room under the subject for the subtitle.
- **Don't fetch lyrics or audio yourself** — ask the user. It keeps rights clear
  and keeps you from guessing at misheard lines.
- **Mock is rehearsal, not delivery.** A click track or placeholder cards in a
  shipped file is a bug. The renderer prints a warning; listen to it.
- **Loudness:** −14 LUFS integrated, −1.5 dBTP, 0.25 s fade-in, 1.2 s fade-out.
  Reels platforms normalise downward; quieter than this sounds limp.
- **Credit the song** in the caption; the user supplies the rights.

---

## File map

```
anime-lyric-reel-skill/
├── SKILL.md                     you are here — the playbook
├── README.md                    human-facing overview
├── requirements.txt             Pillow + numpy (ffmpeg via system or imageio)
├── config/
│   ├── style.default.json       palette, devices, motion, grade, subtitles
│   └── cast.default.json        cast sheet, motif lexicon, prompt scaffold
├── scripts/
│   ├── render.py                one-command orchestrator (start here to run it)
│   ├── reel_plan.py             director: lyrics + beats -> shot plan + prompts
│   ├── beatgrid.py              beats, bars, energy sections from the song
│   ├── lyrics.py                .txt/.lrc/.srt/.json -> cue-sized fragments
│   ├── animate.py               zoompan moves + beat-accurate assembly
│   ├── overlay.py               ASS/SRT subtitles in the bottom bar
│   ├── grade.py                 film look, letterbox, audio, final encode
│   ├── mock_frames.py           instant placeholder cards (fast rehearsals)
│   ├── mock_audio.py            click track for rehearsals
│   ├── storyboard.py            contact sheet for review
│   ├── check.py                 QA gate (exit 1 on blocking issues)
│   ├── common.py                ffmpeg/probe/json helpers
│   └── quickstart.sh            zero-config demo
├── references/
│   ├── visual_language.md       decoding the reference look, device catalogue
│   ├── prompt_cookbook.md       prompt formula, worked examples, failure modes
│   ├── audio_sync.md            beat grid, energy mapping, subtitle timing
│   └── render_pipeline.md       ffmpeg internals, performance, troubleshooting
└── examples/
    ├── demo_lyrics.json         original demo lyrics, beat-timed
    ├── demo_direction.json      art-direction overrides, worked example
    ├── teaser_lyrics.json       4-line teaser used for the preview artefacts
    ├── teaser_direction.json    overrides that produced the teaser
    ├── walkthrough.md           full session from song to shipped reel
    └── preview/                 4 generated frames, teaser mp4, storyboard
```

Read a reference file only when you need it — they hold the detail that would
otherwise bloat this page.
