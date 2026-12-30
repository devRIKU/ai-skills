# Blender notes — the 3D typography scene

Everything here is what `build_typography_scene.py` emits, explained, plus
the API details you need when you change it.

## The objects

A text object in Blender is a **curve datablock of type `FONT`**:

```python
cu = bpy.data.curves.new("w0", type="FONT")
cu.body = "TURN"                 # the string
cu.align_x = "CENTER"            # centred on the object origin
cu.align_y = "CENTER"
cu.size = 1.0                    # 1 unit ≈ cap height; camera distance is in these units
cu.extrude = 0.06                # depth of the letters, both sides of the plane
cu.bevel_depth = 0.012           # rounded edge — this is what catches the light
cu.bevel_resolution = 3
cu.font = bpy.data.fonts.load("/path/to/Font.ttf")   # optional

ob = bpy.data.objects.new("w0", cu)
bpy.context.collection.objects.link(ob)
ob.data.materials.append(mat)
ob.rotation_euler = (math.radians(90), 0, 0)   # stand the text up to face the camera
```

Two rules that bite:

- **The text lies in the XY plane by default.** A camera at `-Y` looking at
  `+Y` sees it edge-on unless you rotate the text 90° about X. The builder
  does this for you.
- **`align_y = "CENTER"` centres the glyph box, not the baseline.** Without
  it every word sits on its own baseline and long words look lower than
  short ones.

### Sizing to the frame

The camera's visible width at the text's distance is:

```
vis_w = 2 * cam_dist * (18 / lens) * (width / height)
```

(18 mm = half of Blender's 36 mm sensor; with `sensor_fit = AUTO` the sensor
is applied to the *longer* side, which for 1080x1920 is the height.)

The builder scales any word wider than 86% of that, using
`0.62 * len(text)` as the rough advance width per character at size 1.0. If
you change `lens` or `cam_dist`, the auto-fit follows automatically.

## The material

Principled BSDF, built through nodes:

```python
mat = bpy.data.materials.new("word_0")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
bsdf.inputs["Metallic"].default_value = 0.7
bsdf.inputs["Roughness"].default_value = 0.22
```

- **Chrome / metal**: `metallic` 1.0, `roughness` 0.05-0.15.
- **Painted plastic**: `metallic` 0.0, `roughness` 0.35-0.5.
- **Glow**: set emission. The socket is called **"Emission Color"** in
  Blender 4.x and **"Emission"** in 3.x, so the builder checks both:

```python
for key in ("Emission Color", "Emission"):
    if key in bsdf.inputs:
        bsdf.inputs[key].default_value = (r, g, b, 1.0); break
bsdf.inputs["Emission Strength"].default_value = 2.0
```

Metal needs something to reflect. That is why the scene has a large dark
**backdrop plane** behind the text (`backdrop`, `backdrop_color`). Delete it
and the chrome turns black.

## The animation

Every property is animated with `keyframe_insert`, which is the same thing as
pressing `I` in the viewport:

```python
ob.scale = (1.14, 1.14, 1.14)
ob.keyframe_insert(data_path="scale", frame=37)
```

The pop, per word, keyed on **scale** (frames are 1-based, `f0` = the word's
start frame):

| Frame | Scale | What it reads as |
|---|---|---|
| `f0-1` | 0.001 | not there yet |
| `f0` | 0.45 | the hit |
| `f0+3` | 1.14 | overshoot |
| `f0+6` | 1.00 | settle |
| `f1` | 1.00 | hold until the next word |
| `f1+4` | 0.001 | gone |

Default interpolation is BEZIER, which gives the soft settle for free. Do not
touch the f-curves unless you need to — in Blender 4.4+ the f-curve API moved
to slotted actions, and `action.fcurves` may not exist.

The word also drifts along its local Y from `0.55` to `0.0` across its
lifetime, so it eases toward the lens instead of sitting flat.

## The camera

```python
cam = add_camera(lens=50, loc=(0, -6.5, 0), rot=(math.radians(90), 0, 0))
```

A camera looks down its local **-Z**. Rotating 90° about X points that down
world **+Y**, i.e. at the text from the front. Push-in = move along +Y toward
0; the builder keys location and rotation every ~6 frames:

```python
cam.location = (0.30*sin(2πu), d0 + (d1-d0)*u, 0.10*sin(πu))
cam.rotation_euler = (radians(90), radians(3.0*sin(2πu)), 0)
cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
```

## The lights

Three area/point lights, aimed with `look_at`:

```python
def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
```

- **Key** — warm, up and to the right (`key_energy` 900).
- **Rim** — behind, tinted with the last palette colour (`rim_energy` 700).
  This is what outlines the letters against the dark.
- **Fill** — a cool point light from below-front (`fill_energy` 250).

Energies are for a scene ~1 unit tall at ~6 units from the camera. If you
scale the text or move the camera far, scale the energies with the square of
the distance.

## Render settings

```python
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.fps = 30
scene.render.image_settings.file_format = "PNG"
scene.render.engine = "BLENDER_EEVEE_NEXT"    # 4.2+; falls back to "BLENDER_EEVEE" on 3.x/4.0/4.1
scene.eevee.taa_render_samples = 32
scene.render.use_motion_blur = True
```

`scene.render.filepath` ends with `frame_` and Blender appends
`0001.png, 0002.png …` — exactly the pattern `compose.py` globs.

Run it headless:

```bash
blender -b -P build/scene.py
```

`-b` is background mode, `-P` runs a Python file, and `scene.py` calls
`bpy.ops.render.render(animation=True)` at the end.

## Fonts and non-Latin text

Blender's built-in font (Bfont) is Latin only. For Devanagari, Bengali, Tamil
etc. download a Noto font and point `font_path` at the `.ttf`/`.otf`:

```json
"font_path": "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
```

The 2D fallback (`fake3d_preview.py`) reads the same key.

## Speeding it up

- Lower `samples` (32 → 16) — EEVEE is nearly noise-free anyway.
- Render at 720x1280 and upscale in `compose.py --size` — often enough for a
  phone screen.
- Set `motion_blur` false while iterating on timing, true for the final.

## Common errors

| Error | Cause | Fix |
|---|---|---|
| `TypeError: enum "BLENDER_EEVEE_NEXT" not found` | Blender < 4.2 | the builder already tries `BLENDER_EEVEE` next |
| Scene renders but the text is edge-on | text not rotated 90° about X | the builder sets it; if you hand-edit, keep it |
| Text invisible, camera sees the back | camera on +Y side | camera must sit at `-Y` and look toward `+Y` |
| Everything black except a rim | no backdrop → metal reflects the void | keep `backdrop: true` or lower `metallic` |
| Glyphs are boxes | font has no such glyphs | set `font_path` |
