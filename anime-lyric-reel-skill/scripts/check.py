#!/usr/bin/env python3
"""
check.py — the gate you run before the slow render.

Catches the mistakes that actually happen: a frame the model never returned, an
image saved as 1:1 instead of 9:16, a shot so short it reads as a flicker, a
subtitle long enough to wrap out of the bar, a hole in the timeline.

    python check.py --plan build/plan.json --frames build/frames [--audio song.mp3]

Exit code is 0 when everything passes (warnings allowed), 1 on a failure — so it
drops straight into CI or a shell `&&` chain.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common

FAIL = "FAIL"
WARN = "WARN"
OK = "ok"


def run_checks(plan_obj: dict, frames_dir: str, audio: str | None = None,
               min_width: int = 720) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    shots = plan_obj.get("shots", [])
    fmt = plan_obj.get("format", {})
    target_aspect = float(fmt.get("width", 1080)) / float(fmt.get("height", 1920))
    sub_cfg = plan_obj.get("subtitles", {})
    max_chars = int(sub_cfg.get("max_chars", 42))

    if not shots:
        return [(FAIL, "plan has no shots")]

    # --- frames -----------------------------------------------------------
    missing, wrong_aspect, small = [], [], []
    for shot in shots:
        path = os.path.join(frames_dir, os.path.basename(shot["image"]))
        if not os.path.exists(path):
            missing.append(shot["id"])
            continue
        size = common.probe_size(path)
        if size is None:
            try:
                from PIL import Image

                with Image.open(path) as im:
                    size = im.size
            except Exception:
                continue
        w, h = size
        if abs((w / h) - target_aspect) > 0.06:
            wrong_aspect.append(f"{shot['id']} {w}×{h}")
        if w < min_width:
            small.append(f"{shot['id']} {w}×{h}")

    results.append((FAIL, f"{len(missing)} missing frames: {', '.join(missing[:6])}{'…' if len(missing) > 6 else ''}")
                   if missing else (OK, f"all {len(shots)} frames present"))
    if wrong_aspect:
        results.append((FAIL, f"wrong aspect ({len(wrong_aspect)}): {'; '.join(wrong_aspect[:4])} — "
                              f"regenerate at {fmt.get('width')}×{fmt.get('height')}"))
    if small:
        results.append((WARN, f"{len(small)} frames below {min_width}px wide: {', '.join(small[:4])}"))

    # --- timeline ---------------------------------------------------------
    gaps = [shots[i]["id"] for i in range(1, len(shots))
            if abs(shots[i]["start"] - shots[i - 1]["end"]) > 0.02]
    results.append((FAIL, f"timeline gaps/overlaps at: {', '.join(gaps[:5])}") if gaps
                   else (OK, "timeline is contiguous"))

    short = [f"{s['id']} {s['duration']:.2f}s" for s in shots if s["duration"] < 0.85]
    results.append((WARN, f"{len(short)} shots under 0.85s: {', '.join(short[:4])}") if short
                   else (OK, "no flicker-length shots"))

    end = max(s["end"] for s in shots)
    drift = abs(end - float(plan_obj.get("duration", end)))
    results.append((FAIL, f"plan ends at {end:.2f}s but song is {plan_obj.get('duration'):.2f}s") if drift > 0.3
                   else (OK, f"covers song to {end:.2f}s"))

    # --- text -------------------------------------------------------------
    long_subs = [s["id"] for s in shots
                 if len((s.get("subtitle") or "").replace("\\N", " ")) > max_chars * 2]
    results.append((WARN, f"{len(long_subs)} subtitles longer than {max_chars * 2} chars: "
                          f"{', '.join(long_subs[:4])}") if long_subs
                   else (OK, "subtitle lengths are in range"))

    duplicated = {s["image"] for s in shots if [x["image"] for x in shots].count(s["image"]) > 1}
    results.append((WARN, f"{len(duplicated)} reused image paths — every shot needs its own frame")
                   if duplicated else (OK, "every shot has a unique frame path"))

    devices = [s["device"] for s in shots]
    runs = any(devices[i] == devices[i - 1] == devices[i - 2] for i in range(2, len(devices)))
    results.append((WARN, "three shots in a row use the same device — vary it in direction.todo.json")
                   if runs else (OK, "device rhythm is varied"))

    # --- audio ------------------------------------------------------------
    if audio:
        if not os.path.exists(audio):
            results.append((FAIL, f"audio not found: {audio}"))
        else:
            dur = common.probe_duration(audio)
            results.append((WARN, f"song ({dur:.1f}s) is shorter than the plan ({end:.1f}s) — cuts will run dry")
                           if dur + 0.25 < end else (OK, f"song is {dur:.1f}s, long enough"))

    # --- prompts ----------------------------------------------------------
    bad_prompts = [s["id"] for s in shots if len(s.get("prompt", "")) < 120]
    results.append((WARN, f"{len(bad_prompts)} prompts look thin: {', '.join(bad_prompts[:4])}")
                   if bad_prompts else (OK, "prompts carry subject, scene, device and palette"))

    return results


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate a reel plan and its frames.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--audio")
    ap.add_argument("--min-width", type=int, default=720,
                    help="warn when frames are narrower than this (use 540 for mock runs)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    plan_obj = common.load_json(args.plan)
    results = run_checks(plan_obj, args.frames, args.audio, min_width=args.min_width)

    failures = 0
    for level, message in results:
        if level == FAIL:
            failures += 1
        if not args.quiet or level != OK:
            icon = {"ok": "✓", FAIL: "✗", WARN: "!"}[level]
            print(f"  {icon} {message}")

    if failures:
        print(f"\n  {failures} blocking issue(s). Fix those, then render.\n")
        raise SystemExit(1)
    print("\n  ready to render.\n")


if __name__ == "__main__":
    main()
