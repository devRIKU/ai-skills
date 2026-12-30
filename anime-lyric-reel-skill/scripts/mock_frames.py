#!/usr/bin/env python3
"""
mock_frames.py — instant placeholder frames so the *edit* can be finished before
a single image model is called.

Each frame is a drawn "animatic card": the shot's palette, a simple glyph for the
device (two-shot, macro eye, torn collage, ringed planet, bazaar strips, sticker),
the shot id and the lyric. It is deliberately not beautiful — it exists to answer
"does the timing work?", in seconds, with no API calls and no GPU.

    python mock_frames.py --plan build/plan.json --out build/frames
    python mock_frames.py --plan build/plan.json --out build/frames --only shot_004

Rendered at half resolution by default (540×960 on a 1080×1920 plan), which keeps
a 40-shot rehearsal under a couple of seconds.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common

PALETTES = {
    "warm": {"deep": "#3b1608", "mid": "#8d5433", "paper": "#f1c192", "accent": "#f5cd72"},
    "deep": {"deep": "#2a0d08", "mid": "#7a3524", "paper": "#e8b48c", "accent": "#e2a24e"},
    "day":  {"deep": "#4a3524", "mid": "#b98a52", "paper": "#f6dcae", "accent": "#f7e6a8"},
    "night": {"deep": "#07060f", "mid": "#241a2a", "paper": "#d6c070", "accent": "#f0d98c"},
}


# ---------------------------------------------------------------------------
# image helpers
# ---------------------------------------------------------------------------

def _lerp_color(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def base_canvas(w: int, h: int, pal: dict, seed: int):
    from PIL import Image
    import numpy as np

    top = common.hex_to_rgb(pal["deep"])
    bottom = common.hex_to_rgb(pal["mid"])
    ramp = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        rgb[..., c] = top[c] + (bottom[c] - top[c]) * ramp

    # warm lamp glow, upper-left
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    glow = np.exp(-(((xx - w * 0.22) ** 2) / (2 * (w * 0.45) ** 2) +
                    ((yy - h * 0.2) ** 2) / (2 * (h * 0.3) ** 2)))
    glow = (glow * 0.55)[..., None]
    lamp = np.array(common.hex_to_rgb(pal["paper"]), dtype=np.float32)
    rgb = rgb * (1 - glow) + lamp * glow

    # vignette
    cx, cy = w / 2, h / 2
    r = np.sqrt(((xx - cx) / (w * 0.75)) ** 2 + ((yy - cy) / (h * 0.75)) ** 2)
    vig = np.clip(1.0 - 0.55 * np.clip(r - 0.35, 0, None) ** 1.3, 0.25, 1.0)[..., None]
    rgb *= vig

    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 7.0, (h, w, 1)).astype(np.float32)
    rgb = np.clip(rgb + grain, 0, 255).astype("uint8")
    return Image.fromarray(rgb, "RGB")


def draw_glyph(img, device: str, motif: str, pal: dict, seed: int):
    """A cheap pictogram of the shot's device, drawn in paper-cut shapes."""
    from PIL import Image, ImageDraw

    w, h = img.size
    layer = img.convert("RGBA")
    d = ImageDraw.Draw(layer, "RGBA")
    paper = common.hex_to_rgb(pal["paper"]) + (215,)
    accent = common.hex_to_rgb(pal["accent"]) + (230,)
    deep = common.hex_to_rgb(pal["deep"]) + (255,)
    silhouette = tuple(list(common.hex_to_rgb(pal["deep"])) + [235])
    rnd = random.Random(seed)

    def figure(cx, cy, scale, col):
        # head + shoulders silhouette
        hr = 46 * scale
        d.ellipse([cx - hr, cy - hr * 2.35, cx + hr, cy - hr * 0.45], fill=col)
        d.ellipse([cx - hr * 2.5, cy - hr * 0.7, cx + hr * 2.5, cy + hr * 2.4], fill=col)
        d.rectangle([cx - hr * 2.5, cy + hr * 0.6, cx + hr * 2.5, cy + hr * 2.4], fill=col)

    if device == "dual_portrait":
        figure(w * 0.64, h * 0.62, 1.25, silhouette)
        figure(w * 0.25, h * 0.53, 0.85, tuple(list(silhouette[:3]) + [170]))
        d.ellipse([w * 0.62, h * 0.42, w * 0.66, h * 0.44], fill=accent)   # bindi
    elif device == "macro_detail":
        cx, cy, r = w * 0.5, h * 0.46, min(w, h) * 0.33
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=paper)
        d.ellipse([cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42], fill=deep)
        d.ellipse([cx - r * 0.13, cy - r * 0.44, cx + r * 0.11, cy - r * 0.18], fill=accent)
        d.arc([cx - r * 1.1, cy - r * 1.15, cx + r * 1.1, cy + r * 0.45], 200, 340, fill=deep, width=6)
    elif device == "torn_collage":
        # a photographic plate (torn edges) pasted over the painted scene
        x0, y0, x1, y1 = w * 0.10, h * 0.14, w * 0.90, h * 0.58
        plate = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(plate, "RGBA")
        pts = []
        steps = 14
        for i in range(steps + 1):                       # torn left edge
            pts.append((x0 + rnd.randint(-16, 16), y0 + (y1 - y0) * i / steps))
        for i in range(steps + 1):                       # torn bottom edge
            pts.append((x0 + (x1 - x0) * i / steps, y1 + rnd.randint(-16, 16)))
        for i in range(steps + 1):
            pts.append((x1 + rnd.randint(-16, 16), y1 - (y1 - y0) * i / steps))
        for i in range(steps + 1):
            pts.append((x1 - (x1 - x0) * i / steps, y0 + rnd.randint(-16, 16)))
        pd.polygon(pts, fill=tuple(list(common.hex_to_rgb(pal["paper"])) + [225]))
        # a soft "photographic" subject on the plate: eye + brow
        ecx, ecy = (x0 + x1) / 2, (y0 + y1) / 2
        pd.ellipse([ecx - w * 0.20, ecy - h * 0.075, ecx + w * 0.20, ecy + h * 0.075],
                   fill=tuple(list(common.hex_to_rgb(pal["accent"])) + [235]))
        pd.ellipse([ecx - w * 0.075, ecy - h * 0.062, ecx + w * 0.075, ecy + h * 0.062], fill=deep)
        pd.ellipse([ecx - w * 0.022, ecy - h * 0.022, ecx + w * 0.022, ecy + h * 0.022], fill=paper)
        pd.arc([ecx - w * 0.22, ecy - h * 0.16, ecx + w * 0.22, ecy + h * 0.02], 200, 340, fill=deep, width=5)
        layer = Image.alpha_composite(layer, plate)
        d = ImageDraw.Draw(layer, "RGBA")
        figure(w * 0.74, h * 0.76, 1.0, deep)
    elif device == "cosmic_scale":
        cx, cy, r = w * 0.5, h * 0.38, min(w, h) * 0.26
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(list(accent[:3]) + [210]))
        d.ellipse([cx - r * 0.9, cy - r * 0.95, cx + r * 0.4, cy + r * 0.2],
                  fill=tuple([max(0, c - 45) for c in accent[:3]] + [170]))
        d.ellipse([cx - r * 2.0, cy - r * 0.32, cx + r * 2.0, cy + r * 0.38], outline=paper, width=9)
        for _ in range(70):
            sx, sy = rnd.randint(0, w), rnd.randint(0, int(h * 0.62))
            d.point((sx, sy), fill=paper)
        figure(w * 0.52, h * 0.78, 0.7, silhouette)
    elif device == "bazaar_scene":
        for i in range(7):
            y = h * (0.3 + i * 0.075)
            col = tuple(list(paper[:3]) + [70 + i * 12])
            d.rectangle([0, y, w, y + h * 0.05], fill=col)
        for i in range(11):
            bx = w * (0.05 + i * 0.09)
            d.ellipse([bx, h * 0.24, bx + 26, h * 0.26], fill=accent)
        for i in range(5):
            bx = w * (0.12 + i * 0.18)
            d.ellipse([bx - 34, h * 0.55, bx + 34, h * 0.62], fill=tuple(list(accent[:3]) + [160]))
        figure(w * 0.5, h * 0.7, 1.0, silhouette)
    elif device == "eye_surreal":
        cx, cy = w * 0.5, h * 0.35
        ew, eh = w * 0.44, h * 0.17
        # almond sclera from two arcs
        d.chord([cx - ew, cy - eh, cx + ew, cy + eh], 0, 360, fill=paper)
        d.polygon([(cx - ew, cy), (cx, cy - eh * 0.92), (cx + ew, cy), (cx, cy + eh * 0.92)], fill=paper)
        ir = ew * 0.34
        d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=deep)
        d.ellipse([cx - ir * 0.42, cy - ir * 0.42, cx + ir * 0.42, cy + ir * 0.42], fill=common.hex_to_rgb(pal["accent"]) + (235,))
        d.ellipse([cx - ir * 0.55, cy - ir * 0.62, cx - ir * 0.12, cy - ir * 0.2], fill=(255, 250, 240, 235))
        # lash line + brow
        d.line([(cx - ew, cy), (cx - ew * 0.55, cy - eh * 0.62), (cx, cy - eh * 0.74)],
               fill=deep, width=10, joint="curve")
        d.line([(cx + ew, cy), (cx + ew * 0.55, cy - eh * 0.62), (cx, cy - eh * 0.74)],
               fill=deep, width=10, joint="curve")
        d.line([(cx - ew * 0.8, cy - eh * 1.5), (cx - ew * 0.1, cy - eh * 1.75), (cx + ew * 0.7, cy - eh * 1.35)],
               fill=deep, width=7, joint="curve")
        # tiny falling figure inside the reflection
        fx, fy = cx + ew * 0.18, cy + eh * 2.3
        d.ellipse([fx - 8, fy - 30, fx + 8, fy - 14], fill=deep)
        d.rectangle([fx - 6, fy - 14, fx + 6, fy + 12], fill=deep)
        d.line([(fx - 6, fy - 8), (fx - 26, fy - 26)], fill=deep, width=5)
        d.line([(fx + 6, fy - 8), (fx + 26, fy - 24)], fill=deep, width=5)
        d.line([(fx - 6, fy + 12), (fx - 16, fy + 40)], fill=deep, width=5)
        d.line([(fx + 6, fy + 12), (fx + 16, fy + 38)], fill=deep, width=5)
    elif device == "sticker_pop":
        figure(w * 0.62, h * 0.62, 1.15, silhouette)
        cx, cy = w * 0.28, h * 0.4
        for i in range(12):
            ang = i * math.pi / 6
            px, py = cx + math.cos(ang) * 62, cy + math.sin(ang) * 62
            d.ellipse([px - 30, py - 30, px + 30, py + 30], fill=accent)
        d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=deep)
    else:  # poster_tableau
        cx, cy, r = w * 0.5, h * 0.34, min(w, h) * 0.2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(list(accent[:3]) + [200]))
        figure(w * 0.5, h * 0.72, 1.0, silhouette)
        d.line([(w * 0.08, h * 0.83), (w * 0.92, h * 0.83)], fill=tuple(list(paper[:3]) + [120]), width=3)

    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def render_shot(shot: dict, w: int, h: int, letterbox: float, index: int, mock_label: str):
    from PIL import Image, ImageDraw, ImageFont

    pal = PALETTES.get(shot.get("palette", "warm"), PALETTES["warm"])
    img = base_canvas(w, h, pal, seed=1000 + index)
    img = draw_glyph(img, shot.get("device", "poster_tableau"), shot.get("motif", "love"), pal, seed=index)

    d = ImageDraw.Draw(img, "RGBA")
    serif = common.find_font("serif")
    sans = common.find_font("sans")
    sans_bold = common.find_font("sans_bold") or sans

    # letterbox bars
    bar = int(h * letterbox)
    d.rectangle([0, 0, w, bar], fill=(0, 0, 0, 255))
    d.rectangle([0, h - bar, w, h], fill=(0, 0, 0, 255))

    margin = int(w * 0.06)
    if sans_bold:
        f_id = ImageFont.truetype(sans_bold, int(h * 0.017))
        f_lab = ImageFont.truetype(sans, int(h * 0.014))
        f_lyr = ImageFont.truetype(serif or sans, int(h * 0.026))
        d.text((margin, bar + int(h * 0.018)), f"{shot['id']}  ·  {shot.get('device','')}  ·  {shot.get('motif','')}",
               font=f_id, fill=(246, 234, 216, 150))
        d.text((margin, h - bar - int(h * 0.05)), f"{mock_label}  ·  {shot['duration']:.2f}s",
               font=f_lab, fill=(245, 205, 114, 190))

        # To burn in a subtitle over the artwork for headphone checks.
        lyric = (shot.get("subtitle") or "").strip()
        if lyric:
            try:
                box = d.textbbox((0, 0), lyric, font=f_lyr)
                tw = box[2] - box[0]
            except Exception:
                tw = len(lyric) * 12
            if tw > w - 2 * margin:
                f_lyr = ImageFont.truetype(serif or sans, int(h * 0.020))
                box = d.textbbox((0, 0), lyric, font=f_lyr)
                tw = box[2] - box[0]
            d.text(((w - tw) / 2, h - bar - int(h * 0.1)), lyric, font=f_lyr,
                   fill=(246, 234, 216, 235))
    else:  # no truetype available — still produce a usable card
        d.text((margin, bar + 10), f"{shot['id']} {shot.get('device','')}", fill=(246, 234, 216, 180))

    return img


def render_plan(plan_obj: dict, out_dir: str, scale: float = 0.5, only: str | None = None,
                label: str = "MOCK", force: bool = False) -> list[str]:
    common.ensure_dir(out_dir)
    fmt = plan_obj.get("format", {})
    w = int(fmt.get("width", 1080) * scale) // 2 * 2
    h = int(fmt.get("height", 1920) * scale) // 2 * 2
    letterbox = float(fmt.get("letterbox", 0.055))

    written = []
    for i, shot in enumerate(plan_obj["shots"]):
        if only and shot["id"] != only:
            continue
        path = os.path.join(out_dir, os.path.basename(shot["image"]))
        if os.path.exists(path) and not force:
            continue
        img = render_shot(shot, w, h, letterbox, i, label)
        img.save(path, optimize=True)
        written.append(path)
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description="Draw placeholder frames for a reel plan.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True, help="frames directory")
    ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--only", help="render a single shot id, e.g. shot_004")
    ap.add_argument("--force", action="store_true", help="overwrite existing frames")
    args = ap.parse_args()

    plan_obj = common.load_json(args.plan)
    written = render_plan(plan_obj, args.out, args.scale, args.only, force=args.force)
    common.info("mock", f"{len(written)} frame(s) -> {args.out}")


if __name__ == "__main__":
    main()
