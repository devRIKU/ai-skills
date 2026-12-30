# Style breakdown — what the two reference edits actually do

The skill was built from two Instagram reels the user shared. Both are short
vertical edits where the *render itself* is the edit: nothing is filmed, the
whole frame is generated in 3D and cut to the song.

## Reference 1 — "Love Me Not | 3D Typography Edit"

- Creator: **@hrq.aep1** · posted 2026-12-24 · ~128k likes, ~1.15M plays
- Caption: *"Love Me Not | 3D Typography Edit — Edited using Blender"*
- Tags: `#edit #3dtypography #typography #motiongraphics #musicvideo #lyrics #blender #blender3d #aftereffects`

What it does, broken into the pieces this skill reproduces:

| Element | The choice | Where it lives here |
|---|---|---|
| Type | One word (sometimes two) at a time, all caps, heavy grotesque, centred | `plan_timeline.py` + `build_typography_scene.py` |
| Depth | Real extrusion + a beveled edge, so the letters catch light | `extrude`, `bevel` in `typography_preset.json` |
| Material | Glossy metal / chrome; a strong specular highlight sliding across the face | `metallic`, `roughness`, the three lights |
| Set | Dark, near-empty backdrop — the letters are the only object | `bg`, `backdrop` |
| Entrance | Scale pop with an overshoot (~1.14x) that settles in 5-6 frames | `key(ob,"scale",…)` in the builder |
| Hold | The word stays until the next one starts, drifting a little toward the lens | `display_end` + the location keys |
| Camera | Slow continuous push-in with a small roll and drift — never static | `cam_push`, `cam_roll_deg` |
| Finish | Slight contrast lift, vignette, fine grain, motion blur | `compose.py`, `motion_blur` |

The edit is "lyrics-driven": the word that is on screen is the word being
sung, and the change of word is the cut. That is why the beat grid matters
more than any single visual.

## Reference 2 — "From the start | Minecraft Blender Edit"

- Creator: **@puffinontt** · posted 2026-12-12 · ~840k likes, ~6.1M plays
- Caption: *"From the start | Minecraft Blender Edit"*
- Tags: `#minecraftanimation #minecraft #minecraftedit #fyp #laufey`

What it does, and how this skill reproduces it:

| Element | The choice | Where it lives here |
|---|---|---|
| World | A blocky voxel landscape, one flat colour per height band | `build_blockworld_scene.py`, `grass`/`stone`/`snow` |
| Character | Built from a handful of boxes — head, torso, two arms, two legs | `box(...)` calls in the builder |
| Motion | Idle bob + arm/leg swing, keyed every few frames | the swing loop in the builder |
| Light | A low warm sun against a cool blue sky — high contrast, long shadows | `sun_energy`, `sun_color`, `sky` |
| Camera | Wide establishing shot → low push toward the character → orbit → close-up on the face | the `path` table in the builder |
| Palette | Saturated but few colours; grass green, stone grey, snow white, blue shirt | the preset |
| Finish | Same compose pass as the typography edit | `compose.py` |

The Minecraft look is cheap in geometry and expensive in **camera**: 300
cubes look like a world only because the camera sweeps through them. Keep the
camera moving and keep the sun low.

## Reference 3 — "Snowman by Sia | Minecraft Blender edit"

- Creator: **@puffinontt** · posted 2026-12-22 · ~539k likes, ~4.4M plays
- Caption: *"Snowman by Sia | Minecraft Blender edit"*
- Tags: `#minecraftanimation #minecraft #minecraftedit #christmas #fyp`

The same blockworld look, turned seasonal. What changes:

| Element | Winter choice | Where it lives here |
|---|---|---|
| Ground | White terrain, pale grey stone, no grass green | `config/minecraft_winter_preset.json` |
| Sky / sun | Pale cold sky, warm low sun for a long golden edge | `sky`, `sun_color`, `sun_energy` |
| Weather | Falling snow — small white cubes drifting down | `snow_count`, `snowman` in the builder |
| Prop | A blocky snowman: three stacked white blocks, coal eyes, a carrot | `snowman: true` |
| Wardrobe | Red shirt on the character | `shirt` |

Run it with:

```bash
python scripts/make_reel.py --audio snowman.mp3 --lyrics lyrics.txt \
    --style blockworld --config config/minecraft_winter_preset.json \
    --out winter.mp4
```

The snow is 120 tiny emissive cubes, each on a straight keyed fall — cheap
geometry, and the camera move does the rest. Change `snow_count` for heavier
or lighter snow; `snowman_at` moves the snowman.

## Reference 4 — the pastel storybook world (attached clip, 29.7 s, 1154x654)

A hand-built 3D world in pastel pink, teal and gold: velvet curtains, an
ornate frame, a tiny city, clouds, hot-air balloons, a gold cherub archer, a
sealed envelope with a heart stamp — and **gold serif words floating in the
scene** ("SOULMATE", "'BOUT SOME NEW", "WISH", "AT LEAST", "TALK", "HEART").
A single **red thread** runs through every shot, tying the frames together.
The camera flies forward the whole time; the words change on the beat.

| Element | The choice | Where it lives here |
|---|---|---|
| Sky | Two-colour gradient (teal up, pink down) | `sky_top`, `sky_bottom`, world ColorRamp |
| Set | Clouds, sun sphere, thread, hearts, balloons | `build_dreamscape_scene.py` |
| Type | Gold serif, extruded, beveled, popping in | `palette`, `font_kind: "serif"`, `extrude` |
| Camera | Continuous forward flight with a sway | `cam_from`, `cam_to`, `cam_z` |
| Mood | Soft, warm, dreamy; few hard edges | `cloud_color`, `ground_color` |

Run it with `--style dreamscape`. Details: `references/dreamscape.md`.

## Reference 5 — the Minecraft in-game edit (attached clip, 23.2 s, 1156x642)

The blockworld, but *inside the game*: a first-person view walking a snow
biome at night, the real HUD on screen (hearts, hunger, hotbar, crosshair),
two blocky characters in the snow, and the lyric in a **blocky pixel font
with a 3D slab** ("BABY", "CAUSE", "LEAVING", "HOME").

| Element | The choice | Where it lives here |
|---|---|---|
| Camera | First-person walk, eye height, slight bob | `"camera": "walk"`, `eye_height` |
| HUD | Hearts, hunger, hotbar, crosshair | `scripts/overlay_hud.py` + `hud` block |
| Type | 5x7 pixel font, slab extrusion | `scripts/pixelfont.py` |
| World | Snow at night, falling snow | `sky`, `sun_energy`, `snow_count` |
| Cast | Two extra block characters | `characters` list |

Run it with `--style mcgameplay`. Details: `references/mcgameplay.md`.

## The shared grammar

1. **Vertical, 1080x1920, 30 fps.** Native Reels spec.
2. **6-15 seconds.** Long enough for a phrase, short enough to loop.
3. **Every change lands on a beat.** Tempo from `analyze_audio.py`, phase
   snapped by `plan_timeline.py`.
4. **One idea per beat.** One word, or one camera move. Never both at once.
5. **First frame is the cover.** Something readable before anything moves.
6. **No dead air.** The camera is always in motion; a still frame reads as a
   screenshot.
7. **The audio is the timeline.** If the song changes, re-run stage 1 and 2 —
   never hand-edit timings.

## What the two edits have in common

Both are *generated*, not filmed. Both are built in Blender and finished in a
compositor. Both let a single strong visual (one chrome word / one blocky
world) carry the whole clip, and both cut exactly on the music. That is the
entire recipe — the rest is tuning.
