# ai-skills

It contains skills that i use myself.

Each skill is self-contained: a `SKILL.md` playbook for the agent, runnable
reference code, a config layer you can retune, and references that explain the
craft behind the defaults.

## Skills

### 🎞️ [anime-lyric-reel](anime-lyric-reel-skill/)

Turn any song into a vertical anime-style lyric reel. Splits lyrics into 1–5 word
cues, plans one painterly tableau per cue (with an image prompt for each), then
animates them with beat-accurate cuts, a sepia film grade, letterbox bars and a
small serif subtitle in the bottom bar.

- Image-model-driven frames, with a **mock mode** that rehearses the whole edit
  in seconds before spending any image generation.
- `scripts/render.py` runs plan → frames → animate → grade in one command.
- Preview: [`examples/preview/`](anime-lyric-reel-skill/examples/preview/) has a
  generated 4-shot teaser and storyboard.

```bash
bash anime-lyric-reel-skill/scripts/quickstart.sh     # zero-config demo
```

### 🎬 [cinema-song-skill](cinema-song-skill/)

Turn existing footage into a cinematic music video: lyrics burned into the world
of the shot (sky, walls, reflections, neon), plus Ken Burns moves, beat-synced
cuts, colour grade, vignette, grain and letterbox.

```bash
python cinema-song-skill/scripts/build.py --video footage.mp4 --audio song.mp3 \
    --lyrics lyrics.txt --style cinema-song-skill/config/default_style.json \
    --beat-sync --out music_video.mp4
```
