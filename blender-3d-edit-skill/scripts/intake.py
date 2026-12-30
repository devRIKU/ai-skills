#!/usr/bin/env python3
"""
intake.py — ask what the user wants BEFORE building, and turn the answers
into a brief.json plus the exact make_reel command.

    python scripts/intake.py                 # interactive questions
    python scripts/intake.py --non-interactive --style dreamscape \
        --audio song.mp3 --lyrics lyrics.txt --aspect 16:9 --lite

The agent should ask the same questions in chat (its clarify tool) and pass
the answers to make_reel directly; this script is the terminal version and a
record of what was asked.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

STYLES = {
    "1": ("typography", "3D kinetic type on a dark studio backdrop (9:16)"),
    "2": ("blockworld", "voxel world + sweeping camera, Minecraft-style (9:16)"),
    "3": ("blockworld_winter", "blockworld in snow: snowman, falling snow (9:16)"),
    "4": ("dreamscape", "pastel storybook 3D world, gold serif type (16:9)"),
    "5": ("mcgameplay", "Minecraft first-person snow scene + HUD + pixel lyrics (16:9)"),
}
ASPECTS = {"1": "9:16", "2": "16:9"}
SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080)}


def ask(prompt: str, default: str) -> str:
    try:
        ans = input("%s [%s]: " % (prompt, default)).strip()
    except EOFError:
        return default
    return ans or default


def main() -> None:
    ap = argparse.ArgumentParser(description="Ask the intake questions and write brief.json")
    ap.add_argument("--out", default="brief.json")
    ap.add_argument("--non-interactive", action="store_true")
    ap.add_argument("--style", default="", help="typography|blockworld|blockworld_winter|dreamscape|mcgameplay")
    ap.add_argument("--audio", default="", help="path to the song")
    ap.add_argument("--lyrics", default="", help="path to the lyric .txt")
    ap.add_argument("--aspect", default="", help="9:16 or 16:9")
    ap.add_argument("--lite", action="store_true", help="small-VM profile")
    args = ap.parse_args()

    if args.non_interactive:
        style = args.style or "typography"
        audio = args.audio or "assets/sample_audio.wav"
        lyrics = args.lyrics or "examples/lyrics.txt"
        aspect = args.aspect or ("16:9" if style in ("dreamscape", "mcgameplay") else "9:16")
        lite = args.lite
    else:
        print("Which look?")
        for k, (name, desc) in STYLES.items():
            print("  %s) %-16s %s" % (k, name, desc))
        style = STYLES[ask("Number", "1")][0]
        aspect = ASPECTS.get(ask("Aspect: 1) 9:16 Reels  2) 16:9 YouTube", "1"), "9:16")
        audio = ask("Song file path", "assets/sample_audio.wav")
        lyrics = ask("Lyric file path (.txt, one line per phrase)", "examples/lyrics.txt")
        lite = ask("Small VM / slow machine? (y/n)", "n").lower().startswith("y")

    config = ""
    if style == "blockworld_winter":
        config = "config/minecraft_winter_preset.json"
        style = "blockworld"
    w, h = SIZES[aspect]

    brief = {
        "style": style,
        "config": config,
        "aspect": aspect,
        "width": w,
        "height": h,
        "audio": audio,
        "lyrics": lyrics,
        "lite": bool(lite),
    }
    with open(args.out, "w") as fh:
        json.dump(brief, fh, indent=1)

    cmd = ["python scripts/make_reel.py", "--audio", audio, "--lyrics", lyrics,
           "--style", style, "--out", "reel.mp4"]
    if config:
        cmd += ["--config", config]
    if lite:
        cmd += ["--lite"]
    if style == "typography" and lite:
        cmd += ["--no-blender"]

    print("\nbrief -> %s" % args.out)
    print("run this:\n  " + " ".join(cmd))


if __name__ == "__main__":
    main()
