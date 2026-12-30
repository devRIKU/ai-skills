# Beat sync — the timing rules

The edit feels musical because the word changes and the camera moves are tied
to the beat grid, not because anything is "fast". These are the numbers the
scripts use and the numbers to reason about when a cut feels off.

## Where the grid comes from

`analyze_audio.py` builds a spectral-flux onset curve (46 ms window, 11.6 ms
hop) and then scores every tempo from 60 to 180 BPM in 0.1 steps, at 8 phase
offsets, by summing the curve on the grid. The winner is the grid; the peaks
of the curve are the onsets.

Output:

```json
{"duration": 6.0, "bpm": 120.9,
 "beats": [0.24, 0.737, 1.233, 1.729, 2.225, ...],
 "onsets": [{"t": 0.221, "strength": 0.798}, ...]}
```

**Half/double time.** A comb search can settle one octave off — 60 instead of
120, or 180 instead of 90. If the words look like they are landing on every
second beat, open `beats.json` and check `bpm` against what you hear. The
quick fix is to re-plan with `--beats-per-line` doubled or halved; the tempo
itself is still a valid grid.

## How a lyric becomes timings

`plan_timeline.py`:

1. **Line starts.** A `[mm:ss.xx]` stamp is used as given. An unstamped line
   starts on a beat — every `--beats-per-line` beats (default 2).
2. **Line end.** The next line's start; the last line gets `min(duration,
   start + 2.0)`.
3. **Words.** Split on whitespace, spaced evenly across the line, then each
   word start is snapped to the nearest beat if it is within `--snap-tol`
   (default 0.09 s).
4. **`display_end`.** The next word's start, capped at `end + 0.6`. This is
   what makes one word replace the next with no gap and no overlap.

## The numbers that read as "on beat"

| Thing | Value | Why |
|---|---|---|
| Snap tolerance | 0.09 s | under ~3 frames at 30 fps; the eye reads it as on-beat |
| Minimum word on screen | 0.12 s | below this it flickers |
| Pop-in duration | 6 frames (0.20 s) | overshoot at frame 3, settle at 6 |
| Word hold | until the next word | the change of word *is* the cut |
| Cut points | every 4th beat | `cuts` in timeline.json; use for hard cuts |
| Line length | 2-4 words | a line is one breath |

At 120 BPM one beat is 0.5 s — 15 frames. So a 6-frame pop leaves 9 frames
of hold before the next beat. That ratio (pop ≈ 40% of a beat) is the
sweet spot; a slower pop starts to feel late.

## When the timing is off

| What you see | Likely cause | Fix |
|---|---|---|
| Words land just after the beat | grid phase slightly late | lower `--snap-tol` to 0.05 and re-plan, or shift the grid by re-running analysis |
| Words crowd together | line span too short for the word count | fewer words per line, or `--beats-per-line 4` |
| A word blinks | `display_end` - `start` < 0.12 s | fewer words per line, or start the line earlier |
| Nothing lands on the strong hits | you are on the off-beat grid | try `--start-beat 1` |
| Camera cuts feel random | cuts not tied to beats | use `cuts` from timeline.json |

## Sync without a beat (spoken word, ambient)

Pass a hand-made `beats.json` — the scripts only need `{"duration": ...,
"beats": [...]}`. For a spoken clip, run the analyser anyway: the onsets are
usually syllable peaks, and the grid is a decent placeholder.

## Checking it

Render a 2D preview (`--no-blender`) and scrub it — the fallback draws the
same words at the same frames, so a timing problem shows up in seconds
instead of after a Blender render.
