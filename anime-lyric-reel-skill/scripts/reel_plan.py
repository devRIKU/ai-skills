#!/usr/bin/env python3
"""
reel_plan.py — the creative director. Lyrics + song + style -> a shot list.

For every cue it decides:

  • when it lives        (beat-snapped, energy-aware timing)
  • what it looks like   (device: portrait / macro / collage / cosmic / bazaar …)
  • what the frame holds (motif matched from the lyric's own words)
  • how it moves         (push, pull, drift, sway, snap-zoom)
  • the exact image prompt for your image model

Outputs, in one pass:

  build/plan.json           the whole edit as data (the single source of truth)
  build/prompts.jsonl       one line per shot: {id, image, prompt, negative_prompt}
  build/prompts.md          a human/agent-readable storyboard with the prompts
  build/direction.todo.json optional per-shot art-direction overrides to fill in
  build/plan_storyboard.png (via storyboard.py, not here)

Usage
-----
    python reel_plan.py --lyrics song.lrc --audio song.mp3 \
        --style ../config/style.default.json --cast ../config/cast.default.json \
        --out build

Then let the model generate `build/frames/shot_001.png` … and render:

    python render.py --build build --audio song.mp3 --out reel.mp4
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import beatgrid
import common
import lyrics as lyric_lib

# ---------------------------------------------------------------------------
# how each motif is staged, and which gestures/objects sell it
# ---------------------------------------------------------------------------

STAGES: dict[str, list[str]] = {
    "eyes": [
        "a dim room with deep red damask wallpaper and a single brass lamp",
        "a mirrored dressing table crowded with kumkum boxes and glass bangles",
        "a doorway at dusk, warm light spilling across the floor",
    ],
    "flowers": [
        "a fruit-and-flower market at golden hour, crates stacked under bare bulbs",
        "a courtyard strung with marigold garlands, petals on wet stone",
        "a windowsill of half-open buds with dust in the light",
    ],
    "sky": [
        "deep space with a banded ringed planet hanging close",
        "a rooftop at night, water tank silhouetted against a dense star field",
        "a twilight sky bleeding from umber to indigo over flat rooftops",
    ],
    "rain": [
        "a monsoon street, rain lit warm from one side, lanterns smeared below",
        "a window with running droplets and a blurred amber city beyond",
        "a wet terrace with a charpai, rain ticking on tin",
    ],
    "healing": [
        "a wooden table with an open book, a brass bowl and crushed green leaves",
        "an old apothecary shelf of amber bottles catching lamplight",
        "a pair of hands on a folded shawl, late afternoon light",
    ],
    "bazaar": [
        "a narrow lane of hand-painted shop signs stacked above fruit stalls",
        "a spice counter with open sacks and a hanging scale",
        "a bangle seller's cart glittering with glass circles",
    ],
    "dream": [
        "shallow water at dusk, ripples bending every reflection",
        "a threshold between rooms, one bright, one in shadow",
        "a torn photographic plate dissolving into painted texture",
    ],
    "journey": [
        "an empty road vanishing into amber dust haze",
        "a railway platform at first light, steam and long shadows",
        "a paper boat on a dark canal reflecting shop lights",
    ],
    "love": [
        "a verandah in monsoon light, two chairs, one shawl between them",
        "a low wooden bench under a bare bulb, evening settling",
        "a doorway with a marigold curtain stirring in the draft",
    ],
    "music": [
        "a music room with a harmonium and a tanpura leaning on the wall",
        "a courtyard where a dhol player sits in silhouette",
        "an empty stage with one microphone and a pool of warm light",
    ],
}

GESTURES: dict[str, list[str]] = {
    "eyes": ["looking just past the viewer, lashes catching light", "half-lidded gaze toward the lamp", "eyes wide, reflecting a small bright shape"],
    "flowers": ["holding a flower up to her face", "tucking a bloom behind her ear", "reaching into a crate of blossoms"],
    "sky": ["standing with her back to us, hair lifting", "looking up, chin raised", "outline sharp against the glow"],
    "rain": ["palm out to catch rain", "hair damp, shawl slipping", "standing under the eaves, watching the street"],
    "healing": ["palms open, one leaf resting in the middle", "fingertips pressed together", "wrapping a hand gently"],
    "bazaar": ["walking through the lane, glancing sideways", "leaning on a counter, mid-laugh", "buying flowers, coins in hand"],
    "dream": ["seen through glass, softly out of focus", "standing at the water's edge", "reflected in a mirror, slightly wrong"],
    "journey": ["walking away, looking back once", "sitting on a suitcase, waiting", "silhouette on the horizon"],
    "love": ["two figures almost touching at the fingertips", "sharing one shawl", "forehead resting on a shoulder"],
    "music": ["listening with eyes closed", "hand hovering over the harmonium keys", "singing softly, chin lifted"],
}

COMPOSITIONS: dict[str, str] = {
    "dual_portrait": "two-shot composition: the beloved large in the right foreground looking slightly off-frame, the lover softer and further back at left, both fully drawn and lit by the same source",
    "macro_detail": "extreme close-up filling the frame, shallow depth of field, skin, metal and cloth texture doing the work",
    "poster_tableau": "wide symmetrical tableau, the figure placed small inside a large graphic environment, generous negative space",
    "torn_collage": "mixed-media collage: a photographic plate with visibly torn paper edges layered over the painted scene, fibres and a thin shadow at the seam",
    "cosmic_scale": "surreal scale — an enormous celestial body fills the sky while the figure stays tiny at the bottom of frame",
    "bazaar_scene": "layered street scene, hand-painted signage and stacked goods framing the subject at centre",
    "eye_surreal": "a single enormous kohl-lined eye taking the upper two-thirds of the frame, a tiny figure falling or standing inside its reflection",
    "sticker_pop": "one oversized flat sticker-like icon with a crisp paper border hovering beside the figure, everything else painterly",
}

PALETTES: dict[str, dict[str, str]] = {
    "warm": {"words": "warm sepia, burnt sienna, maroon, amber lamplight, cream highlights", "grade": "warm"},
    "deep": {"words": "deep oxblood and umber shadows, gold rim light, ember highlights", "grade": "warm"},
    "night": {"words": "near-black indigo, cool starlight, one warm gold accent", "grade": "cool"},
    "day": {"words": "dusty gold, pale sky, faded rose and deep green", "grade": "warm"},
}


# ---------------------------------------------------------------------------
# matching the lyric to the picture
# ---------------------------------------------------------------------------

def match_motif(text: str, cast_cfg: dict) -> tuple[str, str]:
    """Return (motif_id, matched_word) for a lyric fragment."""
    words = re.findall(r"[a-zA-Z']+", text.lower())
    best: tuple[int, str, str] = (0, cast_cfg.get("default_motif", "love"), "")
    for motif_id, spec in cast_cfg.get("motifs", {}).items():
        hits = [w for w in words if w in {k.lower() for k in spec.get("words", [])}]
        # also allow stems: "naina" ~ "nain", "phoolon" ~ "phool"
        for w in words:
            if any(w.startswith(k.lower()) and len(k) > 3 for k in spec.get("words", [])):
                hits.append(w)
        if len(hits) > best[0]:
            best = (len(hits), motif_id, hits[0])
    return best[1], best[2]


def pick_device(motif_id: str, energy: float, index: int, prev: str | None,
                style: dict, cast_cfg: dict, rng: random.Random) -> str:
    """Choose the visual device for a shot, avoiding repeats and matching energy."""
    rules = style.get("device_rules", {})
    calm = rules.get("calm_devices") or ["macro_detail", "poster_tableau"]
    loud = rules.get("loud_devices") or ["sticker_pop", "eye_surreal"]
    motif_devices = cast_cfg.get("motifs", {}).get(motif_id, {}).get("devices") or []

    pool = list(dict.fromkeys((motif_devices if rules.get("use_keyword_hint", True) else []) +
                              (loud if energy > 0.5 else calm)))
    pool = [d for d in pool if d != prev] or pool
    if not pool:
        pool = style.get("devices") or ["poster_tableau"]

    # Deterministic round-robin keeps the rhythm of devices readable, with a
    # small seeded nudge so two shots of the same motif do not look cloned.
    choice = pool[(index + rng.randrange(len(pool))) % len(pool)]
    if choice == prev and len(pool) > 1:
        choice = pool[(pool.index(choice) + 1) % len(pool)]
    return choice


def pick_motion(device: str, energy: float, index: int, style: dict) -> dict:
    """Movement that suits the device and the loudness of the moment."""
    motion_cfg = style.get("motion", {})
    zoom_max = float(motion_cfg.get("zoom_max", 1.1))
    drift = motion_cfg.get("drift_px", [4, 14])
    handheld = float(motion_cfg.get("handheld", 0.3))

    if device in ("cosmic_scale", "poster_tableau"):
        cycle = ["pull_out", "drift_left", "push_in", "tilt_up"]
    elif device in ("macro_detail", "eye_surreal"):
        cycle = ["push_in", "sway", "snap_zoom", "pull_out"]
    elif device in ("bazaar_scene", "dual_portrait"):
        cycle = ["drift_right", "sway", "push_in", "drift_left"]
    else:
        cycle = ["push_in", "drift_left", "sway", "pull_out"]

    kind = cycle[index % len(cycle)]
    if energy > 0.78 and kind == "sway":
        kind = "snap_zoom"
    return {
        "type": kind,
        "zoom": round(common.lerp(zoom_max - 0.03, zoom_max + 0.05, energy), 4),
        "drift_px": int(common.lerp(drift[0], drift[1], energy)),
        "handheld": round(handheld, 3),
        "origin": "center",
    }


# ---------------------------------------------------------------------------
# timing
# ---------------------------------------------------------------------------

def fit_durations(durations: list[float], total: float, lo: float, hi: float) -> list[float]:
    """Make durations sum to exactly `total` while respecting [lo, hi] if possible."""
    n = len(durations)
    if n == 0:
        return []
    if n * lo > total:                       # too many shots for the window
        return [total / n] * n

    out = [common.clamp(d, lo, hi) for d in durations]

    def residual() -> float:
        return total - sum(out)

    # Grow the least-inflated shots first, then trim the longest.
    guard = 0
    while residual() > 1e-4 and guard < 200:
        guard += 1
        room = [hi - d for d in out]
        if max(room) <= 1e-6:
            break
        take = min(residual(), max(room))
        share = take / max(1, sum(1 for r in room if r > 1e-6))
        out = [min(hi, d + min(share, r)) for d, r in zip(out, room)]
    guard = 0
    while residual() < -1e-4 and guard < 200:
        guard += 1
        room = [d - lo for d in out]
        if max(room) <= 1e-6:
            break
        give = min(-residual(), max(room))
        share = give / max(1, sum(1 for r in room if r > 1e-6))
        out = [max(lo, d - min(share, r)) for d, r in zip(out, room)]

    scale = total / sum(out)                 # final exact fix, allows small bound drift
    out = [d * scale for d in out]

    # The scale above can dip a shot under `lo`. Repair by borrowing from the
    # longest shots so nothing reads as a flicker.
    for _ in range(60):
        under = [i for i, d in enumerate(out) if d < lo - 1e-4]
        if not under:
            break
        for i in under:
            need = lo - out[i]
            donors = sorted(range(n), key=lambda j: out[j], reverse=True)
            for j in donors:
                if j == i or out[j] - lo <= 1e-4:
                    continue
                take = min(need, out[j] - lo)
                out[j] -= take
                out[i] += take
                need -= take
                if need <= 1e-4:
                    break
    return out


def snap_boundaries(boundaries: list[float], beats: list[float], durations: list[float],
                    tol: float, lo: float) -> list[float]:
    """Nudge internal cut points onto the nearest beat when it stays musically sane."""
    if not beats:
        return boundaries
    out = [boundaries[0]]
    for i in range(1, len(boundaries) - 1):
        cand = common.snap_to_grid(boundaries[i], beats, tolerance=tol)
        dur = cand - out[-1]
        nxt = boundaries[i + 1] - cand
        if lo * 0.85 <= dur and (i + 1 == len(boundaries) - 1 or nxt >= lo * 0.85):
            out.append(cand)
        else:
            out.append(boundaries[i])
    out.append(boundaries[-1])
    return out


# ---------------------------------------------------------------------------
# prompts
# ---------------------------------------------------------------------------

def build_prompt(shot: dict, style: dict, cast_cfg: dict) -> str:
    """Assemble the image prompt for one shot.

    Order matters: style first (so the medium is locked), then subject, then
    scene, then the peculiar device, then finish. Typography is explicitly
    forbidden here because subtitles are burned later — words baked into the
    picture can never be retimed.
    """
    sc = cast_cfg.get("prompt_scaffold", {})
    palette = PALETTES.get(shot.get("palette", "warm"), PALETTES["warm"])
    cast = cast_cfg.get("cast", {})

    subject = _subject_for(shot, cast_cfg)
    device = shot["device"]

    parts = [
        sc.get("style_anchor", "painterly anime illustration"),
        f"SUBJECT: {subject}",
        f"SCENE: {shot['scene']}",
        f"KEY OBJECT: {shot['object']}",
        f"COMPOSITION: {COMPOSITIONS.get(device, COMPOSITIONS['poster_tableau'])}",
        f"PALETTE: {palette['words']}",
        f"LIGHT: {sc.get('light', 'warm lamplight')}",
        f"CONSISTENCY: {sc.get('consistency', 'same cast every frame')}",
        sc.get("medium", "drawn 2D illustration"),
        sc.get("framing_vertical", "vertical 9:16"),
    ]
    if shot.get("surreal"):
        parts.append(f"DEVICE: {shot['surreal']}")
    if shot.get("extra"):
        parts.append(str(shot["extra"]))
    parts.append("absolutely no text, letters or captions in the artwork")
    return ". ".join(p.strip().rstrip(".") for p in parts if p) + "."


# ---------------------------------------------------------------------------
# planning
# ---------------------------------------------------------------------------

def plan(cues: list[dict], duration: float, grid: dict, style: dict, cast_cfg: dict,
         seed: int = 7, direction: dict | None = None) -> dict:
    rng = random.Random(seed)
    shot_cfg = style.get("shot", {})
    lo_base = float(shot_cfg.get("min_seconds", 1.2))
    hi_base = float(shot_cfg.get("max_seconds", 4.8))
    snap_tol = float(shot_cfg.get("snap_tolerance", 0.3))
    bars = grid.get("bars") or grid.get("beats") or []

    # ---- 1. instrumental head / tail -------------------------------------
    content: list[dict] = []
    first_start = float(cues[0]["start"]) if cues else duration
    if first_start > max(lo_base * 1.5, 2.0):
        # Open on a mood tableau, not on a lyric.
        content.append({"text": "", "start": 0.0, "end": first_start, "weight": 0,
                        "instrumental": "intro", "motif_hint": None})
    content.extend(cues)
    last_end = float(content[-1]["end"]) if content else duration
    if duration - last_end > max(lo_base * 1.2, 1.6):
        content.append({"text": "", "start": last_end, "end": duration, "weight": 0,
                        "instrumental": "outro", "motif_hint": None})

    # ---- 2. per-shot energy + duration budget ----------------------------
    durations = []
    for cue in content:
        energy = beatgrid.energy_at(grid, float(cue["start"]))
        cue["energy"] = energy
        lo = common.lerp(lo_base * 1.25, lo_base * 0.85, energy)
        hi = common.lerp(hi_base, hi_base * 0.6, energy)
        wanted = float(cue["end"]) - float(cue["start"])
        if cue.get("instrumental"):
            wanted = common.lerp(2.6, 1.8, energy)
        cue["_bounds"] = (lo, hi)
        durations.append(common.clamp(wanted, lo, hi))

    global_lo = min(b[0] for b in [c["_bounds"] for c in content]) if content else lo_base
    durations = fit_durations(durations, duration, global_lo, hi_base * 1.2)
    boundaries = [0.0]
    for d in durations:
        boundaries.append(boundaries[-1] + d)
    boundaries[-1] = duration
    boundaries = snap_boundaries(boundaries, bars, durations, snap_tol, global_lo)

    # ---- 3. shots ---------------------------------------------------------
    shots: list[dict] = []
    prev_device: str | None = None
    prev_section = None
    dir_map = (direction or {}).get("shots", {}) if direction else {}

    for i, cue in enumerate(content):
        start, end = boundaries[i], boundaries[i + 1]
        energy = float(cue.get("energy", 0.5))
        # `motif_key` is the lexicon entry (naina / zakhm / phool …);
        # `motif_id` is its semantic family (eyes / healing / flowers …) which is
        # what the staging, gesture and palette tables are keyed by.
        motif_key, matched_word = (match_motif(cue["text"], cast_cfg) if cue["text"]
                                   else (rng.choice(["ishq", "sapna", "safar"]), ""))
        motif_spec = cast_cfg.get("motifs", {}).get(motif_key, {})
        motif_id = motif_spec.get("motif") or motif_key
        device = pick_device(motif_key, energy, i, prev_device, style, cast_cfg, rng)
        prev_device = device

        palette = _palette_for(motif_id, energy, i)

        objects = motif_spec.get("objects") or ["a single brass oil lamp"]
        stages = STAGES.get(motif_id, STAGES["love"])
        gestures = GESTURES.get(motif_id, GESTURES["love"])

        shot = {
            "id": f"shot_{i + 1:03d}",
            "index": i,
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(max(0.1, end - start), 3),
            "lyric": cue["text"],
            "subtitle": lyric_lib.transform_case(cue["text"], style.get("subtitles", {}).get("transform", "as_written")),
            "instrumental": cue.get("instrumental"),
            "motif": motif_id,
            "motif_key": motif_key,
            "motif_word": matched_word,
            "device": device,
            "palette": palette,
            "energy": round(energy, 3),
            "scene": stages[i % len(stages)],
            "object": objects[(i // max(1, len(stages))) % len(objects)],
            "gesture": gestures[i % len(gestures)],
            "surreal": _surreal_for(device, cast_cfg),
            "motion": pick_motion(device, energy, i, style),
            "transition_in": _transition(i, energy, prev_section, style),
            "image": f"frames/{i + 1:03d}_{motif_id}.png",
            "extra": "",
        }
        # Section change with a big energy lift earns a flash.
        prev_section = "peak" if energy > 0.72 else "calm"
        shot["prompt"] = build_prompt(shot, style, cast_cfg)
        shot["negative_prompt"] = cast_cfg.get("prompt_scaffold", {}).get("negative", "")
        shots.append(shot)

    # ---- 4. apply agent-written direction --------------------------------
    if dir_map:
        for shot in shots:
            override = dir_map.get(shot["id"]) or dir_map.get(str(shot["index"])) or {}
            for key in ("scene", "object", "gesture", "surreal", "device", "palette", "extra", "subtitle"):
                if override.get(key):
                    shot[key] = override[key]
            if override.get("device") and not override.get("surreal"):
                shot["surreal"] = _surreal_for(shot["device"], cast_cfg)
            if override.get("motion"):
                shot["motion"].update(override["motion"])
            if override.get("prompt"):
                shot["prompt"] = override["prompt"]
            else:
                shot["prompt"] = build_prompt(shot, style, cast_cfg)

    return {
        "version": 1,
        "style_name": style.get("palette", {}).get("name", "sepia-maroon"),
        "format": style.get("format", {}),
        "grade": style.get("grade", {}),
        "subtitles": style.get("subtitles", {}),
        "transitions": style.get("transitions", {}),
        "audio": style.get("audio", {}),
        "render": style.get("render", {}),
        "duration": round(duration, 3),
        "bpm": grid.get("bpm"),
        "grid_source": grid.get("source"),
        "shots": shots,
    }


def _palette_for(motif_id: str, energy: float, index: int) -> str:
    """Colour temperature follows the subject, never a random rotation.

    Night only ever belongs to sky shots; day only to exterior, sunlit motifs.
    Everything else alternates warm / deep so the reel breathes without clashing.
    """
    if motif_id == "sky":
        return "night"
    if motif_id in ("flowers", "bazaar", "journey"):
        return "day" if energy > 0.45 else "warm"
    if motif_id in ("rain", "dream", "healing"):
        return "deep"
    return "warm" if index % 3 else "deep"


def _surreal_for(device: str, cast_cfg: dict) -> str:
    """The one drawable impossibility for this device (empty for self-implying ones)."""
    return (cast_cfg.get("surreal_rules", {}).get("by_device", {}) or {}).get(device, "")


def _subject_for(shot: dict, cast_cfg: dict) -> str:
    """Who is in frame, written the way the device frames them.

    Small, deliberate rules here prevent the two classic prompt bugs: the same
    cast sentence printed twice, and a two-shot described as a portrait.
    """
    cast = cast_cfg.get("cast", {})
    lead = cast.get("lead_female", {}).get("look", "the beloved")
    second = cast.get("lead_male", {}).get("look", "the lover")
    hands = cast.get("hands", {}).get("look", "a pair of hands")
    device, motif, gesture = shot.get("device"), shot.get("motif"), shot.get("gesture", "")

    if device == "dual_portrait":
        return f"the beloved — {lead}; behind her, the lover — {second}"
    if device == "macro_detail" and motif == "healing":
        return f"{hands}, one green leaf resting in the open palm"
    if device == "macro_detail" and motif == "eyes":
        return f"the beloved's eyes, close — {lead}"
    if device == "macro_detail":
        return f"the beloved — {lead}, {gesture}"
    if device == "eye_surreal":
        return f"the beloved — {lead} — seen small at the edge of the frame"
    return f"the beloved — {lead}, {gesture}"


def _transition(index: int, energy: float, prev_section: str | None, style: dict) -> str:
    tr = style.get("transitions", {})
    if index == 0:
        return "fade_from_black"
    if energy > 0.78 and prev_section == "calm" and tr.get("flash", 0) > 0:
        return "flash"
    return "hard_cut"


# ---------------------------------------------------------------------------
# writers
# ---------------------------------------------------------------------------

def write_outputs(plan_obj: dict, out_dir: str) -> None:
    common.ensure_dir(out_dir)
    common.ensure_dir(os.path.join(out_dir, "frames"))
    common.save_json(os.path.join(out_dir, "plan.json"), plan_obj)

    prompt_lines, md, todo = [], [], {}
    for shot in plan_obj["shots"]:
        rel = shot["image"]
        prompt_lines.append({
            "id": shot["id"],
            "image": rel,
            "prompt": shot["prompt"],
            "negative_prompt": shot["negative_prompt"],
            "aspect": "9:16",
            "duration": shot["duration"],
            "lyric": shot["lyric"],
        })
        todo[shot["id"]] = {"scene": "", "object": "", "gesture": "", "surreal": "", "device": ""}
        mm, ss = divmod(shot["start"], 60)
        md.append(
            f"### {shot['id']} · {int(mm):02d}:{ss:05.2f} → {shot['duration']:.2f}s · "
            f"`{shot['device']}` · motif *{shot['motif']}* · energy {shot['energy']:.2f}\n\n"
            f"**Subtitle:** {shot['subtitle'] or '*(instrumental)*'}  \n"
            f"**Image:** `{rel}`  \n"
            f"**Prompt:** {shot['prompt']}  \n"
            f"**Negative:** {shot['negative_prompt']}\n"
        )

    common.write_lines(os.path.join(out_dir, "prompts.jsonl"),
                       [json.dumps(p, ensure_ascii=False) for p in prompt_lines])
    header = [
        f"# Storyboard — {plan_obj['duration']:.1f}s @ {plan_obj['bpm']:.0f} bpm "
        f"({plan_obj['grid_source']})\n",
        f"{len(plan_obj['shots'])} shots\n",
        "Fill in `direction.todo.json` (optional) to overrule any scene, object, gesture, "
        "device or prompt, then re-run `reel_plan.py --direction direction.todo.json`.\n",
    ]
    common.write_lines(os.path.join(out_dir, "prompts.md"), header + [m + "\n" for m in md])
    common.save_json(os.path.join(out_dir, "direction.todo.json"), {"_comment": "Optional per-shot overrides. Any non-empty field wins over the planner's guess.", "shots": todo})


def main() -> None:
    ap = argparse.ArgumentParser(description="Plan an anime lyric reel from a song + lyrics.")
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--audio", help="song file; omit only for a lyric-only plan")
    ap.add_argument("--duration", type=float, help="song length when --audio is omitted")
    ap.add_argument("--style", default=os.path.join(os.path.dirname(__file__), "..", "config", "style.default.json"))
    ap.add_argument("--cast", default=os.path.join(os.path.dirname(__file__), "..", "config", "cast.default.json"))
    ap.add_argument("--direction", help="JSON of per-shot overrides (see direction.todo.json)")
    ap.add_argument("--bpm", type=float, help="force tempo")
    ap.add_argument("--beat-offset", type=float, default=0.0)
    ap.add_argument("--max-words", type=int, default=5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--width", type=int, help="override frame width (default 1080)")
    ap.add_argument("--height", type=int, help="override frame height (default 1920)")
    ap.add_argument("--out", required=True, help="build directory")
    args = ap.parse_args()

    style = common.load_json(args.style)
    cast_cfg = common.load_json(args.cast)

    duration = args.duration
    if args.audio:
        duration = common.probe_duration(args.audio)
    if not duration:
        common.die("need --audio or --duration")

    grid = beatgrid.analyse(args.audio, bpm=args.bpm, duration=duration,
                            beat_offset=args.beat_offset)
    common.save_json(os.path.join(args.out, "beats.json"), grid)

    segments, _ = lyric_lib.load(args.lyrics, duration)
    if not segments:
        common.die(f"no lyric lines found in {args.lyrics}")
    cues = lyric_lib.to_cues(segments, duration, max_words=args.max_words)
    common.info("plan", f"{len(segments)} lines -> {len(cues)} cues over {duration:.1f}s")

    direction = common.load_json(args.direction) if args.direction else None
    plan_obj = plan(cues, duration, grid, style, cast_cfg, seed=args.seed, direction=direction)
    if args.width:
        plan_obj["format"]["width"] = args.width
    if args.height:
        plan_obj["format"]["height"] = args.height
    write_outputs(plan_obj, args.out)

    common.info("plan", f"{len(plan_obj['shots'])} shots · {plan_obj['bpm']:.0f} bpm")
    for shot in plan_obj["shots"][:5]:
        common.info("plan", f"  {shot['start']:6.2f}s  {shot['device']:<14} {shot['subtitle'][:34]}")
    common.info("plan", f"wrote {args.out}/plan.json, prompts.jsonl, prompts.md")


if __name__ == "__main__":
    main()
