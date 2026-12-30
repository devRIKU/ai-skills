# Dreamscape — the pastel storybook 3D world

The look: a soft pastel sky, clouds you could sit on, a red thread running
through the whole scene, floating hearts and balloons, and **gold serif words
that pop in on the beat** while the camera flies forward. 16:9 by default
(1920x1080) — it is a YouTube/landscape look, but the preset takes any size.

```bash
python scripts/make_reel.py --audio song.mp3 --lyrics lyrics.txt \
    --style dreamscape --out reel.mp4
```

## What the scene is made of

| Part | How it is built | Preset keys |
|---|---|---|
| Sky | World shader: TexCoord → Separate XYZ (Z) → ColorRamp → Background | `sky_top`, `sky_bottom`, `sky_strength` |
| Floor | One 80-unit plane, flat cream | `ground_color` |
| Clouds | `cloud_count` clusters of 3-5 squashed UV spheres (bmesh) | `cloud_count`, `cloud_color` |
| Sun | A big emissive sphere far behind the set | `sun_color` |
| Thread | A bezier curve with bevel depth, snaking through the scene | `thread_points`, `thread_color`, `thread_depth` |
| Hearts | Two spheres + a 45°-rotated cube, emissive red | `hearts`, `heart_color` |
| Balloons | Sphere + thin string cube | `balloons`, `balloon_color` |
| Words | FONT curve, gold metal, **parented to the camera** | `palette`, `metallic`, `roughness`, `font_kind` |
| Camera | Slow forward flight with a sway and a little roll | `cam_from`, `cam_to`, `cam_z`, `lens` |

Everything random is seeded from `seed`, so the same preset always gives the
same world.

## Why the words are parented to the camera

The world flies past; the word has to stay readable. Parenting each text
object to the camera at local `(x, y, -word_dist)` keeps it in frame while
the clouds and thread move behind it — the pop is a plain scale key, exactly
like the typography style:

```
f0-1 → 0.001 | f0 → 0.45 | f0+3 → 1.14 | f0+6 → 1.0 | f1 → 1.0 | f1+4 → 0.001
```

A small seeded offset (`±0.7` in x, `±0.35` in y) stops every word landing on
the same pixel.

## Look-dev notes

- The reference has *two* colours in the sky (teal up, pink down). That is the
  ColorRamp: elements at 0.42 (bottom) and 0.86 (top) in Z.
- Gold reads as gold because `metallic` 0.9 with `roughness` 0.22 and a warm
  sun. If the words look flat brown, raise `sun_energy` or lower `roughness`.
- The red thread is the cheapest object in the scene and the one that ties it
  together — keep it. Move it with `thread_points` (a list of `[x, y, z]`).
- Serif font comes from `font_kind: "serif"`; set `font_path` to use a
  specific face (or a Devanagari/Bengali serif).

## Small VM

`--lite` halves the frame to 960x540 and drops to 8 samples; the compose step
upscales to 1920x1080. Clouds are spheres (16x8 segments), so the geometry is
light — the cost is shading, which is what `samples` controls.

## Common errors

| Symptom | Cause | Fix |
|---|---|---|
| Sky is flat | the world shader nodes did not link | the builder links TexCoord→SeparateXYZ→ColorRamp; check the Blender version has `ShaderNodeTexCoord` |
| Words are black | metal with nothing to reflect | lower `metallic` to ~0.3 or raise `sky_strength` |
| Scene is empty past a point | the camera flew past the content | raise `cam_to`, or lower `cam_from` |
| Clouds are invisible | they are white on a white sky | darken `sky_bottom` or set `cloud_color` to a cream |
