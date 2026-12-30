#!/usr/bin/env python3
"""
plan_timeline.py — turn lyrics + a beat grid into a word-by-word timeline.

    python plan_timeline.py --lyrics lyrics.txt --beats beats.json --out timeline.json

Lyrics input (one line per lyric, optional [mm:ss.xx] stamp):

    [0:00.50] TURN THE LIGHT
    [0:02.00] HOLD THE FRAME
    HOLD THE FRAME          <- no stamp: snapped to the beat grid

Output timeline.json — this is the single file every scene builder and the
2D preview read:

    {"fps": 30, "bpm": 120.0, "duration": 6.0,
     "beats": [...],
     "lines": [{"text": "TURN THE LIGHT", "start": 0.5, "end": 2.0}],
     "words": [{"text": "TURN", "start": 0.5, "end": 0.75, "line": 0, "index": 0,
                "display_end": 0.75}],
     "cuts": [0.0, 2.0, 4.0]}
"""
from __future__ import annotations

import argparse
import json
import re
import sys

STAMP = re.compile(r"^\s*\[(\d+):(\d+(?:\.\d+)?)\]\s*(.*)$")


def read_lyrics(path: str):
    """-> [(text, start_or_None), ...]"""
    out = []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = STAMP.match(line)
            if m:
                start = int(m.group(1)) * 60 + float(m.group(2))
                out.append((m.group(3).strip(), start))
            else:
                out.append((line, None))
    if not out:
        sys.exit("plan_timeline: no lyric lines in %s" % path)
    return out


def snap(t: float, grid, tol: float) -> float:
    if not grid:
        return t
    nearest = min(grid, key=lambda b: abs(b - t))
    return nearest if abs(nearest - t) <= tol else t


def build(lines, beats, duration, fps, beats_per_line, start_beat, snap_tol):
    # 1. start time for every line
    starts = []
    beat_cursor = start_beat
    prev = None
    for text, stamped in lines:
        if stamped is not None:
            starts.append(float(stamped))
            prev = float(stamped)
            if beats:
                beat_cursor = min(range(len(beats)), key=lambda i: abs(beats[i] - prev)) + beats_per_line
        else:
            if beats and beat_cursor < len(beats):
                starts.append(float(beats[beat_cursor]))
                beat_cursor += beats_per_line
            elif prev is not None:
                starts.append(prev + 2.0)
            else:
                starts.append(0.0)
            prev = starts[-1]

    # 2. line end = next line start (last one gets 2 s or the end of the song)
    line_rows = []
    for i, (text, _) in enumerate(lines):
        start = starts[i]
        end = starts[i + 1] if i + 1 < len(starts) else min(duration, start + 2.0)
        if end <= start:
            end = start + 0.4
        line_rows.append({"text": text, "start": round(start, 3), "end": round(end, 3)})

    # 3. split each line into words, evenly spaced, optionally snapped to beats
    words = []
    for li, row in enumerate(line_rows):
        toks = row["text"].split()
        if not toks:
            continue
        span = row["end"] - row["start"]
        step = span / len(toks)
        for wi, tok in enumerate(toks):
            w_start = snap(row["start"] + wi * step, beats, snap_tol) if wi else row["start"]
            w_end = snap(row["start"] + (wi + 1) * step, beats, snap_tol) \
                if wi + 1 < len(toks) else row["end"]
            w_end = max(w_end, w_start + 0.12)
            words.append({"text": tok, "start": round(w_start, 3), "end": round(w_end, 3),
                          "line": li, "index": wi})

    # 4. a word stays on screen until the next word starts (the "one word at a time" look)
    for i, w in enumerate(words):
        if i + 1 < len(words):
            nxt = words[i + 1]["start"]
            w["display_end"] = round(min(nxt, w["end"] + 0.6) if nxt > w["start"] else w["end"], 3)
        else:
            w["display_end"] = w["end"]

    cuts = [round(b, 3) for b in beats[::4]] if beats else [0.0]
    return {"fps": fps, "duration": round(duration, 3),
            "lines": line_rows, "words": words, "cuts": cuts}


def main() -> None:
    ap = argparse.ArgumentParser(description="Lyrics + beats -> word timeline")
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--beats", required=True, help="beats.json from analyze_audio.py")
    ap.add_argument("--out", default="timeline.json")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--beats-per-line", type=int, default=2,
                    help="for unstamped lines: beats between line starts")
    ap.add_argument("--start-beat", type=int, default=0)
    ap.add_argument("--snap-tol", type=float, default=0.09,
                    help="seconds; word starts within this of a beat snap to it")
    args = ap.parse_args()

    with open(args.beats) as fh:
        beat_data = json.load(fh)
    beats = beat_data.get("beats", [])
    duration = beat_data.get("duration", 15.0)

    tl = build(read_lyrics(args.lyrics), beats, duration, args.fps,
               args.beats_per_line, args.start_beat, args.snap_tol)
    tl["bpm"] = beat_data.get("bpm")
    tl["beats"] = beats

    with open(args.out, "w") as fh:
        json.dump(tl, fh, indent=1)

    print("timeline: %d lines, %d words, %.2fs -> %s"
          % (len(tl["lines"]), len(tl["words"]), tl["duration"], args.out))


if __name__ == "__main__":
    main()
