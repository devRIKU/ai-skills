# Prompt Cookbook

The planner writes every prompt with the same scaffold. Your job is to art-direct
the middle — subject, scene, object — and to know which knob to turn when a frame
comes back wrong.

---

## 1. The formula

```
[STYLE ANCHOR]      painterly anime, hand-painted cel, gouache, sepia palette
[SUBJECT]           the cast sentence + a gesture
[SCENE]             where it happens (environment texture)
[KEY OBJECT]        the one physical thing the lyric is about
[COMPOSITION]       the device (two-shot / macro / collage / cosmic / …)
[PALETTE]           warm words, or the night variant
[LIGHT]             single warm source, upper left, amber bounce
[CONSISTENCY]       same cast, same jewellery, same eye shape
[MEDIUM]            drawn 2D illustration, paper fibre, no 3D
[FRAMING]           vertical 9:16, lower third quiet for typography
[DEVICE]            the one surreal twist (unless the composition implies it)
[NEGATIVE]          no text, no watermark, no extra fingers, not photoreal
```

Why this order: medium first locks the look before content pulls it toward
photorealism; scene before object keeps props grounded; composition late prevents
it from overriding the subject; negatives last because models weight early tokens
more heavily.

Every part comes from config, so a single edit propagates to all 40 shots:

| Field | Lives in |
|---|---|
| style anchor, light, medium, framing, consistency, negative | `config/cast.default.json → prompt_scaffold` |
| cast sentences | `config/cast.default.json → cast` |
| scenes and gestures | `scripts/reel_plan.py → STAGES`, `GESTURES` |
| device compositions | `scripts/reel_plan.py → COMPOSITIONS` |
| object instantiations | `config/cast.default.json → motifs.*.objects` |
| palette words | `scripts/reel_plan.py → PALETTES` |

---

## 2. Worked prompt (planner output)

For the cue *"Zakhm pe Marham"*, motif → `healing`, device → `macro_detail`,
after a light art-direction override (`examples/teaser_direction.json`):

```
painterly anime illustration, hand-painted cel with visible gouache brushwork, warm sepia and
maroon palette, gentle halation and fine film grain, soft bloom in the highlights.
SUBJECT: slender brown hands, faint mehndi on the fingertips, a thin gold ring, palms slightly
open toward the light, one green leaf resting in the open palm.
SCENE: a wooden table with an open book, a brass bowl, crushed green leaves and a brass
ointment jar.
KEY OBJECT: a single green leaf resting in an open palm, veins catching the lamp.
COMPOSITION: extreme close-up filling the frame, shallow depth of field, skin, metal and cloth
texture doing the work.
PALETTE: deep oxblood and umber shadows, gold rim light, ember highlights.
LIGHT: warm single-source lamplight from the upper left, amber bounce light, deep umber shadows
with detail held in them.
CONSISTENCY: same two leads as the cast sheet, identical jewellery, hairline and clothing
colours in every frame, consistent eye shape.
drawn 2D illustration, subtle paper fibre texture, no 3D rendering.
vertical 9:16 composition with the subject centred and the lower third kept visually quiet for typography.
DEVICE: one element is scaled ten times larger than the room around it, yet lit as if it belongs.
absolutely no text, letters or captions in the artwork.

NEGATIVE: text, letters, words, captions, subtitles, watermark, signature, logo, UI, borders,
frame edges, extra fingers, deformed hands, fused limbs, photorealistic skin, 3D render,
western children's cartoon, flat vector, cluttered background
```

The rendered result is `examples/preview/frames/02_zakhm_pe_marham_macro.jpg` — the
leaf reads as balm, the lamp does the feeling, and nothing in the frame competes
with the subtitle that lands later.

Note what is *not* in it: the lyric itself. Words go to `overlay.py`. Asking a
model for Hinglish lettering produces garbage that you can never retime.

---

## 3. Art-direction overrides

The keyword matcher knows "naina" and "phool"; it does not know what *your* song
means. Read `build/prompts.md`, then write `build/direction.todo.json`:

```json
{
  "shots": {
    "shot_004": {
      "scene": "a letter half-unfolded on a charpai, one pressed marigold inside",
      "object": "fountain-pen ink bleeding into the paper",
      "gesture": "the beloved reading by a kerosene lamp, lips moving",
      "surreal": "the handwriting lifts off the page as fine gold dust",
      "device": "macro_detail"
    }
  }
}
```

Re-run:

```bash
python scripts/reel_plan.py --lyrics song.lrc --audio song.mp3 --build build \
    --direction build/direction.todo.json
```

Allowed keys per shot: `scene`, `object`, `gesture`, `surreal`, `device`,
`palette`, `subtitle`, `motion` (merged into the move), `extra` (appended to the
prompt), or `prompt` (wins outright — the scaffold is skipped).

Good overrides share three traits: they name **one** object, they name **one**
gesture, and the surreal twist is a **physical impossibility you could draw**
(dust rising into handwriting) rather than a mood ("feels sad").

---

## 4. Per-device prompt fragments

Use these when writing overrides by hand. Keep them short; the scaffold supplies
the rest.

| Device | Composition fragment |
|---|---|
| `dual_portrait` | `two-shot composition: the beloved large in the right foreground looking slightly off-frame, the lover softer and further back at left, both fully drawn and lit by the same source` |
| `macro_detail` | `extreme close-up filling the frame, shallow depth of field, skin, metal and cloth texture doing the work` |
| `poster_tableau` | `wide symmetrical tableau, the figure placed small inside a large graphic environment, generous negative space` |
| `torn_collage` | `mixed-media collage: a photographic plate with visibly torn paper edges layered over the painted scene, fibres and a thin shadow at the seam` |
| `cosmic_scale` | `surreal scale — an enormous celestial body fills the sky while the figure stays tiny at the bottom of frame` |
| `bazaar_scene` | `layered street scene, hand-painted signage and stacked goods framing the subject at centre` |
| `eye_surreal` | `a single enormous kohl-lined eye taking the upper two-thirds of the frame, a tiny figure falling or standing inside its reflection` |
| `sticker_pop` | `one oversized flat sticker-like icon with a crisp paper border hovering beside the figure, everything else painterly` |

---

## 5. Keeping the cast consistent

1. **Text anchor** — the verbatim cast sentence in every prompt.
2. **Image anchor** — after 3–4 approved shots, pass the best frame as a
   reference/edit image for all later generations. Weight it strongly enough to
   hold the face, lightly enough to allow new scenes.
3. **Jewellery as ID** — the jhumkas, the bindi, the shawl are cheaper for a
   model to reproduce than a face. Repeat them in every prompt.
4. **Same eye shape language** — "kohl-lined, soft half-lidded" beats "anime eyes".
5. **One scene at a time** — a prompt with two locations averages them into mush.

---

## 6. Torn-collage workflow (mixed media)

The photo/paint seam is the signature device, and it is the hardest to get from a
single text prompt.

1. Generate the painted plate first (device `poster_tableau`, same palette).
2. For the photographic element: either ask the image tool for a "close-up
   photographic plate, desaturated, warm", or pull a real reference with your
   image-search tool — then verify rights before publishing.
3. Re-run the shot asking for `a torn-edge photographic plate layered over the
   painted scene, fibres and a thin shadow at the seam, the paper edge ragged and
   slightly curled`.
4. Reject frames where the seam is a clean rectangle or a digital mask. The tear
   must be irregular and lit.

---

## 7. Failure modes → fixes

| Symptom | Cause | Fix |
|---|---|---|
| Loose lettering/signage in the art | Strong "bazaar/market" context | Add `blank shop signs, no readable lettering` to `extra`; strengthen negatives |
| Photoreal face in an anime frame | Medium tokens too late / too weak | Move style anchor first, add `visible gouache brushwork, cel shading`, negative `photorealistic skin` |
| Child-like western cartoon | "cartoon"/"anime" ambiguity | `1990s anime cel, mature character design, soft kohl eyes`, negative `western children's cartoon` |
| Same portrait repeated | Devices not rotating | Override `device` on alternate shots; `check.py` flags triple repeats |
| Empty, flat background | Scene too abstract | Name three physical textures: wallpaper, produce crates, wet stone |
| Extra fingers / fused hands | Hands are hard | Reframe to an object-only macro, or crop hands at the wrist; regenerate |
| Subject cropped wrong in 9:16 | Non-vertical generation | Regenerate at 9:16; centre-crop is a last resort |
| Cool/blue grade | Palette drift | Set `palette: "warm"`; check `grade.warmth` is positive |

---

## 8. Prompt lint (10-second check per shot)

- [ ] One subject, one gesture, one scene, one object.
- [ ] Contains the cast sentence verbatim.
- [ ] Names the medium (`painterly anime`, `gouache`, `cel`).
- [ ] Names the palette (`sepia`, `maroon`, `amber`).
- [ ] Ends with the no-text instruction; negatives include text/watermark.
- [ ] The surreal twist is drawable, not a feeling.
- [ ] Lower third is described as quiet — the subtitle needs room.
- [ ] Under ~120 words. Longer prompts get averaged into mush.
