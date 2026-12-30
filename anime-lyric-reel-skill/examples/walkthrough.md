# Walkthrough — from "make me one of those" to a shipped reel

A realistic session, with the actual commands and the decisions behind them.
Times are on a 4-core laptop.

---

## 0. The ask

> **User:** "Make a musical edit of this song in the style of these screenshots."
> *(attaches six frames, no audio file yet)*

Before anything else, read the screenshots as a spec, not as decoration:

- warm sepia-maroon palette, painterly anime, visible brushwork;
- one recurring couple, Hinglish/Indian wardrobe, jewellery as identity;
- one surreal device per shot (torn photo collage, giant eye with a falling man,
  Saturn, sunflower in a bazaar, leaf on a palm);
- small serif subtitle centred inside the bottom black bar;
- vertical 9:16, slow drift, hard cuts on the beat.

That reading *is* the skill's default config. No prompt engineering needed yet.

**Ask for the track.** This skill does not generate music:

> "I need the actual audio file (mp3/wav) and the lyric sheet — paste the lines or
> attach a `.lrc`. I'll build a 30-second cut first so you can approve the look."

---

## 1. Rehearse the edit (≈ 1 minute, zero credits)

While waiting for the file, prove the pipeline with the demo:

```bash
cd anime-lyric-reel-skill
python scripts/render.py --lyrics examples/demo_lyrics.json --duration 32 \
    --mock --out /tmp/rehearsal.mp4 --build /tmp/reel_build
```

```
[plan] 10 lines -> 19 shots · 92 bpm
[frames] 19 placeholder frame(s)
[frames] storyboard: /tmp/reel_build/storyboard.png
[animate] shot_005   0.97s  push_in     Naina
[render] /tmp/rehearsal.mp4 · 1.2 MB · 50.4s total
```

What to actually look at in `storyboard.png`:

- Are cues 1–5 words? (`Chandni Gira ke` / `Raat ke Aangan mein` — good.)
- Do devices alternate, or are there three portraits in a row?
- Are there instrumental openings, or does the reel start mid-lyric?
- Does the cut rhythm match the energy curve?

Speed knobs if it's too slow: `--scale 0.35`, or render only the first 8 s with
`--preview 8`.

---

## 2. Plan against the real song

```bash
python scripts/reel_plan.py \
    --lyrics song.lrc --audio song.mp3 \
    --style config/style.default.json --cast config/cast.default.json \
    --out build
```

Output:

```
[plan] 42 lines -> 63 cues over 187.4s
[plan] 63 shots · 94 bpm
[plan]   0.00s  poster_tableau  — instrumental
[plan]   3.26s  cosmic_scale   Chandni Gira ke
...
```

Open `build/prompts.md` and read it as a director would. Typical notes:

- "shot_009 is a generic portrait for a very specific line — override scene."
- "shot_014 and shot_015 are both macro_detail; change one to torn_collage."
- "The chorus repeats the same device three times; vary it."

That is what `direction.todo.json` is for.

---

## 3. Art-direct (the difference between good and generic)

```json
{
  "shots": {
    "shot_004": {
      "scene": "a letter half-unfolded on a charpai, one pressed marigold inside, kerosene lamp at the edge of frame",
      "object": "ink bleeding into the paper",
      "gesture": "reading by lamplight, one hand flat on the page",
      "device": "macro_detail",
      "surreal": "the handwriting lifts off the page as fine gold dust"
    }
  }
}
```

```bash
python scripts/reel_plan.py --lyrics song.lrc --audio song.mp3 --out build \
    --direction build/direction.todo.json
```

See `examples/demo_direction.json` for four worked overrides.

---

## 4. Generate the frames

For every line of `build/prompts.jsonl`:

```json
{"id":"shot_007","image":"frames/007_naina.png","prompt":"painterly anime illustration…","negative_prompt":"text, letters…","aspect":"9:16"}
```

The agent calls its image tool once per line, writing to
`build/<image>` (i.e. `build/frames/007_naina.png`):

```
generate_image(file_path="build/frames/001_dream.png",
               prompt=<line.prompt> + "\nAvoid: " + <line.negative_prompt>)
```

Practical order:

1. Generate **shots 1–4**. Pick the best as the cast/style anchor.
2. Generate the rest in parallel batches, passing the anchor as a reference image
   where the tool supports it.
3. Inspect each batch against `references/visual_language.md → Drift checks`.
4. Regenerate only the failures — overwrite the same file name; nothing else
   changes.

Middle path when you want to see the cut early:

```bash
python scripts/render.py --lyrics song.lrc --audio song.mp3 --build build \
    --out preview.mp4 --mock-frames --preview 20
```

Placeholder cards fill every missing frame, so the timing and grade are real even
while art is incomplete.

---

## 5. Gate, then render

```bash
python scripts/check.py --plan build/plan.json --frames build/frames --audio song.mp3
```

```
  ✓ all 63 frames present
  ✓ timeline is contiguous
  ✓ every shot has a unique frame path
  ! 2 shots under 0.85s: shot_031 0.81s, shot_044 0.83s
  ✓ song is 187.4s, long enough
  ✓ prompts carry subject, scene, device and palette
```

Warnings are judgement calls; failures stop you. Then:

```bash
python scripts/render.py --lyrics song.lrc --audio song.mp3 --build build \
    --out reel.mp4 --skip-plan
```

```
[animate] 63 clips (1.1s/shot average)
[grade]   reel.mp4 · 38.4 MB · 214.7s total
```

Deliver: `reel.mp4`, `build/storyboard.png` (for review), `build/lyrics.srt`
(captions).

---

## 6. Feedback loop

> **User:** "The Saturn shot is too dark and the second chorus feels repetitive."

- Too dark: set `"palette": "deep"` on that shot, or add `"extra": "rim
  light on the figure, planet fully lit"`, regenerate one file.
- Repetitive: change two devices in the direction file, regenerate those two
  frames.
- Re-render with `--skip-plan` (or re-run the planner if you edited direction).

Never rebuild the whole reel for a two-shot fix.

---

## 7. Shipping checklist

- [ ] `check.py` exits 0.
- [ ] Real song, not the click track.
- [ ] All generated frames free of baked lettering.
- [ ] 1080×1920, 30 fps, H.264, `+faststart`.
- [ ] Loudness −14 LUFS, fade-in/out present.
- [ ] Caption credits the song; user confirms rights.
- [ ] Optional: post the storyboard as a carousel — it performs well on its own.
