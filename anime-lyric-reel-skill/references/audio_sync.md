# Audio Sync — where the cut lands, and why

A reel feels professional when the picture changes *because* the music changed.
Everything here is implemented in `beatgrid.py`, `lyrics.py`, `reel_plan.py`,
`overlay.py` and `grade.py`; this document explains the reasoning so you can tune
it instead of guessing.

---

## 1. The beat grid

`beatgrid.py` writes `beats.json`:

```json
{
  "bpm": 92.0,
  "source": "librosa",
  "beats": [0.0, 0.652, 1.304, ...],
  "bars":  [0.0, 2.608, 5.216, ...],
  "energy": [0.12, 0.31, ...],
  "sections": [{"start": 0.0, "end": 26.1, "level": "calm"}]
}
```

Three backends, in order of preference:

1. **librosa** (if installed) — tempo + beat tracking + RMS per bar. Best on live
   drums and rubato vocals.
2. **Envelope** (dependency-free) — ffmpeg decode to 16 kHz mono, 10 ms RMS
   envelope, autocorrelation for tempo, phase sweep to lock the grid to onsets.
   Stable on pop/EDM; a little stiff on ballads.
3. **Synthetic** (`--mock`, or no audio) — fixed tempo, no energy shaping.

Nothing is fatal: if analysis fails, the planner falls back to even spacing so you
still get a cut. Fix a badly detected grid with `--bpm 88` (keeps detected phase
where possible) or `--beat-offset 0.15` if the user's copy starts late.

**Bars** assume 4/4. Cut points are snapped to bars first, then beats — a cut on
a bar line reads as intentional; a cut three beats into a bar reads as a mistake.

---

## 2. From lyric lines to cues

`lyrics.py` explodes lines into cue-sized fragments — the actual unit of the edit:

```
"Chandni gira ke raat ke aangan mein"
  → "Chandni gira ke"   (3 w)
  → "raat ke aangan mein" (4 w)

"Naina, naina, teri naina"
  → "Naina" · "naina" · "teri naina"   (three cuts, on purpose)
```

Rules that make it read like speech:

- Split at commas, dashes, ellipses first.
- Long chunks break **after a postposition** — "Chandni gira ke | raat ke aangan
  mein", never "Chandni gira ke raat ke | aangan mein".
- A fragment may not *start* with a connector (`ke`, `se`, `mein`, `aur`…); those
  migrate back to the previous fragment.
- 1–5 words. Below 1 word is a stutter; above 5 the subtitle wraps and the shot
  gets long.

Repeated words are a feature: the reference reel cuts "Naina" / "Naina" / "Teri
Naina" as three separate frames. Fast, hypnotic, very reel-native.

---

## 3. Energy → edit decisions

`energy` is normalised RMS per bar (0..1). It drives three things:

| Energy | Shot length | Devices favoured | Motion |
|---|---|---|---|
| `< 0.42` calm | 2.5–4.8 s | macro, tableau, cosmic, portrait | slow push, drift, sway |
| `0.42–0.72` lift | ~1.8–2.6 s | portrait, bazaar, collage | push, tilt |
| `> 0.72` peak | 1.2–2.2 s | sticker, eye-surreal, collage | snap-zoom, hard cuts |

`reel_plan.py` lerps per-shot bounds with energy, then `fit_durations()` makes the
whole set sum exactly to the song: grow the least-inflated shots, trim the
longest, then repair anything that fell under the minimum (so nothing flickers).

A big energy jump at a section boundary earns a **flash** transition; otherwise
hard cuts.

---

## 4. Intro and outro

If the first lyric arrives more than ~2 seconds in, the planner inserts an
**instrumental tableau** (no subtitle) so the reel doesn't open on silence with a
blank frame. Same at the tail: if there is more than ~1.6 s after the last lyric,
an outro tableau gets one. These are the shots where a sticker or a cosmic pull-out
earns its keep.

Rule of thumb: never open on a face mid-lyric. Open on the world, then land the
first word.

---

## 5. Subtitle timing

- One event per shot, keyed to the shot's own start/end. No independent timing —
  if you retime the cut, the words follow automatically.
- Fade in 180 ms, out 220 ms (`subtitles.fade_in/out`). A hard pop is fine on a
  hard cut, ugly on a slow push.
- The text must be on screen *slightly before* the sung word lands — the eye reads
  ahead of the ear. Cutting exactly on the beat achieves this naturally because
  the shot start precedes the vowel.
- `--karaoke`-style per-word highlight exists (`subtitles.karaoke: true`) but the
  reference look does not use it. Reach for it only for a slow bridge.
- Long instrumental sections: no subtitle. Silence on screen is not a bug.

---

## 6. Audio finishing

`grade.py` applies, in one pass:

```
loudnorm=I=-14:TP=-1.5:LRA=11   ← Reels/YouTube target, avoids re-normalisation
afade in 0.25 s at 0           ← no click on start
afade out 1.2 s before the end ← never cut the tail dead
-shortest                      ← picture and song end together
```

Notes:

- **−14 LUFS integrated** is the published target for Reels/TikTok/Shorts. Louder
  gets turned down and sounds flat; quieter sounds limp next to other reels.
- **−1.5 dBTP** leaves headroom for lossy re-encoding on upload.
- The fade-out start is computed from the plan duration, not the file duration, so
  a preview render still fades correctly.
- Never ship the mock click track. The renderer prints a warning if you try.

---

## 7. When the song fights the plan

| Problem | Symptom | Fix |
|---|---|---|
| Tempo drifts (live recording) | Cuts drift off the beat late in the song | Split into sections and re-plan with `--beat-offset` per section, or accept beats as *rhythmic suggestion* and shorten shots |
| Spoken-word / no drums | Autocorrelation locks onto speech rhythm | `--bpm` to the actual feel; energy mapping still works |
| Very long intro (> 20 s) | Reel opens with too many tableaux | Trim the audio (`--preview`-style window) or start the file at the first lyric |
| Vocal starts before the beat | Subtitles feel late | Reduce `snap_tolerance`, or nudge `--beat-offset -0.1` |
| Chorus repeats identically | Repetition looks lazy | Vary `device` and `palette` between repeats; never reuse the same image |
