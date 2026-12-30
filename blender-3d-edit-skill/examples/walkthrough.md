# Walkthrough — both styles, end to end

These are the exact commands that produced `assets/preview.mp4` (6 s, 12
words, 120 BPM test track). Copy them, then swap in the user's song and
lyrics.

Everything runs from the skill root.

## 0. Setup

```bash
pip install -r requirements.txt      # numpy, pillow
# plus: ffmpeg on PATH, and Blender 4.x for the 3D render
```

## 1. Typography edit

### Beat grid

```bash
python scripts/analyze_audio.py assets/sample_audio.wav \
    --out build/beats.json --csv build/beats.csv
```

```
duration 6.00s | bpm 120.9 | 12 beats | 12 onsets -> build/beats.json
```

### Word timeline

`examples/lyrics.txt`:

```
[0:00.25] TURN THE LIGHT
[0:02.25] HOLD THE FRAME
[0:03.75] SAY IT ONCE
[0:05.25] STAY TILL DAWN
```

```bash
python scripts/plan_timeline.py --lyrics examples/lyrics.txt \
    --beats build/beats.json --out build/timeline.json
```

```
timeline: 4 lines, 12 words, 6.00s -> build/timeline.json
```

The result is `examples/timeline_example.json`. The first words:

| word | start | display_end |
|---|---|---|
| TURN | 0.250 | 0.917 |
| THE | 0.917 | 1.583 |
| LIGHT | 1.583 | 2.250 |
| HOLD | 2.250 | 2.722 |
| THE | 2.722 | 3.218 |
| FRAME | 3.218 | 3.750 |

### Scene, render, compose

```bash
python scripts/build_typography_scene.py --timeline build/timeline.json \
    --config config/typography_preset.json \
    --out build/scene.py --frames-dir build/frames

blender -b -P build/scene.py            # writes build/frames/frame_0001.png …

python scripts/compose.py --frames build/frames --audio assets/sample_audio.wav \
    --out reel.mp4 --cover 0.5 --cover-out cover.png

python scripts/check_reel.py reel.mp4 --expect-duration 6.0
```

```
reel: reel.mp4
  6.00s | 1080x1920 | 30.0 fps | audio=True
  [PASS] video stream
  [PASS] audio stream
  [PASS] resolution 1080x1920
  [PASS] fps 30
  [PASS] duration <= 180s
  [PASS] duration matches timeline (6.00s)
```

**Without Blender**, the same timing in about 25 seconds:

```bash
python scripts/make_reel.py --audio assets/sample_audio.wav \
    --lyrics examples/lyrics.txt --style typography --no-blender \
    --out reel.mp4
```

That is what produced `assets/preview.mp4` (downscaled to 540x960 for the
package — a full 1080x1920 compose at CRF 18 was 65 MB).

## 2. Blockworld edit

Same song, same timeline — only the scene changes.

```bash
python scripts/build_blockworld_scene.py --timeline build/timeline.json \
    --config config/minecraft_preset.json \
    --out build/scene_block.py --frames-dir build/frames

blender -b -P build/scene_block.py

python scripts/compose.py --frames build/frames --audio assets/sample_audio.wav \
    --out blockworld.mp4
```

The preset `seed` picks the landscape — change it and re-run the builder for
a new one. `grid` 18 → 28 makes the world bigger; `height_max` 5 → 8 makes
the hills taller.

## 3. Tuning round-trip

Change one number, re-run two commands:

```bash
# make the letters chrome instead of satin metal
python - <<'EOF'
import json
p = "config/typography_preset.json"
c = json.load(open(p)); c["metallic"] = 1.0; c["roughness"] = 0.08
json.dump(c, open(p, "w"), indent=2)
EOF

python scripts/build_typography_scene.py --timeline build/timeline.json \
    --config config/typography_preset.json --out build/scene.py --frames-dir build/frames
blender -b -P build/scene.py
python scripts/compose.py --frames build/frames --audio assets/sample_audio.wav --out reel.mp4
```

## 4. Working from a reference reel

If the user sends a reel and you want to match its tempo:

```bash
ffmpeg -y -i reference.mp4 -vn -ac 1 -ar 22050 ref.wav
python scripts/analyze_audio.py ref.wav --out ref_beats.json
python scripts/plan_timeline.py --lyrics my_lyrics.txt --beats ref_beats.json \
    --out build/timeline.json
```

Your words now land on the reference's beat grid.

## What good looks like

- The first frame has a readable word (or the character) on screen.
- Word changes hit the beat — scrub `build/frames` at 30 fps to check.
- The camera never stops.
- The last frame loops back into the first without a jump.
- 6-15 s, 1080x1920, audio present — `check_reel.py` says PASS on all six.
