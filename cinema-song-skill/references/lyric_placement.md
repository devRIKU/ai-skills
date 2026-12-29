# Lyric Placement — the "interesting places" philosophy

The whole point of this skill is that lyrics shouldn't look like a subtitle
bar slapped at the bottom. They should feel like they *belong* to the shot.
This document explains the thinking so you can extend it.

## Two axes of placement

**1. Diegetic vs. graphic**
- *Diegetic* text looks like it exists in the world: painted on a wall,
  written in the sky, mirrored in a puddle. It respects perspective, light,
  and surface.
- *Graphic* text sits on top as a stylistic layer: neon glow, glitch, floating
  captions. It's clearly "the film talking to you."

A good music video **mixes** both. The default recipe rotation does exactly
that: `sky` (diegetic-ish) → `wall` (diegetic) → `neon` (graphic) →
`float` (graphic) → `reflection` (diegetic) → `glitch` (graphic).

**2. Energy mapping**
Match the placement to the song's dynamics:
- Quiet verses → `sky`, `float`, `wall` (calm, spacious).
- Builds → `neon`, `reflection` (glow, anticipation).
- Drops / choruses → `glitch`, fast `neon` (chaos, energy).

## Readability rules (never break these)

1. **Contrast beats cleverness.** Light words on dark frame areas, dark words
   on light areas. The reference code keeps a stroke/outline on every style so
   text survives busy backgrounds.
2. **Safe zones.** Keep text inside rule-of-thirds bands and clear of the
   letterbox bars. The `RECIPE_ANCHOR` table in `place_lyrics.py` encodes the
   vertical anchors; the code also nudges the anchor up so the bottom bar
   never eats a word.
3. **One idea at a time.** One lyric line per segment, fading in/out so the
   screen is never cluttered with two verses.
4. **Don't fight motion.** If the footage has a lot of movement in a region,
   prefer a graphic style (glow/glitch) there rather than a delicate wall
   stencil that will look accidentally smeared.

## How the reference code chooses a spot

For each segment `i`, the recipe is `recipes[i % len(recipes)]` (cyclical so
the placement rhythm repeats every song). The style for that recipe comes from
`config/default_style.json`. Position is then:

- a vertical **anchor** fraction per recipe (see table below),
- adjusted up if needed to stay above the bottom letterbox bar,
- horizontally centered (clean, legible, and font-rendering stays simple).

| Recipe      | Anchor (h) | Vibe                         | Key style flags            |
|-------------|-----------|------------------------------|----------------------------|
| `sky`       | 0.12      | words in the air             | light fill, dark stroke    |
| `wall`      | 0.70      | painted on a low surface     | dark fill, light stroke    |
| `neon`      | 0.46      | glowing mid-frame            | glow + glow_color          |
| `float`     | 0.42      | soft, dreamy caption         | soft glow                  |
| `reflection`| 0.74      | mirrored low (puddle/window) | `flip: true` + glow        |
| `glitch`    | 0.48      | RGB-split chaos              | `rgb_split: 5`             |

## Extending the placement set

Add a recipe in two places:
1. `config/default_style.json` → add a key under `styles` with the look, and
   list it in `recipes`.
2. `place_lyrics.py` → add an anchor in `RECIPE_ANCHOR` and, if it needs
   special rendering (e.g. a new effect), handle it in `make_text_image`.

Ideas for new recipes: `window` (text clipped to a bright rectangular region),
`shadow` (drop-shadow only, no fill), `typewriter` (char-by-char reveal via a
mask), `chalk` (grainy matte fill).

## Timing the words

Words must land *with* the music. `align_lyrics.py` handles three cases:
- **Timed input** (`.lrc`, `.json`) → used verbatim.
- **Plain text** → spread across the track; with `--beats` (or `--beat-sync`
  in `build.py`) the line starts snap to the nearest detected musical beat, so
  the edit feels rhythmic even without hand-timed lyrics.

If beat detection is unavailable, the fallback is even spacing — still fine,
just less "musical."
