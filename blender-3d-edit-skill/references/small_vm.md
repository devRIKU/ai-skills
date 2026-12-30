# Running on a small VM

"Small VM" here means 1-2 vCPU, 1-2 GB RAM, no GPU, no swap to spare. Every
number below was measured on exactly that (1 vCPU, 2 GB, Debian, no GPU),
180 frames, 6 seconds at 30 fps.

## The one flag: `--lite`

```bash
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --no-blender --lite --out reel.mp4
```

`--lite` swaps the preset for a small-VM profile, renders half-size JPEG
frames, then upscales in ffmpeg:

| Setting | Full | `--lite` | Why |
|---|---|---|---|
| Frame size | 1080x1920 | 540x960 | 4x fewer pixels |
| Samples (Blender) | 32 | 8 | 4x less shading work |
| Motion blur | on | off | it re-renders the frame per sample |
| Frame format | PNG | JPEG q88 | ~10x faster to write, ~50x smaller |
| x264 preset | slow | veryfast | 3-5x faster encode |
| CRF | 18 | 22 | smaller file, visually the same at 1080p |
| Grain | 6 | 0 | grain is what makes the file big |
| Output size | 1080x1920 | 1080x1920 | upscaled back with lanczos |

## Measured cost (1 vCPU, 2 GB, no GPU)

| Step | Full | `--lite` |
|---|---|---|
| 2D renderer, 180 frames | 11.4 s (1080x1920 PNG) | **1.0 s** (540x960 JPEG) |
| ffmpeg compose | ~40 s, 65 MB | **4.0 s**, 0.4 MB |
| Whole pipeline (`--no-blender --lite`) | — | **5.3 s** |

The 2D renderer went from 22.8 s to 11.4 s before `--lite` even applies,
because each word is now drawn **once** into a sprite and the frames only
resize and paste it (no text drawing, no blur per frame).

## Blender on a small VM

Blender is the expensive step. With `--lite` the scene is 540x960, 8 samples,
no motion blur, JPEG out — a 180-frame sequence lands in a few minutes on one
core instead of tens of minutes. Two more things help:

```bash
blender -b --factory-startup -noaudio -P build/scene.py
```

- `--factory-startup` skips the user preferences and add-ons.
- `-noaudio` skips opening an audio device (fails silently on headless boxes).

Both are already in `scripts/render.sh` and in `make_reel.py`.

Inside the scene, `--lite` also sets `threads: 2` (so Blender does not try to
spawn a thread per reported core) and `use_persistent_data = True` (the scene
is not re-uploaded for every frame).

### If EEVEE will not start

Blender 4.2+ (EEVEE Next) needs an OpenGL/Vulkan context. A headless VM with
no GPU can refuse to open one. In order of preference:

1. **Software GL** — usually works, slower:
   ```bash
   LIBGL_ALWAYS_SOFTWARE=1 blender -b --factory-startup -noaudio -P build/scene.py
   ```
2. **Workbench engine** — flat, fast, no materials to speak of. Good enough
   for the blockworld; set `"engine": "BLENDER_WORKBENCH"` in the preset.
3. **Cycles on CPU** — set `"engine": "CYCLES"`, `"samples": 16`. Correct,
   but minutes per second of video.
4. **Skip Blender** — `--no-blender` renders the typography edit in 2D with
   Pillow, in about a second. It is a real option, not a toy: it produced the
   preview that ships in `assets/`.

`"engine"` in the preset is tried first, then `BLENDER_EEVEE_NEXT`, then
`BLENDER_EEVEE`.

## Disk and memory

- PNG at 1080x1920 is ~2-4 MB a frame → 180 frames is ~500 MB.
  JPEG at 540x960 is ~20 KB → ~4 MB. Delete `build/frames` when the reel is done.
- The frame directory is the only big thing the pipeline writes.
- The 2D renderer peaks around 200 MB; ffmpeg around 300 MB at 1080x1920.
- `compose.py --threads 2` keeps x264 inside a 2-core budget.

## The order to try things

1. `--no-blender --lite` — 5 seconds, tells you if the timing works.
2. `--lite` with Blender — the real render, minutes.
3. Full preset — only when you have the machine for it.

Never start with the full preset on a small VM: the first render is the one
you will throw away.
