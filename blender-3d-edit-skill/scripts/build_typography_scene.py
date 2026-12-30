#!/usr/bin/env python3
"""
build_typography_scene.py — write a Blender scene script for the
"3D Typography Edit" look: one extruded, beveled word at a time, popping in
on the beat, metal/gloss material, dark backdrop, slow camera push.

    python build_typography_scene.py --timeline timeline.json \
        --config config/typography_preset.json --out build/scene.py
    blender -b -P build/scene.py

The emitted scene.py is standalone: the timeline and config are embedded as
JSON inside it, so you can copy it anywhere and render.
"""
from __future__ import annotations

import argparse
import json
import os

from scene_common import HEADER, FOOTER

BODY = r'''
def main():
    cfg, tl = CFG, TIMELINE
    scene = setup_scene(cfg)
    make_world(cfg["bg"], 1.0)

    fps = int(cfg["fps"])
    total = int(math.ceil(tl["duration"] * fps))

    font = pick_font(cfg)

    palette = cfg["palette"]
    mats = [
        make_material("word_%d" % i, c, cfg.get("metallic", 0.0),
                      cfg.get("roughness", 0.3), cfg.get("emission", 0.0))
        for i, c in enumerate(palette)
    ]

    # dark backdrop plane, slightly behind the words: gives the metal something to reflect
    if cfg.get("backdrop", True):
        bd_mesh = bpy.data.meshes.new("backdrop")
        s = 14.0
        bd_mesh.from_pydata(
            [(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [],
            [(0, 1, 2, 3)])
        bd_mesh.update()
        bd = bpy.data.objects.new("backdrop", bd_mesh)
        bpy.context.collection.objects.link(bd)
        bd.location = (0.0, cfg.get("backdrop_y", 2.5), 0.0)
        bd.rotation_euler = (math.radians(90), 0.0, 0.0)
        bd.data.materials.append(make_material(
            "backdrop", cfg["backdrop_color"], 0.0, cfg.get("backdrop_roughness", 0.7)))

    cam = add_camera(cfg["lens"], (0.0, -cfg["cam_dist"], 0.0), (math.radians(90), 0.0, 0.0))

    # three-point light: warm key, palette-coloured rim, cool fill
    add_light("AREA", (2.6, -4.2, 3.2), cfg.get("key_energy", 900.0),
              (1.0, 0.96, 0.90), 3.0, (0.0, 0.0, 0.0))
    add_light("AREA", (-3.2, 2.2, 2.2), cfg.get("rim_energy", 700.0),
              tuple(palette[-1]), 3.0, (0.0, 0.0, 0.0))
    add_light("POINT", (0.0, -3.4, -2.6), cfg.get("fill_energy", 250.0),
              (0.55, 0.68, 1.0))

    # how wide the frame is at the words' distance -> shrink long words to fit
    # (sensor_fit AUTO puts the 36 mm sensor on the LONGER side)
    vis_long = 2.0 * cfg["cam_dist"] * (18.0 / cfg["lens"])
    if cfg["width"] >= cfg["height"]:
        vis_w = vis_long
    else:
        vis_w = vis_long * (cfg["width"] / float(cfg["height"]))
    max_w = vis_w * 0.86

    for i, w in enumerate(tl["words"]):
        body = w["text"].upper() if cfg.get("text_case", "upper") == "upper" else w["text"]

        cu = bpy.data.curves.new("w%d" % i, type="FONT")
        cu.body = body
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = cfg.get("text_size", 1.0)
        cu.extrude = cfg.get("extrude", 0.06)
        cu.bevel_depth = cfg.get("bevel", 0.012)
        cu.bevel_resolution = 3
        if font:
            cu.font = font

        ob = bpy.data.objects.new("w%d" % i, cu)
        bpy.context.collection.objects.link(ob)
        ob.data.materials.append(mats[w["line"] % len(mats)])
        ob.rotation_euler = (math.radians(90), 0.0, 0.0)

        f0 = int(round(w["start"] * fps)) + 1
        f1 = int(round(w.get("display_end", w["end"]) * fps)) + 1
        f1 = max(f1, f0 + 4)

        fit = min(1.0, max_w / (0.62 * max(len(body), 1)))
        s = fit

        # pop in: tiny -> overshoot -> settle
        key(ob, "scale", f0 - 1, (0.001, 0.001, 0.001))
        key(ob, "scale", f0, (0.45 * s, 0.45 * s, 0.45 * s))
        key(ob, "scale", f0 + 3, (1.14 * s, 1.14 * s, 1.14 * s))
        key(ob, "scale", f0 + 6, (s, s, s))
        key(ob, "scale", f1, (s, s, s))
        key(ob, "scale", f1 + 4, (0.001, 0.001, 0.001))

        # drift a little toward the lens while the word is on screen
        key(ob, "location", f0, (0.0, 0.55, 0.0))
        key(ob, "location", f1, (0.0, 0.0, 0.0))

    # camera: slow push-in, gentle drift + roll, keyed every ~6 frames
    d0 = cfg["cam_dist"]
    d1 = d0 * (1.0 - cfg.get("cam_push", 0.12))
    step = max(1, total // 6)
    for f in range(1, total + 2, step):
        u = (f - 1) / float(max(total - 1, 1))
        key(cam, "location", f,
            (0.30 * math.sin(u * math.pi * 2.0), d0 + (d1 - d0) * u, 0.10 * math.sin(u * math.pi)))
        cam.rotation_euler = (math.radians(90),
                              math.radians(cfg.get("cam_roll_deg", 3.0) * math.sin(u * math.pi * 2.0)),
                              0.0)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    render_animation(scene, cfg, total)


'''


def main() -> None:
    ap = argparse.ArgumentParser(description="Emit a Blender scene for 3D kinetic typography")
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="build/scene.py")
    ap.add_argument("--frames-dir", default="build/frames",
                    help="where Blender should write frame_####.png")
    args = ap.parse_args()

    with open(args.timeline) as fh:
        timeline = json.load(fh)
    with open(args.config) as fh:
        cfg = json.load(fh)
    cfg["out_dir"] = os.path.abspath(args.frames_dir)

    script = (HEADER.replace("__CFG_JSON__", json.dumps(cfg))
                    .replace("__TIMELINE_JSON__", json.dumps(timeline))
              + BODY + FOOTER)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(script)
    print("scene script: %s  (%d words, %d frames @ %d fps)"
          % (args.out, len(timeline["words"]),
             int(round(timeline["duration"] * cfg["fps"])), cfg["fps"]))


if __name__ == "__main__":
    main()
