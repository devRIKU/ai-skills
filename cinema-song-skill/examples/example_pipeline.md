# Example pipeline — end to end

This walks the same flow `build.py` runs internally, but calls each stage
script so you can see (and tweak) every step.

## 0. Install

```bash
pip install -r ../requirements.txt
# make sure `ffmpeg` is on your PATH
```

## 1. Gather inputs

- `footage.mp4` — your video
- `song.mp3` — the audio track
- `lyrics.txt` — one line per lyric (no timestamps needed), e.g.:

  ```text
  Headlights cut the rain
  City humming low
  We were chasing something
  We could never name
  ```

You can also use a timed `.lrc` or a `.json` (see `sample_lyrics.json`).

## 2. Align lyrics to time

```bash
python ../scripts/align_lyrics.py \
    --lyrics lyrics.txt \
    --audio  song.mp3 \
    --out    lyrics.timed.json \
    --beats
```

- Plain `.txt` → lines are spread across the song and (with `--beats`) snapped
  to detected musical beats.
- `.lrc` / `.json` → used as-is; `--beats` is ignored.

Output: a JSON array of `{"text", "start", "end"}`.

## 3. Place lyrics into the scene

```bash
python ../scripts/place_lyrics.py \
    --video  footage.mp4 \
    --lyrics lyrics.timed.json \
    --style  ../config/default_style.json \
    --out    staged.mp4
```

This renders each line with a rotating recipe (sky / wall / neon / float /
reflection / glitch) and composites it over the footage. No audio yet.

## 4. Cinematic grade & cuts

```bash
python ../scripts/cinematic_edit.py \
    --video staged.mp4 \
    --audio  song.mp3 \
    --style  ../config/default_style.json \
    --beat-sync \
    --out    graded.mp4
```

Applies letterbox, color grade, vignette, grain, and (with `--beat-sync`)
beat-matched jump cuts with alternating Ken Burns pushes.

## 5. Or just do it all at once

```bash
python ../scripts/build.py \
    --video  footage.mp4 \
    --audio  song.mp3 \
    --lyrics lyrics.txt \
    --style  ../config/default_style.json \
    --beat-sync \
    --out    music_video.mp4
```

`build.py` chains stages 2–4 and muxes the song audio in at the end.

## 6. Tune the look

Edit `../config/default_style.json`:

- Reorder `recipes` to change the placement rhythm.
- Adjust `styles.*.color` / `glow` / `rgb_split` for each placement.
- Change `color_grade`, `vignette`, `film_grain`, `letterbox` for the film look.
- Set `font` to a `.ttf`/`.otf` path for a custom typeface.

Re-run `build.py` — no code changes needed.
