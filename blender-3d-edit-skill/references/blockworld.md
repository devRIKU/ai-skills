# Blender notes — the blockworld (Minecraft-style) scene

What `build_blockworld_scene.py` emits, and the knobs that matter.

## The terrain

A deterministic value-noise heightmap, one **stretched cube per column**:

```python
def noise2(seed, x, y):        # hash -> smooth 2D value noise, 0..1
    ...
h = max(1, round(height_min + noise2(seed, i*noise_freq, j*noise_freq) * (height_max - height_min)))
```

- `grid` columns per side (18 → 324 blocks; 28 → 784).
- `block` is the cube size in Blender units (1.0).
- `seed` — change it for a new landscape, keep it to reproduce one.
- `noise_freq` — 0.16 gives hills about 6 blocks wide; raise it for a busier
  terrain, lower it for long rolling slopes.

Each column is **one object sharing one of three cube meshes** (grass, stone,
snow), so 300+ blocks cost three mesh datablocks. The colour band is chosen
by height:

```python
key = "grass" if h <= height_min + 1 else ("stone" if h < height_max - 1 else "snow")
```

A shared mesh means a shared material — you cannot give one column a grass
top and dirt sides without adding a second object. For this look, height
banding is enough and it keeps the scene cheap.

## The character

Six boxes parented to an empty, built from the same `unit_cube_mesh` helper
but each with its **own** mesh datablock (so each can have its own colour):

| Part | Size (x, y, z) | Centre z |
|---|---|---|
| head | 0.5, 0.5, 0.5 | 1.60 |
| torso | 0.5, 0.28, 0.7 | 1.00 |
| arm_l / arm_r | 0.16, 0.16, 0.62 | 1.00, at x = ±0.33 |
| leg_l / leg_r | 0.18, 0.18, 0.60 | 0.35, at x = ±0.13 |

The root empty sits on top of the centre column:

```python
hz = height_at(grid // 2, grid // 2) * block
root.location = (0, 0, hz)
```

Idle motion, keyed every few frames: the root bobs `±0.04` on a 4 rad/s
sine, and arms/legs rotate about X by `±26°` out of phase — enough to read as
"alive" without a walk cycle.

## The camera path

This is the whole trick. Four keyed poses, interpolated by Blender:

| u (0..1) | Position (relative to the character) | Looks at | Reads as |
|---|---|---|---|
| 0.00 | (-10, -12, +6.5) | (0, 0, 1.4) | wide establishing shot |
| 0.35 | (-4.5, -7.5, +3.0) | (0, 0, 1.3) | low push-in |
| 0.70 | (3.5, -5.0, +2.0) | (0, 0, 1.2) | orbit to the other side |
| 1.00 | (0.5, -2.6, +1.7) | (0, 0, 1.55) | close on the face |

```python
cam.location = (pos[0], pos[1], pos[2] + hz)
look_at(cam, (tgt[0], tgt[1], tgt[2] + hz))
cam.keyframe_insert(data_path="location", frame=f)
cam.keyframe_insert(data_path="rotation_euler", frame=f)
```

Edit the `path` table in `build_blockworld_scene.py` to change the move.
Two rules: keep the camera below the sun (so the light rakes across the
blocks), and never hold a pose for more than ~1.5 s.

`lens` 28 mm is wide on purpose — it exaggerates the near blocks and makes
the world feel big.

## Winter: snow and a snowman

Two optional switches, both off by default, both in
`config/minecraft_winter_preset.json`:

```json
"snow_count": 120, "snowman": true, "snowman_at": [2.6, 0.0]
```

**Snow** is `snow_count` tiny emissive cubes (`0.05-0.11` units), spread over
the terrain at random x/y, each on a straight fall from `height_max*block + 9`
down to the ground. The fall is keyed at 10 points, which reads as linear
motion, with a small sine drift on x. Cost is `snow_count` objects — cheap,
but keep it under ~200 on a small VM.

**The snowman** is a parented empty at `snowman_at`, standing on whatever
column is under it: three stacked white blocks (0.95 / 0.70 / 0.46), two coal
eyes and a carrot nose on the −Y face (the side the camera approaches from).
Its colours are `snowman_color` plus the hard-coded coal and carrot.

For the winter look, pair it with a pale `sky`, a warm low `sun_color` and
white terrain (`grass`/`stone`/`snow` set to whites and cold greys).

## Light and sky

- `sky` is the world background colour (a light blue); `sky_strength` 1.0
  already gives ambient light.
- A single **SUN** light at `sun_energy` 4 with a warm `sun_color`, rotated
  to about 58° elevation, 35° azimuth. Lower the elevation for longer
  shadows (the reference look is a low sun).
- Sun + sky is all the lighting the scene needs. No bounce, no fill: the
  contrast is the look.

## Rendering

Same as the typography scene: EEVEE (`BLENDER_EEVEE_NEXT` → `BLENDER_EEVEE`),
PNG sequence, `scene.render.filepath = "<frames>/frame_"`.

EEVEE shadows are on by default. If a block face looks flat, the sun is too
high — drop its elevation.

## Tuning table

| Want | Change |
|---|---|
| Bigger world | `grid` 18 → 28 (cost: ~2.4x blocks) |
| Taller hills | `height_max` 5 → 8 |
| A different landscape | `seed` |
| Colder / dusk | `sun_color` → (1.0, 0.6, 0.35), `sky` → (0.25, 0.32, 0.55) |
| Night | `sky` → (0.02, 0.03, 0.08), `sun_energy` 0.6 |
| Different hero | `shirt`, `pants`, `skin` colours |

## Errors

| Error | Cause | Fix |
|---|---|---|
| Everything is one colour | materials not assigned to the mesh datablock | each `unit_cube_mesh(name, mat)` takes a material — keep it |
| Character floats or sinks | `hz` computed from a different seed than the terrain | both use the same `seed` and `height_at` |
| Blocks look like a flat plane | `height_max` ≈ `height_min` | widen the range |
| Camera clips through blocks | camera path below the terrain | raise the z values in the `path` table |
