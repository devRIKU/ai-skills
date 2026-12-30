# ffmpeg recipes

`compose.py` builds the main command for you. These are the pieces, and the
one-offs you will want around it.

## The compose filter chain

```
[0:v] scale=540:960:flags=lanczos,          (only with --size)
      eq=contrast=1.06:saturation=1.12:brightness=0.01,
      vignette=angle=PI/5,
      noise=alls=6:allf=t,
      fade=t=out:st=5.5:d=0.5,              (only with --fade-out)
      format=yuv420p
```

Then:

```bash
ffmpeg -y -framerate 30 -i build/frames/frame_%04d.png -i song.mp3 \
  -filter_complex "[0:v]<chain>[v]" -map "[v]" -map 1:a \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -shortest -movflags +faststart reel.mp4
```

- `-shortest` trims the video to the audio (or the reverse) — keep it.
- `+faststart` moves the moov atom to the front so it plays while uploading.
- `noise=allf=t` is temporal grain — it is what makes it read as film, and it
  is also what makes the file big. Drop it (`--grain 0`) for a small file.
- `vignette=angle=PI/5` is the default strength; `PI/4` is stronger.

## Sizes

| Use | Command |
|---|---|
| Final post | `--crf 18` (default) — ~10-65 MB for 6 s |
| Chat preview | `--size 540x960 --crf 27 --grain 4` — a few hundred KB |
| Smallest that still looks right | `--crf 24 --grain 2` |
| Small VM, upscaling a lite render | `--size 1080x1920 --preset veryfast --crf 22 --grain 0 --threads 2` — ~4 s, ~0.4 MB |

## One-off commands

**Cover still from the frames**

```bash
ffmpeg -y -i build/frames/frame_0037.png -frames:v 1 cover.png
```

**Cover still from the finished reel**

```bash
ffmpeg -y -ss 1.2 -i reel.mp4 -frames:v 1 cover.png
```

**Check what the file actually is**

```bash
ffmpeg -hide_banner -i reel.mp4          # duration, resolution, fps, streams
python scripts/check_reel.py reel.mp4     # the same, with pass/fail
```

**Trim a render to a section**

```bash
ffmpeg -y -ss 2.0 -to 5.0 -i reel.mp4 -c copy cut.mp4
```

**Concat two reels**

```bash
printf "file 'a.mp4'\nfile 'b.mp4'\n" > list.txt
ffmpeg -y -f concat -safe 0 -i list.txt -c copy joined.mp4
```

**Mute / replace the audio**

```bash
ffmpeg -y -i reel.mp4 -an -c:v copy silent.mp4
ffmpeg -y -i reel.mp4 -i new_song.mp3 -map 0:v -map 1:a -c:v copy -c:a aac -shortest out.mp4
```

**Extract the audio of a reference reel you were sent**

```bash
ffmpeg -y -i reference.mp4 -vn -ac 1 -ar 22050 ref.wav
python scripts/analyze_audio.py ref.wav --out beats.json
```

That last one is the fastest way to match a reference's tempo: analyse its
audio, then plan your own lyrics against that grid.

## Notes

- The PNG sequence is lossless and large (~2-4 MB a frame at 1080x1920).
  Delete `build/frames` once the reel is done.
- `-preset slow` only affects encoding time, not quality at a given CRF.
- If `ffmpeg` reports `height not divisible by 2`, the `--size` was odd —
  use even numbers.
