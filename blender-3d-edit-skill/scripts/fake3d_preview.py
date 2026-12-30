#!/usr/bin/env python3
"""
fake3d_preview.py — the small-VM renderer: 2D kinetic typography, no Blender.

Same word-by-word timing as the Blender scene, drawn with Pillow (offset
copies fake the extrusion, a blur fakes the bloom). Each word is rendered
ONCE into a sprite and the frames only resize and paste it, so a 180-frame
1080x1920 sequence costs a few seconds on one core instead of minutes.

    python fake3d_preview.py --timeline timeline.json \
        --config config/typography_preset.json --out build/frames

Writes frame_0001.png ... at the preset's width/height/fps — the same
contract the Blender scene writes, so compose.py cannot tell which one ran.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_PATH = ""
FONT_CANDIDATES = {
    "sans": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ],
    "serif": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "C:/Windows/Fonts/georgiab.ttf",
    ],
}

SPRITE_SCALE = 1.25        # sprites are drawn at the biggest pop scale, then shrunk


def find_font(cfg: dict) -> str:
    p = cfg.get("font_path") or ""
    if p and os.path.exists(p):
        return p
    for c in FONT_CANDIDATES.get(cfg.get("font_kind", "sans"), FONT_CANDIDATES["sans"]):
        if os.path.exists(c):
            return c
    sys.exit("fake3d_preview: no bold font found — set \"font_path\" in the preset")


def pop_scale(u: float) -> float:
    """u = seconds since the word appeared. Overshoot, then settle."""
    if u < 0.10:
        return 0.50 + 0.70 * (u / 0.10)            # 0.50 -> 1.20
    if u < 0.24:
        return 1.20 - 0.20 * ((u - 0.10) / 0.14)   # 1.20 -> 1.00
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
    """Vertical gradient, a touch lighter in the middle. numpy, so it is instant."""
    top = np.array(bg, dtype=np.float32) * 255.0
    mid = np.minimum(255.0, top + 14.0)
    u = np.abs(np.linspace(-1.0, 1.0, h, dtype=np.float32))[:, None]
    col = (mid + (top - mid) * u)[:, None, :]              # (h, 1, 3)
    arr = np.repeat(col, w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def make_sprite(text, size, color, depth, glow):
    """One word, extruded + bloomed, cropped to its ink. Returns (image, w, h)."""
    font = ImageFont.truetype(FONT_PATH, size)
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    x0, y0, x1, y1 = probe.textbbox((0, 0), text, font=font)
    pad = int(glow * 2.5) + depth + 8
    w = (x1 - x0) + pad * 2
    h = (y1 - y0) + pad * 2

    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = pad - x0, pad - y0

    for k in range(depth, 0, -1):                       # fake extrusion
        shade = 0.30 + 0.45 * (1.0 - k / depth)
        d.text((ox + k * 0.9, oy + k * 0.9), text, font=font,
               fill=(int(color[0] * shade), int(color[1] * shade), int(color[2] * shade), 255))
    d.text((ox, oy), text, font=font, fill=(color[0], color[1], color[2], 255))

    glow_img = layer.filter(ImageFilter.GaussianBlur(glow))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow_img)
    out.alpha_composite(layer)
    return out, w, h


def main() -> None:
    global FONT_PATH

    ap = argparse.ArgumentParser(description="Small-VM 2D renderer for the typography edit")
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

    # one sprite per word: fit the size, draw once, reuse on every frame
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    sprites = []
    for i, w in enumerate(words):
        text = w["text"].upper() if cfg.get("text_case", "upper") == "upper" else w["text"]
        size = fit_size(probe, text, FONT_PATH, W * 0.84, H * 0.22)
        size = max(12, int(size * SPRITE_SCALE))
        color = palette[w["line"] % len(palette)]
        img, sw, sh = make_sprite(text, size, color,
                                  depth=max(3, int(size * 0.05)),
                                  glow=max(2, size // 14))
        sprites.append((img, sw, sh))

    def frame_at(t: float) -> Image.Image:
        img = bg.copy()
        for i, w in enumerate(words):
            if w["start"] <= t < w.get("display_end", w["end"]):
                s = pop_scale(t - w["start"]) / SPRITE_SCALE
                sp, sw, sh = sprites[i]
                nw, nh = max(1, int(sw * s)), max(1, int(sh * s))
                if (nw, nh) != (sw, sh):
                    sp = sp.resize((nw, nh), Image.BILINEAR)
                img.alpha_composite(sp, ((W - nw) // 2, (H - nh) // 2))
                break
        return img

    if args.still is not None:
        frame_at(args.still).convert("RGB").save(args.still_out)
        print("still -> %s" % args.still_out)
        return

    os.makedirs(args.out, exist_ok=True)
    n = int(math.ceil(tl["duration"] * FPS))
    jpeg = str(cfg.get("image_format", "PNG")).upper() == "JPEG"
    ext = ".jpg" if jpeg else ".png"
    quality = int(cfg.get("jpeg_quality", 88))
    for f in range(1, n + 1):
        im = frame_at((f - 1) / float(FPS)).convert("RGB")
        path = os.path.join(args.out, "frame_%04d%s" % (f, ext))
        if jpeg:
            im.save(path, quality=quality, subsampling=1)
        else:
            im.save(path)
    print("2D preview: %d frames (%s) -> %s" % (n, ext, args.out))


if __name__ == "__main__":
    main()
