#!/usr/bin/env python3
"""
overlay.py — the subtitle layer: small, warm, centred, and *always* inside the
bottom letterbox bar so it never fights the artwork.

The reel look depends on this discipline: one lyric fragment, one line, no
outline bloat, gentle fades, sitting in the black bar exactly like the reference
frames. Text is never baked into the generated images.

    python overlay.py --plan build/plan.json --out build/lyrics.ass [--srt build/lyrics.srt]
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common


def wrap(text: str, max_chars: int) -> str:
    """Break a long line at the balanced space nearest the middle."""
    text = text.strip()
    if len(text) <= max_chars or " " not in text:
        return text
    words = text.split()
    best, best_delta = None, 1e9
    for i in range(1, len(words)):
        first, second = " ".join(words[:i]), " ".join(words[i:])
        delta = abs(len(first) - len(second))
        if delta < best_delta and max(len(first), len(second)) <= max_chars:
            best, best_delta = (first, second), delta
    return "\\N".join(best) if best else text


def _karaoke(text: str, start: float, end: float) -> str:
    """Per-word highlight tags, weighted by word length."""
    words = text.split()
    if not words:
        return text
    total = sum(len(w) + 1 for w in words)
    cursor = start
    parts = []
    for word in words:
        share = (len(word) + 1) / total
        cs = int(round(share * (end - start) * 100))
        parts.append(f"{{\\k{cs}}}{word}")
        cursor += share * (end - start)
    return " ".join(parts)


def build_ass(plan_obj: dict, out_path: str) -> str:
    fmt = plan_obj.get("format", {})
    sub = plan_obj.get("subtitles", {})
    w = int(fmt.get("width", 1080))
    h = int(fmt.get("height", 1920))
    letterbox = float(fmt.get("letterbox", 0.055))
    safe = float(fmt.get("safe_margin", 0.08))

    size = max(18, int(float(sub.get("size_ratio", 0.03)) * h))
    color = common.rgb_to_ass(common.hex_to_rgb(sub.get("color", "#f0e6d8")))
    shadow_rgb = common.rgb_to_ass(common.hex_to_rgb("#1b1615"), alpha=0x60)
    font = sub.get("font", "DejaVu Serif")
    spacing = float(sub.get("letter_spacing", 1.0))
    fade_in = int(float(sub.get("fade_in", 0.18)) * 1000)
    fade_out = int(float(sub.get("fade_out", 0.22)) * 1000)
    max_chars = int(sub.get("max_chars", 42))
    karaoke = bool(sub.get("karaoke", False))
    shadow = float(sub.get("shadow", 0.35))

    # Vertically centre the line inside the bottom bar (MarginV is measured from
    # the bottom edge to the *baseline* box, so half the bar is close enough).
    margin_v = max(8, int(h * letterbox * 0.52))

    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {w}",
        f"PlayResY: {h}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
         "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
         "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"),
        (f"Style: Lyric,{font},{size},{color},{color},{shadow_rgb},{shadow_rgb},"
         f"0,0,0,0,100,100,{spacing},0,1,0,{shadow:.1f},2,{int(w * safe)},{int(w * safe)},{margin_v},1"),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    events = []
    for shot in plan_obj["shots"]:
        text = (shot.get("subtitle") or "").strip()
        if not text or not sub.get("enabled", True):
            continue
        if sub.get("uppercase_chorus") and float(shot.get("energy", 0)) > 0.72:
            text = text.upper()
        start = float(shot["start"])
        end = float(shot["end"])
        body = _karaoke(text, start, end) if karaoke else wrap(text, max_chars)
        events.append(
            f"Dialogue: 0,{common.ass_time(start)},{common.ass_time(end)},Lyric,,0,0,0,,"
            f"{{\\fad({fade_in},{fade_out})}}{body}"
        )

    common.ensure_dir(os.path.dirname(out_path) or ".")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(header + events) + "\n")
    return out_path


def build_srt(plan_obj: dict, out_path: str) -> str:
    lines = []
    n = 0
    for shot in plan_obj["shots"]:
        text = (shot.get("subtitle") or "").strip()
        if not text:
            continue
        n += 1
        lines.append(f"{n}\n{common.srt_time(shot['start'])} --> {common.srt_time(shot['end'])}\n"
                     f"{text.replace(chr(92) + 'N', chr(10))}\n")
    common.ensure_dir(os.path.dirname(out_path) or ".")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return out_path


def subtitle_filter(ass_path: str) -> str:
    """A filtergraph-safe `subtitles=` argument.

    libass wants forward slashes and colon-escaped paths; simplest reliable route
    is to copy the file to a boring name in the current build dir.
    """
    safe = ass_path.replace("\\", "/")
    safe = safe.replace(":", r"\:").replace("'", r"\'")
    return f"subtitles=filename='{safe}'"


def main() -> None:
    ap = argparse.ArgumentParser(description="Build ASS/SRT subtitles from a reel plan.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True, help="output .ass path")
    ap.add_argument("--srt", help="also write an .srt sidecar")
    args = ap.parse_args()

    plan_obj = common.load_json(args.plan)
    build_ass(plan_obj, args.out)
    if args.srt:
        build_srt(plan_obj, args.srt)
    count = sum(1 for s in plan_obj["shots"] if (s.get("subtitle") or "").strip())
    common.info("overlay", f"{count} subtitle events -> {args.out}")


if __name__ == "__main__":
    main()
