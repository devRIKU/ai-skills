# MC gameplay — the Minecraft in-game look

The look: a **first-person view walking through a snow biome at night**, the
real game HUD on screen (hearts, hunger, hotbar, crosshair), two blocky
characters in the distance, and the lyric in a **blocky pixel font with a 3D
slab**. 16:9 by default.

```bash
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style mcgameplay --out reel.mp4
```

It is the blockworld scene (`build_blockworld_scene.py`) with three extras:

1. `"camera": "walk"` — a first-person camera: eye height, forward, small bob
2. `"characters": [...]` — extra block-built characters at given spots
3. `scripts/overlay_hud.py` — the 2D HUD + pixel lyric, burned onto the frames

## The walk camera

```python
cam.location = (0.25*sin(2πu), y0 + (y1-y0)*u, hz + eye + 0.04*sin(24u))
cam.rotation_euler = (radians(88), 0, radians(2*sin(2πu)))
```

`walk_from` → `walk_to` is the path along Y, `eye_height` is 1.6 blocks (a
player's eye), the 88° pitch looks a hair down, and the sine terms are the
walk bob and the sway. Keys every ~8 frames.

## The HUD overlay

`overlay_hud.py` reads the preset's `hud` and `lyrics_style` blocks and
draws, per frame:

| Element | Where | `hud` key |
|---|---|---|
| Hearts (10, first N filled) | left, above the hotbar | `hearts` |
| Hunger (10 drumsticks) | right, above the hotbar | `hunger` |
| Hotbar (9 slots, one selected) | bottom centre | `hotbar_slots`, `slot` |
| Crosshair | centre | `crosshair` |
| Pixel lyric word | `x`, `y` fractions of the frame | `lyrics_style.size/x/y` |

The pixel font is **in the repo**: `scripts/pixelfont.py` is a 5x7 bitmap
font (A-Z, 0-9, punctuation) drawn as blocks, with an `extrude` option that
draws dark copies behind the face — that is the slab look. No font file, no
dependency.

```json
"hud": {"hearts": 3, "hunger": 10, "hotbar_slots": 9, "slot": 0, "crosshair": true},
"lyrics_style": {"size": 0.085, "x": 0.60, "y": 0.72,
                 "color": [0.86, 0.89, 0.96], "shadow": [0.10, 0.13, 0.22]}
```

`size` is a fraction of the frame height, divided by the 7-pixel glyph
height — 0.085 gives a ~9% tall letter. The word is clamped so it never
runs off the right edge.

## The night snow look

| Preset key | Value | Why |
|---|---|---|
| `sky` | dark blue (0.06, 0.09, 0.16) | night |
| `sky_strength` | 0.8 | the night sky is the main light |
| `sun_energy` | 0.7, cool colour | moonlight, not sun |
| `snow_count` | 160 | falling snow (see `blockworld.md`) |
| `grass` / `stone` / `snow` | cold greys and white | snow biome |
| `camera` | `walk` | first person |

## Tuning

| Want | Change |
|---|---|
| Brighter day scene | `sky` → light blue, `sun_energy` 0.7 → 3, `sun_color` warm |
| More damage taken | `hud.hearts` 3 → 1 |
| Lyric lower / bigger | `lyrics_style.y`, `lyrics_style.size` |
| A different biome | `grass`, `stone`, `snow` colours |
| Faster walk | `walk_from`/`walk_to` further apart |
| More characters | add entries to `characters` (`at`, `shirt`, `pants`, `skin`) |

## Notes

- The HUD is drawn **after** the render, so it is cheap: ~0.05 s a frame.
- It works on a `--lite` render too (it scales with the frame height).
- The overlay overwrites the frames in place — re-render before changing the
  HUD, or pass `--out` to a new directory.
