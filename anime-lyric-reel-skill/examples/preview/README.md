# Preview artefacts

What's in here, and how it was made. Nothing here is hand-assembled — every file
is the output of `scripts/`.

```
teaser_10s.mp4                  4-shot teaser, real generated frames, 720×1280
storyboard.jpg                  contact sheet of the same plan
frames/01_naina_two_shot.jpg    shot_001 · device dual_portrait · cue "Naina"
frames/02_zakhm_pe_marham_macro.jpg   shot_002 · macro_detail · "Zakhm pe Marham"
frames/03_phool_pe_shabnam_collage.jpg shot_003 · torn_collage · "Phool pe Shabnam"
frames/04_chand_cosmic.jpg      shot_004 · cosmic_scale · "Chand sa Chehra Tera"
```

## Provenance

- **Lyrics:** `examples/teaser_lyrics.json` — original demo lines, beat-timed.
- **Art direction:** `examples/teaser_direction.json` — four overrides, so the
  devices match the generated frames.
- **Frames:** generated one call per line of `prompts.jsonl` with a text-to-image
  model, at 720×1280, using the prompts in that file unchanged.
- **Audio:** a **synthetic click/pad bed** from `mock_audio.py` at 92 BPM. It is
  there so the cuts are audible; the real pipeline uses the user's song. Do not
  read this as a soundtrack.
- **Render:** `render.py --width 720 --height 1280 --skip-plan`, which is exactly
  the production path apart from the audio bed.

## Regenerate

```bash
cd anime-lyric-reel-skill

# plan + prompts at the teaser's canvas size
python scripts/reel_plan.py --lyrics examples/teaser_lyrics.json --duration 10.2 \
    --bpm 92 --width 720 --height 1280 --out build_teaser \
    --direction examples/teaser_direction.json

# generate build_teaser/frames/*.png from build_teaser/prompts.jsonl
# (then, to reproduce this exact file, copy the four jpgs from frames/ as pngs)

python scripts/mock_audio.py --bpm 92 --seconds 10.2 --out build_teaser/bed.wav
python scripts/render.py --lyrics examples/teaser_lyrics.json --audio build_teaser/bed.wav \
    --build build_teaser --out build_teaser/teaser.mp4 --skip-plan \
    --width 720 --height 1280 --bpm 92
```

For the full-length rehearsal with placeholder cards instead — no image model
involved — see `examples/walkthrough.md` or run `scripts/quickstart.sh`.
