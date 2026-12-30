# Blender 3D Edit Skill

A skill for AI agents: turn a song + a few lyric lines into a 9:16
"3D edit" reel — either **3D kinetic typography** (extruded metal words
popping in on the beat) or a **Minecraft-style blockworld** with a sweeping
camera — rendered headless in Blender and finished with ffmpeg.

Built from five reference clips:

- *"Love Me Not | 3D Typography Edit"* — @hrq.aep1
- *"From the start | Minecraft Blender Edit"* — @puffinontt
- *"Snowman by Sia | Minecraft Blender edit"* — @puffinontt (winter preset)
- a pastel storybook 3D world with gold serif type (attached clip)
- a Minecraft in-game edit with HUD and pixel lyrics (attached clip)

Five looks: `typography`, `blockworld` (+ winter preset), `dreamscape`,
`mcgameplay`. Ask first — `scripts/intake.py` asks the six questions and
writes `brief.json` plus the command.

## Quick start

```bash
pip install -r requirements.txt          # numpy, pillow
# ffmpeg + Blender 4.x on PATH

# one command, typography style
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --out reel.mp4

# one command, blockworld style
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style blockworld --out reel.mp4

# no Blender? 2D fallback (typography only)
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --no-blender --out reel.mp4

# small VM (1-2 vCPU, 2 GB, no GPU): half-res JPEG frames, 8 samples, fast encode
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style typography --no-blender --lite --out reel.mp4

# winter / Christmas blockworld
python scripts/make_reel.py --audio snowman.mp3 --lyrics lyrics.txt \
    --style blockworld --config config/minecraft_winter_preset.json --out winter.mp4

# pastel storybook world, gold serif type (16:9)
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style dreamscape --out reel.mp4

# Minecraft in-game look: walk camera, HUD, pixel lyrics (16:9)
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style mcgameplay --out reel.mp4

# ask the questions first
python scripts/intake.py
```

A lyric file is just lines; `[mm:ss.xx]` stamps are optional:

```
[0:00.25] TURN THE LIGHT
[0:02.25] HOLD THE FRAME
[0:03.75] SAY IT ONCE
```

Try it on the bundled test track first:

```bash
python scripts/make_reel.py --audio assets/sample_audio.wav \
    --lyrics examples/lyrics.txt --style typography --no-blender --out reel.mp4
```

## How it works

```
analyze_audio.py  ->  plan_timeline.py  ->  build_*_scene.py  ->  blender  ->  compose.py  ->  check_reel.py
   beats.json          timeline.json          scene.py           frames/      reel.mp4
```

1. **Beat grid** — spectral flux + comb search over 60-180 BPM (numpy only).
2. **Timeline** — lyrics → word timings, snapped to beats, one word at a time.
3. **Scene** — a standalone Blender Python script, timeline + preset embedded.
4. **Render** — headless EEVEE, PNG sequence.
5. **Compose** — ffmpeg: grade, vignette, grain, H.264 + AAC, faststart.
6. **Check** — 1080x1920, 30 fps, audio, duration.

## File map

| Path | What it is |
|---|---|
| `SKILL.md` | the playbook the agent follows |
| `config/typography_preset.json` | the type look (extrude, metal, camera) |
| `config/minecraft_preset.json` | the blockworld look (seed, grid, sun) |
| `config/minecraft_winter_preset.json` | snow, snowman, cold sky |
| `config/dreamscape_preset.json` | pastel world, gold serif type (16:9) |
| `config/mcgameplay_preset.json` | walk camera, HUD, pixel lyrics (16:9) |
| `scripts/analyze_audio.py` | beat grid + onsets |
| `scripts/plan_timeline.py` | lyrics + beats → word timeline |
| `scripts/build_typography_scene.py` | emits the 3D type `scene.py` |
| `scripts/build_blockworld_scene.py` | emits the voxel `scene.py` |
| `scripts/build_dreamscape_scene.py` | emits the pastel storybook `scene.py` |
| `scripts/overlay_hud.py` | burns the Minecraft HUD + pixel lyric onto frames |
| `scripts/pixelfont.py` | the 5x7 bitmap font |
| `scripts/intake.py` | the ask-first questionnaire → brief.json |
| `scripts/scene_common.py` | shared bpy preamble for both builders |
| `scripts/fake3d_preview.py` | 2D fallback renderer, no Blender needed |
| `scripts/compose.py` | frames + audio → `reel.mp4` |
| `scripts/check_reel.py` | spec check, exit 0 = postable |
| `scripts/make_reel.py` | runs all six stages |
| `scripts/render.sh` | `blender -b -P scene.py` wrapper |
| `scripts/media_to_text.py` | text-only copy: media → PDF/CSV |
| `references/` | style breakdown, bpy notes, beat sync, ffmpeg, Reels specs, small-VM playbook |
| `examples/` | lyric sheet, a real timeline.json, sample-audio generator, walkthrough |
| `assets/` | 6 s test track, its beat CSV, a poster frame, a 6 s preview |

## Requirements

- Python 3.9+, `numpy`, `pillow`
- `ffmpeg` (with libx264 + aac) on PATH
- Blender 4.x on PATH for the 3D render (optional — the 2D fallback needs none)

## Notes

- The bundled audio is synthesised by `examples/make_sample_audio.py` — no
  copyrighted material.
- The lyric lines in `examples/` are placeholders, not the reference songs.
- `scripts/media_to_text.py` converts every media file in a copy of this
  skill to PDF/CSV, for agents that cannot accept binary files.
- Measured on a 1 vCPU / 2 GB VM: the `--lite --no-blender` pipeline takes
  about 5 seconds for a 6 s reel. See `references/small_vm.md`.
