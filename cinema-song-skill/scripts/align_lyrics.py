#!/usr/bin/env python3
"""
align_lyrics.py — Turn raw lyrics into timed segments.

Accepts three input shapes and emits a single JSON list of:
    [{"text": str, "start": float, "end": float}, ...]

Inputs
------
  * .txt   one lyric line per row (no timestamps) -> spread across the song,
           optionally snapped to detected musical beats.
  * .lrc   standard LRC with [mm:ss.xx] timestamps.
  * .json  {"segments": [...]} or a bare list of timed lines.

Outputs a JSON file you can hand straight to place_lyrics.py / build.py.

Dependencies: numpy (always), librosa (only for --beats).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

import numpy as np

# Make sibling imports work whether run as a script or imported.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# --------------------------------------------------------------------------- #
# Loading helpers
# --------------------------------------------------------------------------- #
def parse_lrc(text: str):
    """Parse LRC text into a time-sorted list of (start_seconds, line)."""
    rows = []
    # An LRC line may carry several timestamps before the words.
    for line in text.splitlines():
        stamps = re.findall(r"\[(\d{1,2}):(\d{1,2}(?:\.\d{1,3})?)\]", line)
        if not stamps:
            continue
        content = re.sub(r"\[.*?\]", "", line).strip()
        if not content:
            continue
        for mm, ss in stamps:
            t = int(mm) * 60 + float(ss)
            rows.append((t, content))
    rows.sort(key=lambda r: r[0])
    return rows


def rows_to_segments(rows):
    """Convert (start, text) rows into segments with inferred ends."""
    segs = []
    for i, (start, text) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else start + 4.0
        segs.append({"text": text, "start": round(start, 3), "end": round(end, 3)})
    return segs


def audio_duration(path: str) -> float:
    """Return audio duration in seconds using MoviePy (ffmpeg)."""
    from moviepy.editor import AudioFileClip

    with AudioFileClip(path) as a:
        return float(a.duration)


def detect_beats(path: str):
    """Return a sorted list of beat times (seconds), or None if unavailable."""
    try:
        import librosa
    except Exception as exc:  # pragma: no cover - optional dep
        print(f"[align] librosa not available, skipping beat detection ({exc})")
        return None
    try:
        y, sr = librosa.load(path, sr=22050, mono=True)
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="frames")
        times = librosa.frames_to_time(beats, sr=sr)
        print(f"[align] detected tempo ~{float(tempo):.1f} BPM, {len(times)} beats")
        return [float(t) for t in times]
    except Exception as exc:  # pragma: no cover
        print(f"[align] beat detection failed ({exc}); using even spacing")
        return None


def spread_lines_evenly(lines, duration, beats=None):
    """Assign each line a start/end across `duration`.

    If `beats` are provided, each line start snaps to the beat nearest an
    even target so the words land *with* the music.
    """
    n = len(lines)
    if duration is None or duration <= 0:
        duration = n * 3.0  # fallback: 3s per line
    if beats and len(beats) >= 2:
        usable = [b for b in beats if 0.0 < b < duration]
        if len(usable) >= 2:
            targets = np.linspace(0.0, duration, n, endpoint=False)
            starts = [min(usable, key=lambda b: abs(b - t)) for t in targets]
            starts = sorted(set(round(s, 3) for s in starts))
            # Re-map lines onto the (possibly deduplicated) beat starts.
            segs = []
            for i, line in enumerate(lines):
                s = starts[min(i, len(starts) - 1)]
                nxt = starts[min(i + 1, len(starts) - 1)]
                e = nxt if nxt > s else min(duration, s + 3.0)
                segs.append({"text": line, "start": s, "end": round(e, 3)})
            return segs
    # Pure even spacing (no beats, or too few).
    step = duration / max(1, n)
    return [
        {"text": line, "start": round(i * step, 3), "end": round((i + 1) * step, 3)}
        for i, line in enumerate(lines)
    ]


# --------------------------------------------------------------------------- #
# Public entry
# --------------------------------------------------------------------------- #
def load_lyrics(path: str, audio_path: str | None = None):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data.get("segments", [])
        return data
    if ext == ".lrc":
        with open(path, encoding="utf-8") as f:
            return rows_to_segments(parse_lrc(f.read()))
    # default: plain text
    with open(path, encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]
    dur = audio_duration(audio_path) if audio_path else None
    return lines, dur  # caller decides beats


def main():
    ap = argparse.ArgumentParser(description="Align lyrics to time.")
    ap.add_argument("--lyrics", required=True, help=".txt / .lrc / .json lyrics")
    ap.add_argument("--audio", help="audio file (enables duration + beat snapping)")
    ap.add_argument("--out", required=True, help="output .json path")
    ap.add_argument("--beats", action="store_true", help="snap plain text to beats")
    args = ap.parse_args()

    ext = os.path.splitext(args.lyrics)[1].lower()
    if ext == ".json":
        segs = load_lyrics(args.lyrics)
    elif ext == ".lrc":
        segs = load_lyrics(args.lyrics)
    else:
        lines, dur = load_lyrics(args.lyrics, args.audio)
        beats = detect_beats(args.audio) if (args.beats and args.audio) else None
        segs = spread_lines_evenly(lines, dur, beats)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(segs, f, indent=2, ensure_ascii=False)
    print(f"[align] wrote {len(segs)} segments -> {args.out}")


if __name__ == "__main__":
    main()
