#!/usr/bin/env python3
"""
overlay_hud.py — the Minecraft "in-game" layer: HUD (hearts, hunger, hotbar,
crosshair) plus the blocky pixel-font lyric word, burned onto the rendered
frames.

    python overlay_hud.py --frames build/frames --timeline build/timeline.json \
        --config config/mcgameplay_preset.json

Reads every frame_*.png / frame_*.jpg in --frames, writes the same names to
--out (default: in place). Sizes and colours come from the preset's "hud" and
"lyrics_style" blocks; everything scales with the frame height.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelfont import (HEART, FOOD, SLOT, draw_sprite, draw_text, text_width)  # noqa: E402


def draw_hud(d: ImageDraw.ImageDraw, W: int, H: int, hud: dict) -> None:
    u = H / 1080.0
    slots = int(hud.get("hotbar_slots", 9))
    slot_px = max(8, int(W * 0.042 * float(hud.get("slot_scale", 1.0))))
    gap = max(1, int(slot_px * 0.05))
    bar_w = slots * (slot_px + gap) - gap
    x0 = (W - bar_w) // 2
    y0 = H - slot_px - int(18 * u)

    # hotbar: dark strip + slots
    d.rectangle([x0 - gap, y0 - gap, x0 + bar_w + gap, y0 + slot_px + gap],
                fill=(24, 24, 30, 170))
    for i in range(slots):
        sx = x0 + i * (slot_px + gap)
        sel = (i == int(hud.get("slot", 0)))
        draw_sprite(d, SLOT, sx, y0, max(1, slot_px // 8),
                    (200, 200, 210, 255) if sel else (90, 90, 100, 255))
        d.rectangle([sx + 2, y0 + 2, sx + slot_px - 3, y0 + slot_px - 3],
                    fill=(70, 70, 80, 160) if not sel else (110, 110, 120, 190))

    # hearts (left) and hunger (right) above the bar — 10 of each must fit in half the bar
    icon = max(1, bar_w // 160)
    iw, ih = 7 * icon, 6 * icon
    hearts = int(hud.get("hearts", 3))
    hunger = int(hud.get("hunger", 10))
    row_y = y0 - ih - int(8 * u)
    for i in range(10):
        on = i < hearts
        draw_sprite(d, HEART, x0 + i * (iw + icon), row_y, icon,
                    (215, 40, 45, 255) if on else (45, 40, 45, 255))
        on = i < hunger
        draw_sprite(d, FOOD, x0 + bar_w - (i + 1) * (iw + icon), row_y, icon,
                    (205, 150, 70, 255) if on else (45, 40, 45, 255))

    # crosshair
    if hud.get("crosshair", True):
        cw = max(2, int(3 * u))
        cl = int(11 * u)
        cx, cy = W // 2, H // 2
        d.rectangle([cx - cl, cy - cw // 2, cx + cl, cy + cw // 2], fill=(235, 235, 235, 170))
        d.rectangle([cx - cw // 2, cy - cl, cx + cw // 2, cy + cl], fill=(235, 235, 235, 170))


def main() -> None:
    ap = argparse.ArgumentParser(description="Burn the Minecraft HUD + pixel lyric onto the frames")
    ap.add_argument("--frames", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="", help="output dir (default: overwrite in place)")
    args = ap.parse_args()

    with open(args.timeline) as fh:
        tl = json.load(fh)
    with open(args.config) as fh:
        cfg = json.load(fh)

    hud = cfg.get("hud", {})
    ls = cfg.get("lyrics_style", {})
    fps = int(tl.get("fps", cfg.get("fps", 30)))

    paths = sorted(glob.glob(os.path.join(args.frames, "frame_*.png")) +
                   glob.glob(os.path.join(args.frames, "frame_*.jpg")))
    if not paths:
        sys.exit("overlay_hud: no frame_* in " + args.frames)
    out_dir = args.out or args.frames
    os.makedirs(out_dir, exist_ok=True)

    word_color = tuple(int(c * 255) for c in ls.get("color", [0.86, 0.89, 0.96])) + (255,)
    shade = tuple(int(c * 255) for c in ls.get("shadow", [0.10, 0.13, 0.22]))

    for idx, path in enumerate(paths):
        t = idx / float(fps)
        im = Image.open(path).convert("RGBA")
        W, H = im.size
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        draw_hud(d, W, H, hud)

        for w in tl["words"]:
            if w["start"] <= t < w.get("display_end", w["end"]):
                text = w["text"].upper() if cfg.get("text_case", "upper") == "upper" else w["text"]
                scale = max(2, int(H * float(ls.get("size", 0.085)) / 7.0))
                tw = text_width(text, scale)
                x = int(W * float(ls.get("x", 0.60)))
                x = min(x, W - tw - scale - 10)
                y = int(H * float(ls.get("y", 0.74)))
                draw_text(d, text, x, y, scale, word_color,
                          extrude=max(2, scale // 2), extrude_color=shade)
                break

        Image.alpha_composite(im, ov).convert("RGB").save(os.path.join(out_dir, os.path.basename(path)))

    print("hud overlay: %d frames -> %s" % (len(paths), out_dir))


if __name__ == "__main__":
    main()
