#!/usr/bin/env python3
"""
lyrics.py — read whatever the user gave us and turn it into *cues*.

A cue is the smallest unit the reel cuts on: one lyric fragment, usually 1–5
words — "Naina", "Zakhm Pe Marham", "Phool Pe Shabnam". Real reels never show a
whole verse at once, so long lines get split at natural seams (commas, dashes,
ellipses) and then by word budget.

Accepted inputs
---------------
  .json  {"segments":[{"text","start","end"}], ...}   (timed, preferred)
  .lrc   [mm:ss.xx] line                              (timed)
  .srt   standard subtitles                           (timed)
  .txt   one line per lyric                           (untimed)

Run standalone to eyeball the split:
    python lyrics.py --lyrics song.txt --duration 214 --out cues.json
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common

# Markers that mean "no words here" — kept as instrumental gaps, not cues.
INSTRUMENTAL = re.compile(r"^\s*[\[(](music|instrumental|intro|outro|interlude|hook|chorus|verse|bridge|drop|beat)[^\])]*[\])]\s*$", re.I)
OPEN_BRACKET_JUNK = re.compile(r"[\[(][^\])]*[\])]")
SEAMS = re.compile(r"\s*[,;|/—–]+|\s+-\s+|\.\.\.|…")

# Hinglish/Hindi postpositions and connectors read badly at the start of a cut:
# "ke aangan mein" should never open a shot, "raat ke" should close one.
LEAD_CONNECTORS = {
    "ke", "ki", "ka", "ko", "se", "mein", "me", "pe", "par", "tak", "aur", "ya",
    "toh", "to", "hi", "bhi", "na", "ek", "tha", "thi", "the", "hai", "ho", "ne",
    "the", "a", "an", "of", "in", "on", "at", "the", "and", "or", "but",
}


def clean(text: str) -> str:
    """Strip timestamps, section markers, stray punctuation and duplicate spaces."""
    text = OPEN_BRACKET_JUNK.sub(" ", text)
    text = text.replace("\u200b", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" -–—,;:.")


def split_cues(text: str, min_words: int = 1, max_words: int = 5) -> list[str]:
    """Split one lyric line into cue-sized fragments, preserving order.

    "Zakhm pe marham, phool pe shabnam" -> ["Zakhm Pe Marham", "Phool Pe Shabnam"]
    "Tere bina jeena kya jeena"         -> ["Tere Bina Jeena", "Kya Jeena"]
    """
    text = clean(text)
    if not text:
        return []

    parts: list[str] = []
    for chunk in SEAMS.split(text):
        chunk = clean(chunk)
        if not chunk:
            continue
        words = chunk.split()
        if len(words) <= max_words:
            parts.append(chunk)
            continue
        # Break long chunks into near-equal pieces, preferring to break *before*
        # a postposition or conjunction so each piece phrases like speech.
        pieces = -(-len(words) // max_words)
        # A phrase closes *after* its postposition, so the good break points are
        # one word past each connector: "Chandni gira ke | raat ke aangan mein".
        natural = [i + 1 for i in range(len(words) - 1) if words[i].lower() in LEAD_CONNECTORS]
        breaks: list[int] = []
        prev = 0
        for j in range(1, pieces):
            target = round(len(words) * j / pieces)
            options = [c for c in natural
                       if prev < c < len(words) and c - prev <= max_words + 1
                       and len(words) - c >= 1]
            point = min(options, key=lambda c: abs(c - target)) if options else target
            if point - prev < 1:
                point = min(prev + max_words, len(words) - 1)
            breaks.append(point)
            prev = point
        bounds = [0, *breaks, len(words)]
        for a, b in zip(bounds, bounds[1:]):
            if b > a:
                parts.append(" ".join(words[a:b]))

    # Never open a fragment on a connector — push it back onto the previous one.
    if len(parts) > 1:
        for i in range(1, len(parts)):
            words = parts[i].split()
            while len(words) > 1 and words[0].lower() in LEAD_CONNECTORS:
                moved = words.pop(0)
                parts[i - 1] = f"{parts[i - 1]} {moved}"
            parts[i] = " ".join(words)

    # Merge fragments that are too short to carry a shot on their own.
    merged: list[str] = []
    for part in parts:
        if merged and len(part.split()) < min_words:
            merged[-1] = f"{merged[-1]} {part}"
        else:
            merged.append(part)
    return [m for m in merged if m]


def _parse_lrc(raw: str) -> list[dict[str, Any]]:
    stamp = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
    rows: list[tuple[float, str]] = []
    offset = 0.0
    for line in raw.splitlines():
        meta = re.match(r"\[offset:\s*([+-]?\d+)\]", line.strip(), re.I)
        if meta:
            offset = float(meta.group(1)) / 1000.0
            continue
        times = stamp.findall(line)
        if not times:
            continue
        text = clean(stamp.sub("", line))
        for m, s in times:
            rows.append((int(m) * 60 + float(s), text))
    rows.sort(key=lambda r: r[0])
    segments = []
    for i, (start, text) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else start + 4.0
        if text:
            segments.append({"text": text, "start": max(0.0, start + offset), "end": end + offset})
    return segments


def _parse_srt(raw: str) -> list[dict[str, Any]]:
    blocks = re.split(r"\n\s*\n", raw.strip())
    segments = []
    ts = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        m = ts.search(block)
        if not m:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, m.groups())
        start = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000
        end = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000
        text = clean(" ".join(ln for ln in lines if not ts.search(ln) and not ln.strip().isdigit()))
        if text:
            segments.append({"text": text, "start": start, "end": end})
    return segments


def load(path: str, duration: float | None = None) -> tuple[list[dict[str, Any]], float | None]:
    """Return (segments, duration) where segments are timed if the source had timing.

    Untimed segments come back with start/end = None and the caller distributes
    them across the song.
    """
    if not os.path.exists(path):
        common.die(f"lyrics not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    raw = open(path, encoding="utf-8-sig").read()

    if ext == ".json":
        data = common.load_json(path)
        segments = data["segments"] if isinstance(data, dict) else data
        out = []
        for seg in segments:
            text = clean(str(seg.get("text", "")))
            if not text:
                continue
            out.append({"text": text, "start": float(seg.get("start", 0.0)),
                        "end": float(seg.get("end", seg.get("start", 0.0) + 3.0))})
        dur = (data.get("duration") if isinstance(data, dict) else None) or duration
        return out, dur

    if ext == ".lrc":
        segs = _parse_lrc(raw)
        return segs, duration or (segs[-1]["end"] if segs else None)
    if ext == ".srt":
        segs = _parse_srt(raw)
        return segs, duration or (segs[-1]["end"] if segs else None)

    # Plain text: one lyric per line, timing unknown.
    lines = []
    for line in raw.splitlines():
        if INSTRUMENTAL.match(line):
            continue
        text = clean(line)
        if text:
            lines.append(text)
    return [{"text": t, "start": None, "end": None} for t in lines], duration


def to_cues(segments: list[dict[str, Any]], duration: float, max_words: int = 5,
            min_words: int = 1) -> list[dict[str, Any]]:
    """Explode segments into weighted cues with provisional timings.

    Each cue carries `weight` (word count) so the planner can give longer lines
    a little more screen time, plus `parent_start`/`parent_end` for context.
    """
    timed = all(seg.get("start") is not None for seg in segments)
    if not timed:
        # Spread lines across the song by word count, leaving a short lead-in.
        lead = min(4.0, duration * 0.06)
        span = max(1.0, duration - lead - 0.8)
        total_words = sum(len(s["text"].split()) for s in segments) or 1
        cursor = lead
        for seg in segments:
            share = len(seg["text"].split()) / total_words * span
            seg["start"], seg["end"] = cursor, cursor + share
            cursor += share

    cues: list[dict[str, Any]] = []
    for seg in segments:
        frags = split_cues(seg["text"], min_words=min_words, max_words=max_words)
        if not frags:
            continue
        weights = [len(f.split()) for f in frags]
        total = sum(weights) or 1
        span = max(0.4, float(seg["end"]) - float(seg["start"]))
        cursor = float(seg["start"])
        for frag, w in zip(frags, weights):
            share = span * (w / total)
            cues.append({
                "text": frag,
                "start": round(cursor, 3),
                "end": round(cursor + share, 3),
                "weight": w,
                "parent": seg["text"],
            })
            cursor += share
    return cues


def transform_case(text: str, mode: str) -> str:
    if mode == "lower":
        return text.lower()
    if mode == "upper":
        return text.upper()
    if mode == "title":
        small = {"pe", "ka", "ki", "ke", "se", "me", "mein", "aur", "na", "hai", "ho", "the", "a", "of", "in", "to"}
        out = []
        for i, word in enumerate(text.split()):
            out.append(word.capitalize() if (i == 0 or word.lower() not in small) else word.lower())
        return " ".join(out)
    return text


def main() -> None:
    ap = argparse.ArgumentParser(description="Parse lyrics into cue-sized fragments.")
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--duration", type=float, help="song length (needed for untimed lyrics)")
    ap.add_argument("--max-words", type=int, default=5)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    segments, duration = load(args.lyrics, args.duration)
    if duration is None:
        common.die("plain-text lyrics need --duration (or pass --audio to reel_plan.py)")
    cues = to_cues(segments, duration, max_words=args.max_words)
    common.save_json(args.out, {"duration": duration, "cues": cues})
    common.info("lyrics", f"{len(cues)} cues from {len(segments)} lines")
    for cue in cues[:6]:
        common.info("lyrics", f"  {cue['start']:6.2f}–{cue['end']:6.2f}  {cue['text']}")


if __name__ == "__main__":
    main()
