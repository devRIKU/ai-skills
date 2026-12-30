#!/usr/bin/env python3
"""
fake3d_preview.py — a zero-Blender fallback renderer.

Draws the same word-by-word kinetic typography as the Blender scene, in 2D
with Pillow (offset copies fake the extrusion, a blur fakes the bloom). Use
it to check timing and pacing in seconds, before spending minutes on a
Blender render, or when Blender is not installed.

    python fake3d_preview.py --timeline timeline.json \
        --config config/typography_preset.json --out build/frames

Writes frame_0001.png ... at the preset's width/height/fps — the same
contract the Blender scene writes, so compose.py does not care which one ran.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def find_font(cfg: dict) -> str:
    p = cfg.get("font_path") or ""
    if p and os.path.exists(p):
        return p
    for c in FONT_CANDIDATES:
        if os.path.exists(c):
            return c
    sys.exit("fake3d_preview: no bold font found — set \"font_path\" in the preset")


def pop_scale(u: float) -> float:
    """u = seconds since the word appeared. Overshoot, then settle."""
    if u < 0.10:
        return 0.50 + 0.70 * (u / 0.10)          # 0.50 -> 1.20
    if u < 0.24:
        return 1.20 - 0.20 * ((u - 0.10) / 0.14)  # 1.20 -> 1.00
    return 1.0


def fit_size(draw, text, font_path, max_w, start):
    size = int(start)
    while size > 16:
        f = ImageFont.truetype(font_path, size)
        if draw.textlength(text, font=f) <= max_w:
            return size
        size -= 4
    return size


def make_bg(w, h, bg):
    """Vertical gradient, a touch lighter in the middle — depth without Blender."""
    top = tuple(int(c * 255) for c in bg)
    mid = tuple(min(255, int(c * 255) + 14) for c in bg)
    img = Image.new("RGB", (w, h), top)
    px = img.load()
    for y in range(h):
        u = abs((y / (h - 1)) - 0.5) * 2.0
        c = tuple(int(mid[k] + (top[k] - mid[k]) * u) for k in range(3))
        for x in range(w):
            px[x, y] = c
    return img.convert("RGBA")


def draw_word(bg, text, size, color, depth):
    """Composite one fake-extruded word centred on a copy of the background."""
    w, h = bg.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT_PATH, size)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    tw, th = x1 - x0, y1 - y0
    x = (w - tw) / 2 - x0
    y = (h - th) / 2 - y0

    # fake extrusion: darker copies stepping down-right behind the face
    for k in range(depth, 0, -1):
        shade = 0.30 + 0.45 * (1.0 - k / depth)
        fill = (int(color[0] * shade), int(color[1] * shade), int(color[2] * shade), 255)
        d.text((x + k * 0.9, y + k * 0.9), text, font=font, fill=fill)
    d.text((x, y), text, font=font, fill=(color[0], color[1], color[2], 255))

    glow = layer.filter(ImageFilter.GaussianBlur(max(2, size // 14)))
    out = bg.copy()
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out


def main() -> None:
    global FONT_PATH

    ap = argparse.ArgumentParser(description="2D fallback renderer for the typography edit")
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="build/frames")
    ap.add_argument("--still", type=float, default=None,
                    help="render only this timestamp (seconds) to --still-out")
    ap.add_argument("--still-out", default="preview.png")
    args = ap.parse_args()

    with open(args.timeline) as fh:
        tl = json.load(fh)
    with open(args.config) as fh:
        cfg = json.load(fh)

    FONT_PATH = find_font(cfg)
    W, H, FPS = int(cfg["width"]), int(cfg["height"]), int(cfg["fps"])
    palette = [(int(c[0] * 255), int(c[1] * 255), int(c[2] * 255)) for c in cfg["palette"]]
    bg = make_bg(W, H, cfg["bg"])
    words = tl["words"]

    # fit each word once
    scratch = ImageDraw.Draw(Image.new("RGB", (W, H)))
    base = {}
    for i, w in enumerate(words):
        text = w["text"].upper() if cfg.get("text_case", "upper") == "upper" else w["text"]
        base[i] = fit_size(scratch, text, FONT_PATH, W * 0.84, H * 0.22)

    def frame_at(t: float) -> Image.Image:
        img = bg.copy()
        for i, w in enumerate(words):
            end = w.get("display_end", w["end"])
            if w["start"] <= t < end:
                text = w["text"].upper() if cfg.get("text_case", "upper") == "upper" else w["text"]
                s = pop_scale(t - w["start"])
                size = max(12, int(base[i] * s))
                depth = max(3, int(size * 0.05))
                img = draw_word(img, text, size, palette[w["line"] % len(palette)], depth)
                break
        return img

    if args.still is not None:
        frame_at(args.still).convert("RGB").save(args.still_out)
        print("still -> %s" % args.still_out)
        return

    os.makedirs(args.out, exist_ok=True)
    n = int(math.ceil(tl["duration"] * FPS))
    for f in range(1, n + 1):
        frame_at((f - 1) / float(FPS)).convert("RGB").save(
            os.path.join(args.out, "frame_%04d.png" % f))
    print("2D preview: %d frames -> %s" % (n, args.out))


if __name__ == "__main__":
    main()
