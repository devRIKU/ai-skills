# 🎬 Cinema Song Skill

> Turn any video into a cinematic, music-video-style edit — lyrics burned into
> the *world* of the shot (sky, walls, reflections, neon glow) with film-grade
> cuts, color, and grain.

This is an **Agent Skill** (Claude-style `SKILL.md` + reference code). An AI
agent uses `SKILL.md` as its playbook; the `scripts/` are real, runnable Python
you can also drive yourself.

---

## What it does

1. **Aligns lyrics to time** — from plain text, `.lrc`, or `.json` — snapping
   words to the song's beats so they land *with* the music.
2. **Places lyrics in interesting places** — a rotating set of "recipes"
   (sky / wall / neon / float / reflection / glitch) drops the text into
   readable, contrast-aware zones of each frame.
3. **Applies cinematic edits** — letterbox bars, color grade, vignette, film
   grain, and beat-synced cuts with alternating Ken Burns moves.

---

## Folder map

```
cinema-song-skill/
├── SKILL.md                     # the agent playbook (start here)
├── README.md                    # you are here
├── requirements.txt             # python deps
├── config/
│   └── default_style.json       # tunable presets (colors, recipes, grade)
├── scripts/
│   ├── align_lyrics.py          # text/lrc/json -> timed segments
│   ├── place_lyrics.py          # render lyrics into the scene
│   ├── cinematic_edit.py        # Ken Burns, grade, vignette, grain, cuts
│   └── build.py                 # one-command orchestrator
├── references/
│   ├── lyric_placement.md       # the "interesting places" philosophy
│   ├── cinematic_techniques.md  # what each edit does & when
│   └── ffmpeg_recipes.md        # CLI equivalents
└── examples/
    ├── example_pipeline.md      # end-to-end walkthrough
    └── sample_lyrics.json       # demo timed lyrics
```

---

## Install

```bash
pip install -r cinema-song-skill/requirements.txt
```

You'll also want **ffmpeg** on your `PATH` (MoviePy shells out to it).
Most systems: `brew install ffmpeg` / `apt install ffmpeg`.

---

## Use it (agent)

Just talk to the agent naturally:

- *"Edit my drone clip to this song and make the lyrics float in the sky."*
- *"Make a lyric video from this footage — cinematic, neon style."*
- *"Burn the words onto the walls in the shot and cut on the beat."*

The agent reads `SKILL.md`, runs the pipeline, and tunes `default_style.json`
to match the song's mood.

---

## Use it (manually)

```bash
python cinema-song-skill/scripts/build.py \
    --video  footage.mp4 \
    --audio  song.mp3 \
    --lyrics lyrics.txt \
    --out    music_video.mp4 \
    --style  cinema-song-skill/config/default_style.json \
    --beat-sync
```

See [`examples/example_pipeline.md`](examples/example_pipeline.md) for the
stage-by-stage version and per-script flags.

---

## Make it yours

Open [`config/default_style.json`](config/default_style.json) and tweak:

- `recipes` — which placements rotate through the song, and in what order.
- `styles` — per-recipe color, stroke, glow, glitch, flip, skew.
- `color_grade` / `vignette` / `film_grain` / `letterbox` — the film look.
- `font` — point at your own `.ttf`/`.otf` for handwritten/stencil/display type.

License: inherits the repository `LICENSE`. Have fun cutting.
