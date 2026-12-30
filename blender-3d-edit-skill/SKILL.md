---
name: blender-3d-edit-skill
description: Build 9:16 short-form "3D edit" reels the way Blender editors make them — extruded 3D kinetic typography synced word-by-word to a song (the "3D Typography Edit" look) and blocky Minecraft-style animated scenes with a sweeping camera (the "Minecraft Blender Edit" look) — rendered headless in Blender and finished with ffmpeg. Use whenever the user asks for a 3D typography edit, kinetic type lyric reel, Minecraft-style animation, a Blender-rendered reel, "a video like this Instagram reel" with 3D text or blocky worlds, or an edit whose lyrics pop in on the beat.
---

# Blender 3D Edit Skill

Two looks, one pipeline. Both are short vertical reels where the *render* is
the edit: the type or the world is built in 3D, the camera moves on a
keyframe curve, and every change lands on a beat.

- **Typography edit** — one word at a time, extruded and beveled, metallic,
  popping in on the beat against a dark backdrop, camera slowly pushing in.
  (Reference reel: *"Love Me Not | 3D Typography Edit"*, @hrq.aep1.)
- **Blockworld edit** — a voxel landscape with a block-built character, a low
  warm sun, and a camera that sweeps from a wide establishing shot to a
  close-up on the face. (Reference reels: *"From the start | Minecraft Blender
  Edit"* and *"Snowman by Sia | Minecraft Blender edit"*, @puffinontt.)
- **Blockworld, winter** — the same scene in snow: white terrain, falling
  snow, a blocky snowman, a cold sky and a warm low sun
  (`config/minecraft_winter_preset.json`).

Everything here is headless: no GUI, no After Effects, no manual keyframing.
Python writes a Blender scene, Blender renders PNG frames, ffmpeg composes
them with the song.

## When to use this skill

- The user shares a reel/edit and says "make me something like this", and the
  edit is 3D text or blocky Minecraft-style animation.
- They ask for a kinetic typography lyric reel, a 3D type poster animation,
  a Minecraft-style render, or "lyrics popping on the beat".
- They want a seasonal/Christmas Minecraft edit — use the winter preset.
- They have a song and want a 6-15 s vertical edit out of it.

Not for this skill: burning lyrics onto live footage (use a lyric-overlay
approach), or a plain subtitle pass.

## What you need from the user

| Input | Notes |
|---|---|
| **Song** (`.mp3`/`.wav`/`.m4a`) | The audio to sync to. Ask for the exact file. |
| **Lyric lines** (plain text) | One line per beat-group; `[mm:ss.xx]` stamps optional — unstamped lines snap to the beat grid. |
| **Style** | `typography` or `blockworld`. |
| **Length** | If not given, cut to 8-12 s (about 4-6 lyric lines). |

Ask for these once, together, then build. Do not stall on styling details —
the presets already carry a good look, and tuning them is one JSON edit.

## The pipeline

Six stages, each a script you can run alone. `make_reel.py` runs all six.

```
analyze_audio.py  ->  plan_timeline.py  ->  build_*_scene.py  ->  blender  ->  compose.py  ->  check_reel.py
   beats.json          timeline.json          scene.py           frames/      reel.mp4
```

**One command (Blender installed):**

```bash
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --out reel.mp4
```

**One command without Blender** (2D fallback renderer, typography only —
good for checking timing before a real render):

```bash
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --no-blender --out reel.mp4
```

**On a small VM** (1-2 vCPU, 2 GB, no GPU) add `--lite`: half-res JPEG frames,
8 samples, no motion blur, fast encode, upscaled to 1080x1920 at the end.
The whole pipeline then runs in ~5 seconds without Blender:

```bash
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --no-blender --lite --out reel.mp4
```

### Stage 1 — beat grid

```bash
python scripts/analyze_audio.py song.mp3 --out build/beats.json --csv build/beats.csv
```

Spectral-flux onset envelope, then a comb search over 60-180 BPM for tempo
and phase. Gives `bpm`, a beat grid (`beats`), and the strong onsets. No
librosa, no external model — numpy and ffmpeg only.

### Stage 2 — word timeline

```bash
python scripts/plan_timeline.py --lyrics lyrics.txt --beats build/beats.json \
    --out build/timeline.json
```

Splits each line into words, spaces them evenly across the line, snaps word
starts to the nearest beat inside `--snap-tol` (default 0.09 s), and gives
every word a `display_end` — the next word's start — which is what produces
the "one word at a time" feel. `--beats-per-line 2` controls unstamped lines.

`timeline.json` is the single source of truth for every later stage: words,
lines, beats, and `cuts` (every 4th beat) for anyone who wants hard cuts.

### Stage 3 — scene script

```bash
# typography
python scripts/build_typography_scene.py --timeline build/timeline.json \
    --config config/typography_preset.json --out build/scene.py --frames-dir build/frames

# blockworld
python scripts/build_blockworld_scene.py --timeline build/timeline.json \
    --config config/minecraft_preset.json --out build/scene.py --frames-dir build/frames
```

The builder emits a **standalone** `scene.py` with the timeline and the
preset embedded as JSON. Copy it anywhere and render it. Edit the preset and
re-run the builder to change the look — never hand-edit scene.py.

### Stage 4 — render

```bash
bash scripts/render.sh build/scene.py      # or: blender -b -P build/scene.py
```

Writes `build/frames/frame_0001.png ...`. EEVEE is the default on purpose: a
6-12 s 1080x1920 sequence renders in minutes, where Cycles would take an
hour. See `references/blender_typography.md` for the API notes and
`references/blockworld.md` for the voxel scene.

If Blender is not installed, use the fallback:

```bash
python scripts/fake3d_preview.py --timeline build/timeline.json \
    --config config/typography_preset.json --out build/frames
```

Same file naming, same frame count — `compose.py` cannot tell the difference.

### Stage 5 — compose

```bash
python scripts/compose.py --frames build/frames --audio song.mp3 \
    --out reel.mp4 --cover 1.2 --cover-out cover.png
```

ffmpeg: slight contrast/saturation lift, vignette, film grain, yuv420p,
H.264 CRF 18, AAC 192k, `+faststart`. Add `--size 540x960 --crf 27` for a
light preview copy.

### Stage 6 — check

```bash
python scripts/check_reel.py reel.mp4 --expect-duration 6.0
```

Checks the 1080x1920 frame, 30 fps, an audio stream, and the length. Exit 0
means it is postable.

## Tuning the look

Both presets are plain JSON — change numbers, re-run stage 3, re-render.

| Want | Change in the preset |
|---|---|
| Thicker, chunkier 3D letters | `extrude` 0.06 → 0.12, `bevel` 0.012 → 0.02 |
| Chrome / mirror metal | `metallic` 0.7 → 1.0, `roughness` 0.22 → 0.08 |
| Matte paper letters | `metallic` 0 → 0, `roughness` 0.8 |
| Letters that glow | `emission` 0 → 2.0 (and keep `metallic` low) |
| Faster push-in | `cam_push` 0.12 → 0.25 |
| Wider lens / more drama | `lens` 50 → 35, `cam_dist` 6.5 → 4.5 |
| Different palette | edit `palette` (one colour per lyric line) |
| Bigger terrain | `grid` 18 → 28, `height_max` 5 → 8 |
| Different world | `seed` (integer — a new landscape every time) |
| Longer day / warmer sun | `sun_energy` 4 → 7, `sun_color` warmer |
| Snow | use `config/minecraft_winter_preset.json`; `snow_count` 0 → 120 |
| A snowman | `"snowman": true`, position in `snowman_at` |
| Force a render engine | `"engine": "BLENDER_WORKBENCH"` or `"CYCLES"` |

## Quality bar — check before delivering

- [ ] Vertical 1080x1920, 30 fps, audio present (`check_reel.py` passes).
- [ ] Every word change lands within ~50 ms of a beat or an onset.
- [ ] No word is on screen for less than 0.12 s (below that it flickers).
- [ ] Longest word fits the frame (the builder scales it; verify one frame).
- [ ] The camera never stops moving — a static frame reads as a screenshot.
- [ ] The first frame is readable as a cover (export `--cover`).
- [ ] Length is 6-15 s unless the user asked otherwise.
- [ ] On a small VM the reel was built with `--lite` (full preset only if the machine can take it).

## Failure modes and fixes

| Symptom | Cause | Fix |
|---|---|---|
| Words all land off-beat | BPM found at half or double time | Pass `--beats-per-line 4` / re-check `bpm` in beats.json |
| Word is clipped by the frame | very long word + big `extrude` | builder auto-scales; lower `text_size` too |
| Frame is black | EEVEE engine name mismatch on an old Blender | `scene.py` already tries both engine ids; check Blender ≥ 3.6 |
| Render takes forever | Cycles was forced on | keep `BLENDER_EEVEE*`; lower `samples` 32 → 16 |
| Non-Latin lyrics show as boxes | built-in font has no Indic glyphs | set `"font_path"` to a Noto font file |
| Blender missing | — | use `--no-blender` (typography) or install Blender 4.x |
| File too heavy | grain + CRF 18 | `compose.py --crf 24 --grain 2` |

## What is in this package

```
SKILL.md                          this playbook
README.md                         quick start + file map
requirements.txt                  numpy, pillow (ffmpeg + Blender are external)
config/
  typography_preset.json          the type look
  minecraft_preset.json           the blockworld look
  minecraft_winter_preset.json    snow, snowman, cold sky — the Christmas edit
scripts/
  analyze_audio.py                beat grid + onsets (numpy only)
  plan_timeline.py                lyrics + beats -> word timeline
  build_typography_scene.py       emits the 3D type scene.py
  build_blockworld_scene.py       emits the voxel scene.py
  scene_common.py                 the shared bpy preamble both builders emit
  fake3d_preview.py               2D fallback renderer (no Blender needed)
  compose.py                      frames + audio -> reel.mp4
  check_reel.py                   spec check
  make_reel.py                    runs all six stages
  render.sh                       headless blender wrapper
  media_to_text.py                make a text-only copy (media -> PDF/CSV)
references/
  style_breakdown.md              what the two reference edits actually do
  blender_typography.md           the bpy recipe: text, material, camera, render
  blockworld.md                   voxel terrain, character, camera path
  beat_sync.md                    timing rules that make it feel musical
  ffmpeg_recipes.md               compose recipes and one-off commands
  instagram_specs.md              what the platform wants
  small_vm.md                     the 1-vCPU playbook, with measured timings
examples/
  lyrics.txt                      sample lyric sheet (stamped)
  timeline_example.json           a real timeline.json output
  make_sample_audio.py            synthesises the test track
  walkthrough.md                  the two full runs, with real numbers
assets/
  sample_audio.wav                6 s 120 BPM test track (royalty-free)
  sample_beats.csv                beat grid for it
  sample_frame.png                a real frame from the preview render
  preview.mp4                     6 s preview of the typography look
```

## Read next

- First time on this look → `references/style_breakdown.md`, then run the
  walkthrough in `examples/walkthrough.md`.
- Writing a new scene → `references/blender_typography.md` or
  `references/blockworld.md`.
- Timing feels off → `references/beat_sync.md`.
- Export / platform questions → `references/ffmpeg_recipes.md` and
  `references/instagram_specs.md`.
- Slow machine, no GPU, or a render that will not start → `references/small_vm.md`.
