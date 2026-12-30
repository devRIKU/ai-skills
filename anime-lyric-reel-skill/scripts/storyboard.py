#!/usr/bin/env python3
"""
storyboard.py — one image that tells you whether the edit works.

Lays every shot out as a numbered card with its timing, device, motif and lyric,
tinting missing frames red. Review this before spending time on a full render —
it is the fastest way to catch a bad cue split or a repeated device.

    python storyboard.py --plan build/plan.json --frames build/frames \
        --out build/storyboard.png [--cols 5]
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common

CARD_W = 216
PAD = 10
CAPTION_H = 62
HEADER_H = 74


def _thumb(path: str, w: int, h: int):
    from PIL import Image, ImageDraw

    if os.path.exists(path):
        try:
            img = Image.open(path).convert("RGB")
            return img.resize((w, h), Image.Resampling.LANCZOS)
        except Exception:
            pass
    blank = Image.new("RGB", (w, h), (60, 20, 18))
    d = ImageDraw.Draw(blank)
    d.line([(0, 0), (w, h)], fill=(120, 50, 40), width=2)
    d.line([(w, 0), (0, h)], fill=(120, 50, 40), width=2)
    font = common.find_font("sans")
    if font:
        from PIL import ImageFont

        d.text((12, h // 2 - 16), "MISSING", font=ImageFont.truetype(font, 20), fill=(230, 190, 170))
    return blank


def build(plan_obj: dict, frames_dir: str, out: str, cols: int = 5) -> tuple[str, int, int]:
    from PIL import Image, ImageDraw, ImageFont

    shots = plan_obj["shots"]
    fmt = plan_obj.get("format", {})
    aspect = float(fmt.get("width", 1080)) / float(fmt.get("height", 1920))
    card_h = int(CARD_W / aspect)
    rows = (len(shots) + cols - 1) // cols

    sheet_w = cols * CARD_W + (cols + 1) * PAD
    sheet_h = HEADER_H + rows * (card_h + CAPTION_H + PAD) + PAD
    sheet = Image.new("RGB", (sheet_w, sheet_h), (22, 18, 16))
    d = ImageDraw.Draw(sheet)

    serif = common.find_font("serif")
    sans = common.find_font("sans")
    bold = common.find_font("sans_bold") or sans
    f_title = ImageFont.truetype(bold, 22) if bold else None
    f_small = ImageFont.truetype(sans, 13) if sans else None
    f_lyric = ImageFont.truetype(serif, 16) if serif else f_small

    title = f"STORYBOARD · {plan_obj['duration']:.1f}s · {plan_obj['bpm']:.0f} bpm · {len(shots)} shots"
    if f_title:
        d.text((PAD, 22), title, font=f_title, fill=(246, 234, 216))
    if f_small:
        d.text((PAD, 50), f"{plan_obj.get('style_name','')} · grid: {plan_obj.get('grid_source','')} · "
                          f"frames: {frames_dir}", font=f_small, fill=(190, 160, 140))

    missing = 0
    for i, shot in enumerate(shots):
        r, c = divmod(i, cols)
        x = PAD + c * (CARD_W + PAD)
        y = HEADER_H + r * (card_h + CAPTION_H + PAD)
        path = os.path.join(frames_dir, os.path.basename(shot["image"]))
        thumb = _thumb(path, CARD_W, card_h)
        sheet.paste(thumb, (x, y))
        if not os.path.exists(path):
            missing += 1

        d.rectangle([x, y, x + CARD_W - 1, y + card_h - 1], outline=(70, 50, 42))
        if f_small:
            d.text((x + 6, y + 6), f"{i + 1:02d}", font=f_small, fill=(255, 240, 220))
            secs = f"{shot['start']:5.1f}s"
            d.text((x + CARD_W - 52, y + 6), secs, font=f_small, fill=(255, 240, 220))
        if f_lyric:
            lyric = (shot.get("subtitle") or "— instrumental —")
            if len(lyric) > 26:
                lyric = lyric[:25] + "…"
            d.text((x + 6, y + card_h + 6), lyric, font=f_lyric, fill=(246, 234, 216))
        if f_small:
            d.text((x + 6, y + card_h + 26), f"{shot['device']} · {shot['motif']}",
                   font=f_small, fill=(214, 176, 120))
            d.text((x + 6, y + card_h + 42), f"{shot['duration']:.2f}s · e{shot['energy']:.2f} · "
                                             f"{shot['motion']['type']}", font=f_small, fill=(150, 130, 120))

    common.ensure_dir(os.path.dirname(out) or ".")
    sheet.save(out, optimize=True)
    return out, len(shots), missing


def main() -> None:
    ap = argparse.ArgumentParser(description="Render a contact sheet of the reel plan.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=5)
    args = ap.parse_args()

    plan_obj = common.load_json(args.plan)
    out, total, missing = build(plan_obj, args.frames, args.out, cols=args.cols)
    common.info("storyboard", f"{total} shots · {missing} missing -> {out}")


if __name__ == "__main__":
    main()
