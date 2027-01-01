#!/usr/bin/env python3
"""Offline layered-motion demo. Requires Pillow, ffmpeg/libx264 and ffprobe.

Only the explicitly supplied font is loaded; no assets are downloaded. Output
is silent. Technical checks cannot establish visual or listening approval.
SPDX-License-Identifier: MIT
"""
import argparse
from decimal import Decimal, ROUND_CEILING
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont


def fit_text(text, font_path, box, minimum, maximum):
    """Fit visible ink in both axes; never silently shrink below minimum."""
    width, height = box[2] - box[0], box[3] - box[1]

    def fits(size):
        font = ImageFont.truetype(str(font_path), size)
        bounds = font.getbbox(text)
        return font, bounds, bounds[2] - bounds[0] <= width and bounds[3] - bounds[1] <= height

    if not fits(minimum)[2]:
        raise ValueError(f"Text does not fit minimum size: {text!r}; enlarge the box or reflow")
    low, high = minimum, maximum
    while low < high:
        middle = (low + high + 1) // 2
        if fits(middle)[2]:
            low = middle
        else:
            high = middle - 1
    font, bounds, _ = fits(low)
    return font, bounds


def text_layer(size, font_path, text, box, color, maximum):
    layer = Image.new("RGBA", size)
    font, bounds = fit_text(text, font_path, box, max(8, maximum // 3), maximum)
    x = box[0] + (box[2] - box[0] - (bounds[2] - bounds[0])) / 2 - bounds[0]
    y = box[1] + (box[3] - box[1] - (bounds[3] - bounds[1])) / 2 - bounds[1]
    ImageDraw.Draw(layer).text((x, y), text, font=font, fill=color)
    return layer


def build_layers(width, height, font):
    size = (width, height)
    scale = min(width / 1080, height / 1920)

    def box(x0, y0, x1, y1):
        return tuple(math.floor(v * extent) for v, extent in
                     zip((x0, y0, x1, y1), (width, height, width, height)))

    def text(value, bounds, color, maximum):
        return text_layer(size, font, value, box(*bounds), color, max(12, int(maximum * scale)))

    background = Image.new("RGBA", size, "#101829")
    draw = ImageDraw.Draw(background)
    draw.ellipse(box(.68, -.12, 1.25, .24), fill="#18283d")
    draw.line((int(.08 * width), int(.075 * height), int(.92 * width), int(.075 * height)),
              fill="#47647c", width=max(1, int(3 * scale)))
    title = text("MAKE IT", (.08, .13, .92, .22), "#f7f8fb", 155)
    title.alpha_composite(text("MOVE", (.08, .23, .92, .33), "#77e0c0", 185))
    panel = Image.new("RGBA", size)
    ImageDraw.Draw(panel).rounded_rectangle(box(.08, .40, .92, .72),
                                            radius=max(4, int(32 * scale)), fill="#22354b")
    panel.alpha_composite(text("ONE CLEAR IDEA", (.13, .44, .87, .50), "#f7f8fb", 63))
    panel.alpha_composite(text("Build. Reveal. Hold.", (.13, .62, .87, .68), "#c3d5e5", 45))
    accent = Image.new("RGBA", size)
    ad = ImageDraw.Draw(accent)
    # A semantic directional cue, not a fabricated progress statistic.
    ad.line((int(.25 * width), int(.56 * height), int(.73 * width), int(.56 * height)),
            fill="#77e0c0", width=max(2, int(12 * scale)))
    ad.polygon([(int(.73 * width), int(.56 * height)),
                (int(.66 * width), int(.535 * height)),
                (int(.66 * width), int(.585 * height))], fill="#77e0c0")
    caption = Image.new("RGBA", size)
    ImageDraw.Draw(caption).rounded_rectangle(box(.08, .80, .92, .91),
                                              radius=max(3, int(20 * scale)), fill="#0a101c")
    caption.alpha_composite(text("Readable words. Purposeful motion.",
                                (.12, .825, .88, .885), "#f7f8fb", 43))
    return background, title, panel, accent, caption


def ease(progress, start, end):
    value = max(0.0, min(1.0, (progress - start) / (end - start)))
    return 1 - (1 - value) ** 3


def frame_at(index, count, layers):
    """Pure absolute-frame choreography, with a still final hold."""
    background, title, panel, accent, caption = layers
    frame = background.copy()
    width, height = frame.size
    progress = index / max(1, count - 1)
    for layer, amount, dx, dy in [
        (title, ease(progress, 0, .22), 0, .045 * height),
        (panel, ease(progress, .12, .40), -.12 * width, 0),
        (accent, ease(progress, .38, .58), -.08 * width, 0),
    ]:
        moving = layer.copy()
        moving.putalpha(layer.getchannel("A").point(lambda alpha: round(alpha * amount)))
        frame.alpha_composite(moving, (round(dx * (1 - amount)), round(dy * (1 - amount))))
    # The caption lane stays fixed and readable from the first frame.
    frame.alpha_composite(caption)
    return frame.convert("RGB")


def verify_video(path, width, height, fps, count):
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ], text=True))
    streams = probe["streams"]
    if len(streams) != 1 or streams[0]["codec_type"] != "video":
        raise RuntimeError("Expected exactly one silent video stream")
    video = streams[0]
    if (video["width"], video["height"], video["pix_fmt"], int(video["nb_read_frames"])) != (
            width, height, "yuv420p", count):
        raise RuntimeError("Encoded geometry, pixel format or frame count mismatch")
    numerator, denominator = map(int, video["avg_frame_rate"].split("/"))
    if numerator != fps * denominator:
        raise RuntimeError("Encoded frame rate mismatch")
    duration = float(probe["format"]["duration"])
    if abs(duration - count / fps) > max(.002, 1 / fps):
        raise RuntimeError("Encoded duration mismatch")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                    "-f", "null", "-"], check=True, capture_output=True)
    return {"width": width, "height": height, "fps": fps, "frames": count,
            "duration_seconds": duration, "codec": video["codec_name"],
            "pixel_format": video["pix_fmt"], "audio_streams": 0,
            "full_decode": "passed", "visual_review": "not_performed",
            "listening_review": "not_applicable_silent"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New .mp4 path (no overwrite)")
    parser.add_argument("--font", type=Path, required=True, help="User-supplied TTF/OTF font")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--seconds", type=float, default=3.0)
    args = parser.parse_args()
    if any(v < 320 or v > 7680 or v % 2 for v in (args.width, args.height)):
        parser.error("width and height must be even integers from 320 to 7680")
    if not 1 <= args.fps <= 120:
        parser.error("fps must be an integer from 1 to 120")
    if not math.isfinite(args.seconds) or not 0 < args.seconds <= 600:
        parser.error("seconds must be finite and in (0, 600]")
    if not args.font.is_file():
        parser.error("font must be an existing user-supplied file")
    if args.output.suffix.lower() != ".mp4" or args.output.exists():
        parser.error("output must be a new .mp4 path; existing files are not overwritten")
    for executable in ("ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            parser.error(f"Required executable not found: {executable}")
    count = int((Decimal(str(args.seconds)) * args.fps).to_integral_value(rounding=ROUND_CEILING))
    layers = build_layers(args.width, args.height, args.font)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Render and verify privately before promoting the output; all temps are local.
    with tempfile.TemporaryDirectory(prefix=".render-", dir=args.output.parent) as folder:
        candidate = Path(folder) / "candidate.mp4"
        command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-f", "rawvideo",
                   "-pix_fmt", "rgb24", "-s:v", f"{args.width}x{args.height}", "-r", str(args.fps),
                   "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "fast",
                   "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(candidate)]
        with tempfile.TemporaryFile(dir=folder) as errors:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
            try:
                for index in range(count):
                    process.stdin.write(frame_at(index, count, layers).tobytes())
                process.stdin.close()
                if process.wait() != 0:
                    errors.seek(0)
                    raise RuntimeError(errors.read().decode(errors="replace"))
            except BaseException:
                if process.poll() is None:
                    process.kill()
                process.wait()
                raise
        report = verify_video(candidate, args.width, args.height, args.fps, count)
        # Exclusive creation also protects against an output appearing during render.
        try:
            with args.output.open("xb") as destination:
                try:
                    with candidate.open("rb") as source:
                        shutil.copyfileobj(source, destination)
                except BaseException:
                    destination.close()
                    args.output.unlink(missing_ok=True)
                    raise
        except FileExistsError as error:
            raise RuntimeError("Output appeared during rendering; refusing overwrite") from error
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Render failed: {error}", file=sys.stderr)
        sys.exit(1)
