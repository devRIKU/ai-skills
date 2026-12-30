#!/usr/bin/env python3
"""
build_blockworld_scene.py — write a Blender scene script for the
"Minecraft Blender Edit" look: a blocky voxel landscape with a block-built
character, a low sun, and a sweeping camera that ends on a close-up.

    python build_blockworld_scene.py --timeline timeline.json \
        --config config/minecraft_preset.json --out build/scene.py
    blender -b -P build/scene.py

Same contract as build_typography_scene.py: timeline.json drives the length
and the cut points; the emitted scene.py is standalone.
"""
from __future__ import annotations

import argparse
import json
import os

from scene_common import HEADER, FOOTER

BODY = r'''
import random


def _hash01(seed, ix, iy):
    n = (ix * 374761393 + iy * 668265263 + seed * 144665) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise2(seed, x, y):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash01(seed, ix, iy)
    b = _hash01(seed, ix + 1, iy)
    c = _hash01(seed, ix, iy + 1)
    d = _hash01(seed, ix + 1, iy + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def unit_cube_mesh(name, mat):
    mesh = bpy.data.meshes.new(name)
    verts = [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
             (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    return mesh


def box(name, size, loc, mat, parent=None):
    mesh = unit_cube_mesh(name + "_mesh", mat)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.scale = (size[0], size[1], size[2])
    ob.location = loc
    if parent is not None:
        ob.parent = parent
    return ob


def main():
    cfg, tl = CFG, TIMELINE
    scene = setup_scene(cfg)
    make_world(cfg["sky"], cfg.get("sky_strength", 1.0))

    fps = int(cfg["fps"])
    total = int(math.ceil(tl["duration"] * fps))
    seed = int(cfg.get("seed", 7))
    grid = int(cfg.get("grid", 18))
    block = float(cfg.get("block", 1.0))
    hmin, hmax = cfg.get("height_min", 1), cfg.get("height_max", 5)
    freq = float(cfg.get("noise_freq", 0.16))

    mats = {
        "grass": make_material("grass", cfg["grass"], 0.0, 0.9),
        "stone": make_material("stone", cfg["stone"], 0.0, 0.9),
        "snow": make_material("snow", cfg["snow"], 0.0, 0.85),
    }
    meshes = {k: unit_cube_mesh("cube_" + k, m) for k, m in mats.items()}

    def height_at(i, j):
        n = noise2(seed, i * freq, j * freq)
        return max(1, int(round(hmin + n * (hmax - hmin))))

    # terrain: one stretched block per column, colour picked by height
    half = grid / 2.0
    for i in range(grid):
        for j in range(grid):
            h = height_at(i, j)
            key_mat = "grass" if h <= hmin + 1 else ("stone" if h < hmax - 1 else "snow")
            ob = bpy.data.objects.new("b_%d_%d" % (i, j), meshes[key_mat])
            bpy.context.collection.objects.link(ob)
            ob.location = ((i - half) * block, (j - half) * block, h * block / 2.0)
            ob.scale = (block, block, h * block)

    # characters: the hero on the centre column, plus any extras in cfg["characters"]
    def build_hero(tag, hx, hy, shirt_c, pants_c, skin_c):
        ci = min(max(int(round(hx / block + half)), 0), grid - 1)
        cj = min(max(int(round(hy / block + half)), 0), grid - 1)
        root = bpy.data.objects.new("hero_" + tag, None)
        bpy.context.collection.objects.link(root)
        root.location = (hx, hy, height_at(ci, cj) * block)
        m_skin = make_material("skin_" + tag, skin_c, 0.0, 0.85)
        m_shirt = make_material("shirt_" + tag, shirt_c, 0.0, 0.85)
        m_pants = make_material("pants_" + tag, pants_c, 0.0, 0.85)
        box(tag + "_head", (0.5, 0.5, 0.5), (0.0, 0.0, 1.60), m_skin, root)
        box(tag + "_torso", (0.5, 0.28, 0.7), (0.0, 0.0, 1.00), m_shirt, root)
        a_l = box(tag + "_arm_l", (0.16, 0.16, 0.62), (-0.33, 0.0, 1.00), m_shirt, root)
        a_r = box(tag + "_arm_r", (0.16, 0.16, 0.62), (0.33, 0.0, 1.00), m_shirt, root)
        l_l = box(tag + "_leg_l", (0.18, 0.18, 0.60), (-0.13, 0.0, 0.35), m_pants, root)
        l_r = box(tag + "_leg_r", (0.18, 0.18, 0.60), (0.13, 0.0, 0.35), m_pants, root)
        return {"root": root, "arms": (a_l, a_r), "legs": (l_l, l_r), "z": root.location[2]}

    heroes = [build_hero("a", 0.0, 0.0,
                         cfg.get("shirt", [0.15, 0.45, 0.85]),
                         cfg.get("pants", [0.16, 0.18, 0.25]),
                         cfg.get("skin", [0.80, 0.60, 0.45]))]
    for k, ch in enumerate(cfg.get("characters", [])):
        at = ch.get("at", [2.0 + k * 1.5, 0.0])
        heroes.append(build_hero("b%d" % k, at[0], at[1],
                                 ch.get("shirt", [0.80, 0.20, 0.20]),
                                 ch.get("pants", [0.16, 0.18, 0.25]),
                                 ch.get("skin", [0.80, 0.60, 0.45])))
    hz = heroes[0]["z"]

    # idle bob + arm swing, keyed every few frames
    step = max(2, total // 24)
    for f in range(1, total + 2, step):
        t = f / float(fps)
        swing = math.radians(26.0 * math.sin(t * 4.0))
        for h in heroes:
            h["root"].location = (h["root"].location[0], h["root"].location[1],
                                  h["z"] + 0.04 * math.sin(t * 4.0))
            h["root"].keyframe_insert(data_path="location", frame=f)
            for ob, sgn in ((h["arms"][0], 1.0), (h["arms"][1], -1.0),
                            (h["legs"][0], -1.0), (h["legs"][1], 1.0)):
                ob.rotation_euler = (sgn * swing, 0.0, 0.0)
                ob.keyframe_insert(data_path="rotation_euler", frame=f)

    # winter: falling snow (tiny emissive cubes on a dense linear key)
    n_snow = int(cfg.get("snow_count", 0))
    if n_snow:
        snow_fall = make_material("snowfall", (1.0, 1.0, 1.0), 0.0, 0.5, 0.6)
        flake_mesh = unit_cube_mesh("flake", snow_fall)
        rnd = random.Random(seed + 99)
        span = grid * block * 0.6
        top = hmax * block + 9.0
        steps = 10
        for i in range(n_snow):
            flake = bpy.data.objects.new("snow_%d" % i, flake_mesh)
            bpy.context.collection.objects.link(flake)
            sz = rnd.uniform(0.05, 0.11)
            flake.scale = (sz, sz, sz)
            x = rnd.uniform(-span, span)
            y = rnd.uniform(-span, span)
            z0 = top + rnd.uniform(0.0, 4.0)
            for k in range(steps + 1):
                u = k / float(steps)
                f = 1 + int(u * (total - 1))
                flake.location = (x + 0.5 * math.sin(u * 6.283 + i), y, z0 * (1.0 - u))
                flake.keyframe_insert(data_path="location", frame=f)

    # winter: a blocky snowman, standing on its own column
    if cfg.get("snowman", False):
        sx, sy = cfg.get("snowman_at", [2.6, 0.0])
        ci = min(max(int(round(sx / block + half)), 0), grid - 1)
        cj = min(max(int(round(sy / block + half)), 0), grid - 1)
        base = height_at(ci, cj) * block
        snow_mat = make_material("snowman", cfg.get("snowman_color", [0.96, 0.97, 1.0]), 0.0, 0.8)
        coal = make_material("coal", [0.04, 0.04, 0.05], 0.0, 0.7)
        carrot = make_material("carrot", [1.0, 0.45, 0.10], 0.0, 0.7)
        sm = bpy.data.objects.new("snowman", None)
        bpy.context.collection.objects.link(sm)
        sm.location = (sx, sy, base)
        box("sm_base", (0.95, 0.95, 0.95), (0.0, 0.0, 0.48), snow_mat, sm)
        box("sm_mid", (0.70, 0.70, 0.70), (0.0, 0.0, 1.32), snow_mat, sm)
        box("sm_head", (0.46, 0.46, 0.46), (0.0, 0.0, 1.93), snow_mat, sm)
        box("sm_eye_l", (0.07, 0.07, 0.07), (-0.10, -0.22, 2.00), coal, sm)
        box("sm_eye_r", (0.07, 0.07, 0.07), (0.10, -0.22, 2.00), coal, sm)
        box("sm_nose", (0.07, 0.26, 0.07), (0.0, -0.33, 1.90), carrot, sm)

    # sun
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = float(cfg.get("sun_energy", 4.0))
    sun_data.color = tuple(cfg.get("sun_color", [1.0, 0.82, 0.62]))
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(58), 0.0, math.radians(35))

    # camera: "sweep" = wide establishing -> push -> orbit -> close-up
    #         "walk"  = first-person walk through the terrain (gameplay look)
    cam = add_camera(cfg.get("lens", 28), (0.0, -10.0, hz + 5.0), (math.radians(80), 0.0, 0.0))
    if cfg.get("camera") == "walk":
        eye = float(cfg.get("eye_height", 1.6))
        y0, y1 = cfg.get("walk_from", -9.0), cfg.get("walk_to", 4.0)
        steps = max(4, total // 8)
        for k in range(steps + 1):
            u = k / float(steps)
            f = 1 + int(u * (total - 1))
            cam.location = (0.25 * math.sin(u * 6.283),
                            y0 + (y1 - y0) * u,
                            hz + eye + 0.04 * math.sin(u * 24.0))
            cam.rotation_euler = (math.radians(88.0), 0.0,
                                  math.radians(2.0 * math.sin(u * 6.283)))
            cam.keyframe_insert(data_path="location", frame=f)
            cam.keyframe_insert(data_path="rotation_euler", frame=f)
    else:
        path = [
            (0.00, (-10.0, -12.0, 6.5), (0.0, 0.0, 1.4)),
            (0.35, (-4.5, -7.5, 3.0), (0.0, 0.0, 1.3)),
            (0.70, (3.5, -5.0, 2.0), (0.0, 0.0, 1.2)),
            (1.00, (0.5, -2.6, 1.7), (0.0, 0.0, 1.55)),
        ]
        for u, pos, tgt in path:
            f = 1 + int(u * (total - 1))
            cam.location = (pos[0], pos[1], pos[2] + hz)
            look_at(cam, (tgt[0], tgt[1], tgt[2] + hz))
            cam.keyframe_insert(data_path="location", frame=f)
            cam.keyframe_insert(data_path="rotation_euler", frame=f)

    render_animation(scene, cfg, total)


'''


def main() -> None:
    ap = argparse.ArgumentParser(description="Emit a Blender scene for a blocky Minecraft-style edit")
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="build/scene.py")
    ap.add_argument("--frames-dir", default="build/frames")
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
    print("scene script: %s  (%d frames @ %d fps, seed %s)"
          % (args.out, int(round(timeline["duration"] * cfg["fps"])),
             cfg["fps"], cfg.get("seed")))


if __name__ == "__main__":
    main()
