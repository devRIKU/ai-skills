# Cinematic Techniques — what each edit does and when to use it

A reference for the effects in `cinematic_edit.py`. Use this to choose the
right tool for the mood you want, and to tune `config/default_style.json`.

---

## 1. Ken Burns (slow push / pan)
**What:** A gentle zoom-and-pan across a (usually static) shot.
**Why:** Kills the "dead" feeling of a locked-off camera; adds life and
narrative weight. The reference alternates left/right pans per beat so the
frame never sits still.
**When:** Static drone shots, photos-as-video, any clip longer than ~4s where
nothing moves. Keep zoom subtle (1.08–1.25×) or it looks like a bad PowerPoint.
**Code:** `ken_burns(clip, zoom, pan_x, pan_y)`.

## 2. Beat-synced cut
**What:** The video is sliced on detected musical beats and reassembled, often
with a tiny crossfade.
**Why:** The picture starts "pulsing" with the song — instantly musical.
**When:** Energetic tracks, montages, any time you want the cut rhythm to feel
authored rather than random. Pair with Ken Burns so each beat-shot also moves.
**Code:** `beat_shots(clip, beats)`.

## 3. Match cut / jump cut
**What:** Two shots cut on a shared element or on the beat with no transition.
**Why:** Energy, rhythm, forward drive. Jump cuts (same angle, slightly later)
compress time and feel urgent.
**When:** Choruses, builds, hyperactive genres. Avoid on calm ballads.
**Note:** The reference implements these as beat cuts + crossfades; for true
jump cuts, set `crossfade=0` in `beat_shots`.

## 4. Color grade
**What:** Per-frame math — contrast, saturation, temperature (warm/cool), lift
(raise blacks), gamma.
**Why:** Unifies mixed footage and sets mood. Warm + high-sat = summer/romance;
cool + low-sat + lifted blacks = moody/night.
**When:** Always. Every music video benefits from a cohesive grade.
**Code:** `color_grade(...)`. Defaults in `color_grade` of the style JSON.

## 5. Vignette
**What:** Darkens the frame edges radially.
**Why:** Pulls the eye to center, adds a "lens" feel, hides messy corners.
**When:** Almost always, subtly. Strength 0.4–0.6 is usually enough.
**Code:** `vignette(clip, strength, radius)`.

## 6. Film grain
**What:** Fine per-frame noise.
**Why:** Makes digital footage feel organic/photochemical; hides banding.
**When:** Most styles. Keep `amount` ~0.03–0.07 so it reads as texture, not
snow. Deterministic seed keeps it from "boiling" between runs.
**Code:** `film_grain(clip, amount, seed)`.

## 7. Letterbox bars
**What:** Black bars top & bottom (widescreen mask).
**Why:** The single strongest "this is cinema" signal. Also frames the lyrics
in a safe band.
**When:** Default on. Ratio 0.08–0.14. (True 2.39:1 ≈ 0.19, which can feel
heavy — 0.11 is a good pop-music compromise.)
**Code:** `letterbox(clip, bar_ratio)`.

## 8. Speed ramp / time remap
**What:** Slow-mo on emotional lines, speed-up elsewhere.
**Why:** Emphasis. A half-speed chorus hit lands harder.
**When:** Sparse, deliberate use. (Not in the default pipeline — apply via
`clip.fx(vfx.speedx, k)` on chosen subclips in `build.py` if you want it.)

## 9. Stabilization & rack focus (notes)
- **Stabilize** shaky footage *before* grading (Gyroflow / ffmpeg `vidstab`).
  Grain + shake looks like a phone, not a film.
- **Rack focus** (blurring foreground/background) is hard in post; prefer
  shooting it. Mention to the user if their footage is soft.

---

## Suggested presets by mood

| Mood            | Grade                                   | Cuts        | Bars  | Recipes emphasis     |
|-----------------|-----------------------------------------|-------------|-------|----------------------|
| Dreamy ballad   | warm, +sat, lifted blacks               | none        | 0.10  | sky, float, reflection |
| Night drive     | cool, +contrast, low sat                | beat-sync   | 0.12  | neon, wall, glitch   |
| Hyperpop        | punchy contrast, high sat              | beat + jump | 0.08  | glitch, neon         |
| Indie / lo-fi   | matte, +grain, slight warm              | none        | 0.11  | wall, float          |

Tune these in `config/default_style.json`; no code changes required.
