# ffmpeg recipes — no-Python quick edits

The Python scripts are the main path, but sometimes you just want a one-liner.
These ffmpeg recipes cover the same ground for quick jobs. All assume
`ffmpeg` is on your `PATH`.

> Tip: chain filters with commas inside a single `-vf` when possible; split
> with `;` only when a filter needs its own output stream.

---

## 1. Burn timed lyrics as subtitles
Put your lyrics in an `.srt`/`.ass` file, then:

```bash
ffmpeg -i footage.mp4 -vf "subtitles=lyrics.srt" -c:a copy out.mp4
```

For styled, "placed" text (not just a bottom bar), use an `.ass` subtitle with
`\pos(x,y)` and color tags — that's the closest CLI analog to the skill's
per-recipe placement. Example `.ass` line:

```
Dialogue: 0,0:00:00.00,0:00:03.40,Default,,0,0,0,,{\pos(960,160)\c&HFFFFFF&\b1}Headlights cut the rain
```

Burn it:

```bash
ffmpeg -i footage.mp4 -vf "ass=lyrics.ass" -c:a copy out.mp4
```

---

## 2. Add letterbox (cinema) bars
```bash
# 2.39:1-ish via scale + pad. For 1920x1080 -> ~824px tall active area.
ffmpeg -i footage.mp4 -vf "scale=1920:-1,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" -c:a copy out.mp4
```

Or simpler, draw black bars with `drawbox` (keeps resolution):

```bash
ffmpeg -i footage.mp4 -vf "drawbox=y=0:h=120:w=iw:t=fill:c=black,drawbox=y=ih-120:h=120:w=iw:t=fill:c=black" -c:a copy out.mp4
```

---

## 3. Color grade (contrast / saturation / warmth)
```bash
ffmpeg -i footage.mp4 -vf \
  "eq=contrast=1.08:saturation=1.14:brightness=0.0, \
   colorbalance=rs=0.06:gs=0.0:bs=-0.06" -c:a copy out.mp4
```
- `eq` → contrast/saturation/brightness.
- `colorbalance` → warm (raise R, lower B) or cool (opposite).

---

## 4. Vignette
```bash
ffmpeg -i footage.mp4 -vf "vignette=PI/4:0.55" -c:a copy out.mp4
```
First arg is angle (PI/4 ≈ soft), second is strength.

---

## 5. Film grain
```bash
ffmpeg -i footage.mp4 -vf "noise=alls=12:allf=t" -c:a copy out.mp4
```
`alls` = luma+chroma strength; `allf=t` = temporal (per-frame) noise.

---

## 6. Beat-synced cuts (manual)
Find beats, then cut on them with `select`/`trim` + `concat`. Quick version —
just speed-ramp to the song's average tempo:  (placeholder: replace `1.0` with
your BPM/60)

```bash
ffmpeg -i footage.mp4 -vf "setpts=1.0*PTS" -c:a copy out.mp4
```

For true beat cuts, generate a `concat` list of beat-length subclips:

```bash
# list beats (e.g. with librosa or a DAW), then:
ffmpeg -i footage.mp4 -filter_complex \
  "[0:v]trim=0:1.2,setpts=PTS-STARTPTS[v0]; \
   [0:v]trim=1.2:2.5,setpts=PTS-STARTPTS[v1]; \
   [v0][v1]concat=n=2:v=1[v]" -map "[v]" -c:a copy out.mp4
```

---

## 7. Replace / add the song audio
```bash
# replace video's audio with the track
ffmpeg -i footage.mp4 -i song.mp3 -c:v copy -map 0:v:0 -map 1:a:0 -shortest out.mp4

# normalize the song so it sits well under the mix
ffmpeg -i song.mp3 -af "loudnorm=I=-14:TP=-1.5:LRA=11" song_norm.mp3
```

---

## 8. Ken Burns (slow zoom) in ffmpeg
```bash
# 1.15x zoom over 8s, slight pan
ffmpeg -i footage.mp4 -vf "zoompan=z='min(zoom+0.0015,1.15)':d=240:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080" -c:a copy out.mp4
```
`d` is duration in frames (240 ≈ 8s @30fps). Keep `z` growth tiny.

---

### When to prefer the Python scripts
The ffmpeg route is great for quick, single-effect passes, but it can't
**cycle placement recipes per lyric**, **snap plain text to beats**, or
**composite glowing/glitch/reflection text** without a lot of hand-authored
`.ass`. For the full "lyrics living in the scene" effect, use
`scripts/build.py`.
