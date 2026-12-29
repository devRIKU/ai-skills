# Visual Language — decoding the reference look

This document is the taste layer. The scripts enforce structure (timing, cast,
palette, subtitle placement); this is what to aim for inside that structure, and
how to recognise a frame that has drifted off-style.

---

## 1. What the reference frames actually do

Six frames from one reel, all 9:16, all sharing one grammar:

| Frame | Content | Device | Why it works |
|---|---|---|---|
| Two-shot on damask | Couple, ornate maroon wallpaper, female foreground right, male cropped at left edge | `dual_portrait` | Asymmetric framing; one face fully readable, one partially out of frame — the crop implies intimacy instead of stating it |
| Photo eye dissolving into paint | Real photographic close-up of eyes with a bindi, torn brush edge, anime woman overlaid at right | `torn_collage` | Two realities in one frame: the "real" gaze and the drawn girl. The seam is the subject |
| Leaf on an open palm | Macro hand, single green leaf, wooden table, brass bowl, open book, henna fingers at the frame edge | `macro_detail` | The lyric ("marham" — ointment/balm) rendered as an object, not an emotion. Warm light does the rest |
| Girl before Saturn | Back of a long-haired figure in a maroon dupatta, ringed planet filling the sky, one oversized emoji sticker | `cosmic_scale` | Cosmic scale next to an intimate human detail; the sticker is a deliberate, un-serious rupture |
| Sunflower in a fruit market | Enormous sunflower foreground, blurred hand-painted Hindi signage and fruit crates, woman at right | `bazaar_scene` | Real-world texture (signage, produce) grounds the surreal flower; shallow depth keeps the face readable |
| Eye with a falling figure | Giant eye occupying the frame, tiny man in shirt and trousers tumbling across the reflection | `eye_surreal` | Extreme scale inversion; the reflection is treated as a place you can fall into |

The through-line: **one clean idea per shot, rendered literally and then pushed
one step surreal.** Not "a sad song" — *a leaf on a hand*. Not "love" — *a figure
falling through an eye*.

---

## 2. Palette

Sampled from the reference frames (sRGB):

| Token | Hex | Use |
|---|---|---|
| `deep` | `#431b09` | Background mass, shadows, letterbox fill |
| `mid` | `#925b42` | Walls, wood, skin in shadow |
| `paper` | `#f1c192` | Lit skin, cloth highlights, warm bounce |
| `accent` | `#f5cd72` | Gold jewellery, lamp glow, sticker fill, subtitle tint |
| `highlight` | `#f6ead8` | Specular glints, dust motes, subtitle text |
| `shadow` | `#1b1615` | Deepest darks (never `#000000` in the artwork) |
| `cool` | `#0b0913` | Space/night backgrounds |
| `cool_accent` | `#d6c070` | Stars, planetary rim, moon |

Three rules:

1. **One warm source, one cool fill.** Everything is lit by a single amber lamp
   from upper-left; the cool variant only appears when the shot is genuinely at
   night. Mixed-temperature mush is the fastest way to look AI-generated.
2. **Skin stays warm and matte.** Blush at 60–70% opacity, no plastic specular.
3. **Reds are oxblood, not fire-engine.** Saturation lives in the mid-tones, not
   the highlights.

`config/style.default.json` → `palette` + `grade` control the final colour pass;
`colorbalance` pushes red/blue to match these tokens.

---

## 3. Cast sheet

Consistency is not a nicety here, it *is* the format. The same two people must be
recognisable in a 0.9-second flash.

- **The beloved (F):** long wavy black hair parted in the middle, small round
  bindi, gold jhumka earrings, maroon silk saree with a gold border, kohl-lined
  eyes, soft half-smile.
- **The lover (M):** thick dark curls, off-white kurta, deep maroon shawl over one
  shoulder, gentle half-smile, soft jawline.
- **The hands (H):** slender brown hands, faint mehndi on the fingertips, thin
  gold ring, palms open toward the light.

Two practices that hold this together:

- **Text anchor:** paste the cast sentence verbatim into every prompt
  (`prompt_scaffold.consistency` does this for you).
- **Image anchor:** after 3–4 approved frames exist, pass the best one as a
  reference image to every later generation. Text anchors drift; image anchors
  don't.

For a different story (two women, an older couple, a different region), edit
`config/cast.default.json` once — every prompt, gesture and motif follows.

---

## 4. The eight devices

Each device is a *compositional idea*, not a style. Rotate them so consecutive
shots never look like the same picture with new colours. `device_rules` in the
style config keeps them roughly alternating; `check.py` warns on three in a row.

| Device id | What the frame is | Best for | Prompt fragment |
|---|---|---|---|
| `dual_portrait` | Two-shot, one face full, one cropped | Choruses, duets, "we" lines | `two-shot: the beloved large in the right foreground, the lover softer at left, both lit by one source` |
| `macro_detail` | Extreme close-up: skin, metal, cloth, object | Intimate nouns, quiet verses | `extreme close-up filling the frame, shallow depth of field, texture doing the work` |
| `poster_tableau` | Wide symmetrical scene, figure small, big negative space | Title moments, instrumentals, intros | `wide symmetrical tableau, figure placed small inside a large graphic environment` |
| `torn_collage` | Photographic plate with torn edges over the painted scene | Memory, dream, "photo" imagery | `mixed-media collage: torn-edge photographic plate layered over the painting, paper fibres at the seam` |
| `cosmic_scale` | Enormous celestial body, tiny figure | Scale, longing, "moon/star/sky" words | `surreal scale — giant ringed planet fills the sky, figure tiny at bottom of frame` |
| `bazaar_scene` | Layered street: signage, crates, produce | Street, city, market, "sheher/gali" | `layered bazaar street, hand-painted signage and stacked goods framing the subject` |
| `eye_surreal` | Giant eye, tiny figure inside the reflection | Gaze, obsession, "naina/nazar" | `one enormous kohl-lined eye filling the frame, a tiny figure falling inside its reflection` |
| `sticker_pop` | One flat oversized icon with paper border | Playful lines, hooks, emoji energy | `one oversized flat sticker icon with a crisp paper border hovering beside the figure` |

**Adding a ninth device** is a three-file job: add the id to
`config/style.default.json → devices`, add a composition sentence to
`COMPOSITIONS` in `scripts/reel_plan.py`, add a glyph branch in
`scripts/mock_frames.py` so rehearsals still read.

---

## 5. Motif lexicon (words → pictures)

`config/cast.default.json → motifs` maps Hinglish vocabulary to staging,
objects, gestures and preferred devices. Examples:

| Word | Motif | Object instantiation |
|---|---|---|
| `zakhm`, `marham`, `dard` | healing | a single green leaf on an open palm, amber light through fingers, brass jar |
| `phool`, `shabnam`, `mehka` | flowers | a sunflower larger than her head, dew on petals, marigold ropes |
| `naina`, `nazar`, `dekh` | eyes | one enormous kohl-lined eye, jhumka catching light, bindi like a small sun |
| `chand`, `raat`, `sitara` | sky | a ringed planet hanging low, dust-gold star field |
| `sheher`, `gali`, `bazaar` | bazaar | stacked hand-painted signs, oranges under bare bulbs, fairy-lit lane |
| `baarish`, `saawan`, `boond` | rain | rain lit from one side, droplets on glass, wet street mirroring lanterns |

Add a motif by copying an entry — words, objects, devices. Unknown words fall
back to `default_motif` (`love`), which is why art-direction overrides exist.

---

## 6. Typography

The subtitle is a design element, not an afterthought.

- **Placement:** centred, inside the bottom letterbox bar (never floating over
  faces). `overlay.py` computes `MarginV` from `format.letterbox`.
- **Size:** ~3% of frame height. On 1920 px that is ~30 px rendered at 2× for
  the ASS canvas — small on purpose; the eye should read it as a caption.
- **Type:** a serif (DejaVu Serif / Georgia / Times). Title case, not all caps.
  Letter-spacing ~1.2 px. No heavy outline — the black bar is the contrast.
- **Length:** 1–5 words, one line, max ~42 characters. Two lines only for a
  deliberate long phrase, never for a wrapped sentence.
- **Timing:** in at the shot start, out at the shot end, fade 180 ms / 220 ms.
  One fragment on screen at a time; no stacking.

---

## 7. Motion

- Zoom between **1.00 and 1.10**. More reads as a slideshow transition, less as
  a still image.
- One move, sustained, eased by the zoompan curve. Never reverse mid-shot.
- `sway` is the default "breath" — a few pixels of sine drift that fools the eye
  into thinking the frame is alive.
- `snap_zoom` only on a genuine accent (chorus hit, drum fill), and only if the
  shot is longer than ~1.2 s.
- Never pan a face out of frame. The subject sits in the centre third so any
  drift keeps it visible.

---

## 8. Drift checks (off-style smells)

| Smell | Fix |
|---|---|
| Photoreal skin, plastic highlights | Add `gouache`, `hand-painted cel`, `visible brushwork`; negative `3d render, photorealistic` |
| Western cartoon faces, big round eyes | Re-assert the cast sheet + `1990s anime cel`, `soft kohl eyes`; negative `western cartoon` |
| Cool blue-grey grade | Warm the palette tokens; check `grade.warmth`; the cool variant is for night only |
| Frame feels empty, subject floating | Add environment texture: wallpaper, signage, produce, rain, dust |
| Every shot is a portrait | Force variety: alternate `macro_detail`, `bazaar_scene`, `cosmic_scale` |
| Subtitle fighting the artwork | Keep it in the bar; darken the bar; never outline text over faces |
| Text/lettering appears in the image | Negative `text, letters, captions, watermark`; add `no signage unless specified` for bazaar shots |
