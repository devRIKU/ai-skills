---
name: cinema-song-skill
description: Turn any video into a cinematic, music-video-style edit by burning a song's lyrics into the scene in unexpected places (open sky, blank walls, windows, reflections, floating in frame) and applying cinematic edits (Ken Burns moves, beat-synced cuts, color grading, vignette, film grain, letterbox bars). Use when the user wants to overlay song lyrics on a video, make a "lyric video", sync text to music, or give footage a polished, film-like music-video treatment using an audio track and a lyrics file.
---

# Cinema Song Skill

Make a video *feel* like a music video: take raw footage, drop in a song,
and let the lyrics appear **inside the world** of the shot — painted on a
wall, glowing in the sky, mirrored in a puddle — while the edit itself moves
like cinema (slow pushes, beat-matched cuts, graded color, grain, bars).

This skill ships with everything you need to do it well:

- **`SKILL.md`** (this file) — the playbook the agent follows.
- **`scripts/`** — real, runnable Python reference code (MoviePy + Pillow).
  - `align_lyrics.py` — turn raw text / `.lrc` / `.json` into timed lyric segments.
  - `place_lyrics.py` — render lyrics *into* the scene with neon / stencil / glitch / reflection styles.
  - `cinematic_edit.py` — Ken Burns, color grade, vignette, grain, letterbox, beat-synced cutting.
  - `build.py` — the orchestrator CLI that runs the whole pipeline.
- **`references/`** — deep-dive docs the agent reads only when needed (progressive disclosure).
  - `lyric_placement.md` — the philosophy & heuristics of "interesting places".
  - `cinematic_techniques.md` — what each edit does and when to reach for it.
  - `ffmpeg_recipes.md` — command-line equivalents for quick one-offs.
- **`config/default_style.json`** — tunable presets (colors, recipes, grade).
- **`examples/`** — a sample lyric file and an end-to-end walkthrough.

---

## When to use this skill

- The user has (or wants) a video **and** a song, and wants the lyrics shown.
- They say things like: *"make a lyric video"*, *"burn the words into the scene"*,
  *"edit my clip to this song, cinematically"*, *"put the lyrics everywhere"*.
- They want text that feels **part of the footage**, not a plain subtitle bar.

If they only want ordinary subtitles/captions, a vanilla subtitle pass is
simpler — but the moment they want *style* or *cinema*, use this skill.

---

## Inputs you need

| Input | How to get it | Accepted forms |
|---|---|---|
| **Video** | User provides a file (`.mp4`, `.mov`, `.mkv`…) | one clip (the skill can also loop/extend it) |
| **Audio (the song)** | The track to sync to | `.mp3`, `.wav`, `.m4a`… |
| **Lyrics** | User pastes lines, or a file | plain `.txt`, `.lrc` (timed), or `.json` (timed) |

If the lyrics have **no timestamps**, `align_lyrics.py` will distribute them
across the song (snapping to musical beats when beat-detection is available)
so the words land *with* the music instead of floating randomly.

---

## The pipeline (3 stages)

Follow these stages in order. Each maps to a script; read the matching
reference doc before improvising.

### Stage 1 — Align lyrics to time
Run `align_lyrics.py` to convert whatever the user gave you into a clean list
of `{text, start, end}` segments.
- `.lrc` / `.json` are used as-is (already timed).
- `.txt` lines are spread across the track; beat-snapping makes them feel
  musical. See `references/lyric_placement.md` for the timing strategy.

### Stage 2 — Place lyrics in *interesting places*
Run `place_lyrics.py`. For each segment it picks a **recipe** (sky / wall /
neon / float / reflection / glitch) that cycles through the song, renders the
text with the right style, and drops it into a readable band of the frame
(rule-of-thirds safe zones, contrast-aware). The text is composited *over* the
footage, not burned into pixels — so the underlying shot stays intact and the
words read clearly.

### Stage 3 — Cinematic grade & cut
Run `cinematic_edit.py` (or let `build.py` call it). Apply, in this order:
1. **Letterbox bars** (cinematic 2.39:1 feel).
2. **Color grade** (contrast + saturation + temperature + lift).
3. **Vignette** (draw the eye to center).
4. **Film grain** (organic, not digital-clean).
5. **Cuts** — optional beat-synced jump cuts with micro crossfades, plus
   alternating Ken Burns pushes so the frame is never static.

Finally, `build.py` muxes the song audio back in and writes the output.

---

## Quick start (one command)

```bash
pip install -r cinema-song-skill/requirements.txt

python cinema-song-skill/scripts/build.py \
    --video  footage.mp4 \
    --audio  song.mp3 \
    --lyrics lyrics.txt \
    --out    music_video.mp4 \
    --style  cinema-song-skill/config/default_style.json \
    --beat-sync
```

`build.py` runs all three stages. For finer control, call the stage scripts
individually (see `examples/example_pipeline.md`).

---

## How "interesting places" are chosen

The skill treats lyric placement as **diegetic vs. graphic** design:

- **Sky / float** → light, airy words high or mid-frame, like they belong to the
  weather.
- **Wall** → dark stencil text low in frame, as if painted on a surface.
- **Neon** → glowing words over darker mid-frame areas.
- **Reflection** → vertically flipped, low in frame, like a puddle mirror.
- **Glitch** → RGB-split, jittery, for high-energy sections.

Placement is **contrast- and zone-aware**: bright text goes where the frame is
dark and vice-versa, and everything stays inside safe margins so nothing hides
under the letterbox bars. Full reasoning: `references/lyric_placement.md`.

---

## Cinematic techniques at a glance

| Technique | What it buys you | Reference |
|---|---|---|
| Ken Burns | Life in a static shot | `references/cinematic_techniques.md` |
| Beat-synced cut | Edit pulses with the song | same |
| Match / jump cut | Energy & rhythm | same |
| Color grade | Mood & cohesion | same |
| Vignette + grain | "Film", not "phone" | same |
| Letterbox | Instant cinema signal | same |

---

## Tips & pitfalls

- **Readability first.** If a placement fights the footage, fall back to a
  centered, outline-protected line. Style never beats legibility.
- **Match the song's energy.** Calm ballad → slow Ken Burns + sparse neon.
  Hyperpop → glitch + fast beat cuts.
- **Fonts matter.** Drop a `.ttf`/`.otf` into the mix and point `--font` at it
  for handwritten, stencil, or display looks. The scripts fall back to a
  system font so they always run.
- **Lengths.** The output is capped at `min(video_duration, audio_duration)`.
  If the song is longer, either loop the footage or trim the lyrics.
- **ffmpeg fallback.** No Python env? `references/ffmpeg_recipes.md` covers
  subtitle burn-in, bars, grade, and audio swap from the command line.

When in doubt, open the matching file under `references/` — they hold the
detail so this playbook stays short.
