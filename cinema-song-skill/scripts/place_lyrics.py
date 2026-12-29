#!/usr/bin/env python3
"""
place_lyrics.py — Render song lyrics *into* the scene.

For each timed lyric segment we:
  1. pick a "recipe" (sky / wall / neon / float / reflection / glitch) that
     rotates through the song,
  2. render the text with that recipe's style (color, stroke, glow, glitch,
     flip, skew) using Pillow (no ImageMagick needed),
  3. drop it into a contrast-aware, rule-of-thirds safe band of the frame,
  4. composite it over the footage with a soft fade in/out.

The text is layered *over* the video, so the underlying shot is preserved and
the words always stay readable.

Dependencies: numpy, Pillow, moviepy.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from moviepy.editor import ImageClip, CompositeVideoClip, vfx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# --------------------------------------------------------------------------- #
# Font + color helpers
# --------------------------------------------------------------------------- #
DEFAULT_FONTS = [
    "DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/HelveticaNeue-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segobd.ttf",
]


def load_font(path: str | None, size: int) -> ImageFont.ImageFont:
    if path:
        return ImageFont.truetype(path, size)
    for f in DEFAULT_FONTS:
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


def hex2rgba(h: str, alpha: int = 255):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (r, g, b, alpha)


# --------------------------------------------------------------------------- #
# Text rendering (one lyric line -> RGBA PIL image)
# --------------------------------------------------------------------------- #
def make_text_image(text, canvas_w, canvas_h, style, font_path=None, font_size=None):
    fs = int(font_size or max(20, canvas_w * 0.06))
    font = load_font(font_path, fs)
    pad = int(fs * 0.5)

    # Measure first so we size the canvas tightly around the glyphs.
    probe = Image.new("RGBA", (2, 2))
    bbox = ImageDraw.Draw(probe).textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    W, H = tw + pad * 2, th + pad * 2

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    color = hex2rgba(style.get("color", "#ffffff"))
    stroke_c = hex2rgba(style.get("stroke_color", "#000000"))
    sw = int(style.get("stroke_width", 0))
    ox, oy = pad - bbox[0], pad - bbox[1]
    draw = ImageDraw.Draw(img)

    if style.get("rgb_split"):
        # Glitch: red/blue channels offset, green centered.
        s = int(style["rgb_split"])
        draw.text((ox - s, oy), text, font=font, fill=(255, 0, 80, 255))
        draw.text((ox + s, oy), text, font=font, fill=(0, 200, 255, 255))
        draw.text((ox, oy), text, font=font, fill=color)
    elif style.get("glow"):
        gc = hex2rgba(style.get("glow_color", style.get("color", "#ffffff")))
        ga = float(style.get("glow_alpha", 0.7))
        layers = int(style.get("glow_layers", 5))
        for i in range(layers, 0, -1):
            g = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(g).text(
                (ox, oy), text, font=font, fill=(gc[0], gc[1], gc[2], int(255 * ga))
            )
            img = Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(i * 1.6)))
        draw.text((ox, oy), text, font=font, fill=color, stroke_width=sw, stroke_fill=stroke_c)
    else:
        draw.text((ox, oy), text, font=font, fill=color, stroke_width=sw, stroke_fill=stroke_c)

    if style.get("flip"):
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
    if style.get("skew"):
        # Gentle horizontal shear, like text on a wall in perspective.
        img = img.transform(
            img.size, Image.AFFINE, (1, float(style["skew"]), 0, 0, 1, 0), resample=Image.BICUBIC
        )
    return img


# --------------------------------------------------------------------------- #
# Placement: where in the frame does this recipe live?
# --------------------------------------------------------------------------- #
# Vertical anchor (fraction of frame height) for each recipe. Keeps words clear
# of the letterbox bars and inside comfortable reading zones.
RECIPE_ANCHOR = {
    "sky": 0.12,
    "wall": 0.70,
    "neon": 0.46,
    "float": 0.42,
    "reflection": 0.74,
    "glitch": 0.48,
}


def choose_position(recipe, h, bar_ratio):
    anchor = RECIPE_ANCHOR.get(recipe, 0.5)
    # Nudge up slightly so the bottom letterbox bar never eats the text.
    anchor = min(anchor, 1.0 - bar_ratio - 0.06)
    return ("center", int(h * anchor))


# --------------------------------------------------------------------------- #
# Main compose step
# --------------------------------------------------------------------------- #
def render_lyrics(base_clip, segments, style_cfg, font_path=None):
    w, h = base_clip.size
    recipes = style_cfg.get("recipes", list(RECIPE_ANCHOR.keys()))
    bar = float(style_cfg.get("letterbox", 0.0))
    # Config stores the font size as a fraction of frame height (0.058 -> ~63px @1080p).
    fsr = style_cfg.get("font_size_ratio")
    font_px = int(round(float(fsr) * h)) if fsr else None

    layers = [base_clip]
    for i, seg in enumerate(segments):
        recipe = recipes[i % len(recipes)]
        st = dict(style_cfg.get("styles", {}).get(recipe, {}))
        pil_img = make_text_image(seg["text"], w, h, st, font_path, font_px)
        dur = max(0.1, float(seg["end"]) - float(seg["start"]))
        ic = ImageClip(np.array(pil_img), transparent=True)
        ic = ic.set_start(float(seg["start"])).set_duration(dur)
        ic = ic.set_position(choose_position(recipe, h, bar))
        fin = min(0.25, dur * 0.3)
        fout = min(0.30, dur * 0.3)
        ic = ic.fx(vfx.fadein, fin).fx(vfx.fadeout, fout)
        layers.append(ic)
    return CompositeVideoClip(layers, size=(w, h))


def main():
    ap = argparse.ArgumentParser(description="Place lyrics into the video.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--lyrics", required=True, help="timed .json segments")
    ap.add_argument("--style", required=True, help="style .json")
    ap.add_argument("--font", help="optional .ttf/.otf path")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.style, encoding="utf-8") as f:
        style_cfg = json.load(f)
    with open(args.lyrics, encoding="utf-8") as f:
        segments = json.load(f)

    from moviepy.editor import VideoFileClip

    with VideoFileClip(args.video) as vid:
        out = render_lyrics(vid, segments, style_cfg, args.font)
        out.write_videofile(args.out, audio=False, preset="medium")

    print(f"[place] wrote staged clip -> {args.out}")


if __name__ == "__main__":
    main()
