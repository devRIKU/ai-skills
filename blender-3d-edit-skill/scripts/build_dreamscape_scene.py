#!/usr/bin/env python3
"""
build_dreamscape_scene.py — the "storybook 3D world" look: a pastel sky,
floating clouds, a red thread running through the scene, hearts and balloons,
and gold serif words that pop in on the beat while the camera flies forward.

    python build_dreamscape_scene.py --timeline timeline.json \
        --config config/dreamscape_preset.json --out build/scene.py
    blender -b -P build/scene.py

The words are parented to the camera (so they stay readable while the world
moves), the world is seeded so the same preset always gives the same scene.
"""
from __future__ import annotations

import argparse
import json
import os

from scene_common import HEADER, FOOTER

BODY = r'''
import bmesh
import random


def sphere_mesh(name, mat, segs=16, rings=8):
    bm = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    except TypeError:
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, diameter=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def cube_mesh(name, mat):
    me = bpy.data.meshes.new(name)
    v = [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
         (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.update()
    me.materials.append(mat)
    return me


def gradient_world(top, bottom, strength=1.0):
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (bottom[0], bottom[1], bottom[2], 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (top[0], top[1], top[2], 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return world


def add_thread(points, color, depth=0.03):
    cu = bpy.data.curves.new("thread", type="CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = depth
    cu.bevel_resolution = 2
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for i, p in enumerate(points):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new("thread", cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(make_material("thread_mat", color, 0.0, 0.4, 0.6))
    return ob


def add_heart(name, loc, size, ball, cube):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    for sx in (-0.5, 0.5):
        ob = bpy.data.objects.new(name + "_lobe", ball)
        bpy.context.collection.objects.link(ob)
        ob.parent = root
        ob.location = (sx * 0.55 * size, 0.0, 0.15 * size)
        ob.scale = (0.55 * size, 0.35 * size, 0.55 * size)
    tip = bpy.data.objects.new(name + "_tip", cube)
    bpy.context.collection.objects.link(tip)
    tip.parent = root
    tip.location = (0.0, 0.0, -0.30 * size)
    tip.scale = (0.62 * size, 0.35 * size, 0.62 * size)
    tip.rotation_euler = (0.0, math.radians(45.0), 0.0)
    return root


def add_balloon(name, loc, size, ball, cube, mat, string_mat):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    body = bpy.data.objects.new(name + "_body", ball)
    bpy.context.collection.objects.link(body)
    body.parent = root
    body.scale = (size, size, size * 1.25)
    string = bpy.data.objects.new(name + "_string", cube)
    bpy.context.collection.objects.link(string)
    string.parent = root
    string.location = (0.0, 0.0, -size * 2.4)
    string.scale = (0.02, 0.02, size * 3.2)
    return root


def main():
    cfg, tl = CFG, TIMELINE
    scene = setup_scene(cfg)
    gradient_world(cfg["sky_top"], cfg["sky_bottom"], cfg.get("sky_strength", 1.0))

    fps = int(cfg["fps"])
    total = int(math.ceil(tl["duration"] * fps))
    seed = int(cfg.get("seed", 3))
    rnd = random.Random(seed)

    # a soft floor so the clouds have something to sit on
    ground_mesh = bpy.data.meshes.new("ground")
    s = 40.0
    ground_mesh.from_pydata([(-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0)], [], [(0, 1, 2, 3)])
    ground_mesh.update()
    ground = bpy.data.objects.new("ground", ground_mesh)
    bpy.context.collection.objects.link(ground)
    ground.data.materials.append(make_material("ground", cfg["ground_color"], 0.0, 0.9))

    # clouds: clusters of squashed spheres
    cloud_mat = make_material("cloud", cfg.get("cloud_color", [1.0, 0.97, 0.95]), 0.0, 0.9, 0.35)
    ball = sphere_mesh("ball", cloud_mat)
    for i in range(int(cfg.get("cloud_count", 26))):
        cx = rnd.uniform(-15.0, 15.0)
        cy = rnd.uniform(-20.0, 12.0)
        cz = rnd.uniform(0.1, 3.4)
        root = bpy.data.objects.new("cloud_%d" % i, None)
        bpy.context.collection.objects.link(root)
        root.location = (cx, cy, cz)
        for k in range(rnd.randint(3, 5)):
            ob = bpy.data.objects.new("cloud_%d_%d" % (i, k), ball)
            bpy.context.collection.objects.link(ob)
            ob.parent = root
            ob.location = (rnd.uniform(-1.7, 1.7), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.3, 0.3))
            sz = rnd.uniform(0.9, 2.2)
            ob.scale = (sz * 1.3, sz, sz * 0.55)

    # a warm sun sphere far out
    sun_mat = make_material("sun", cfg.get("sun_color", [1.0, 0.86, 0.60]), 0.0, 0.5, 2.0)
    sun_ball = sphere_mesh("sun_ball", sun_mat)
    sun_ob = bpy.data.objects.new("sun", sun_ball)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.location = (-7.0, 26.0, 9.0)
    sun_ob.scale = (4.0, 4.0, 4.0)

    # the red thread
    tp = cfg.get("thread_points") or [
        [-7.0, -10.0, 1.7], [-3.0, -5.0, 2.2], [1.0, -1.0, 1.5],
        [4.0, 3.0, 2.4], [7.0, 8.0, 1.8],
    ]
    add_thread([tuple(p) for p in tp], cfg.get("thread_color", [0.90, 0.05, 0.15]),
               cfg.get("thread_depth", 0.035))

    # hearts and balloons, seeded around the path
    heart_mat = make_material("heart", cfg.get("heart_color", [0.92, 0.10, 0.20]), 0.0, 0.35, 0.5)
    heart_ball = sphere_mesh("heart_ball", heart_mat)
    heart_cube = cube_mesh("heart_cube", heart_mat)
    for i in range(int(cfg.get("hearts", 5))):
        add_heart("heart_%d" % i,
                  (rnd.uniform(-9.0, 9.0), rnd.uniform(-12.0, 6.0), rnd.uniform(1.2, 4.2)),
                  rnd.uniform(0.5, 1.1), heart_ball, heart_cube)

    balloon_mat = make_material("balloon", cfg.get("balloon_color", [0.98, 0.45, 0.45]), 0.0, 0.3)
    balloon_ball = sphere_mesh("balloon_ball", balloon_mat)
    string_mat = make_material("string", [0.95, 0.95, 0.95], 0.0, 0.8)
    for i in range(int(cfg.get("balloons", 4))):
        add_balloon("balloon_%d" % i,
                    (rnd.uniform(-10.0, 10.0), rnd.uniform(-14.0, 8.0), rnd.uniform(3.0, 6.0)),
                    rnd.uniform(0.7, 1.3), balloon_ball, heart_cube, balloon_mat, string_mat)

    # lights: warm sun + soft fill
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = float(cfg.get("sun_energy", 3.0))
    sun_data.color = tuple(cfg.get("sun_color", [1.0, 0.86, 0.60]))
    sun_l = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun_l)
    sun_l.rotation_euler = (math.radians(55), 0.0, math.radians(25))
    add_light("AREA", (0.0, -8.0, 6.0), cfg.get("fill_energy", 500.0), (1.0, 0.92, 0.9), 8.0, (0.0, 0.0, 1.5))

    # camera: fly forward through the world
    cam = add_camera(cfg.get("lens", 35), (0.0, cfg.get("cam_from", -14.0), cfg.get("cam_z", 2.4)),
                     (math.radians(90), 0.0, 0.0))
    y0, y1 = cfg.get("cam_from", -14.0), cfg.get("cam_to", 4.0)
    zc = cfg.get("cam_z", 2.4)
    steps = max(4, total // 6)
    for k in range(steps + 1):
        u = k / float(steps)
        f = 1 + int(u * (total - 1))
        cam.location = (0.6 * math.sin(u * 3.0), y0 + (y1 - y0) * u,
                        zc + 0.25 * math.sin(u * 6.283))
        cam.rotation_euler = (math.radians(90), 0.0, math.radians(1.5 * math.sin(u * 4.0)))
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    # gold serif words, parented to the camera so they stay readable
    font = pick_font(cfg)
    palette = cfg.get("palette", [[0.95, 0.72, 0.25]])
    mats = [make_material("word_%d" % i, c, cfg.get("metallic", 0.9),
                          cfg.get("roughness", 0.22), cfg.get("emission", 0.0))
            for i, c in enumerate(palette)]
    dist = float(cfg.get("word_dist", 5.0))
    for i, w in enumerate(tl["words"]):
        body = w["text"].upper() if cfg.get("text_case", "upper") == "upper" else w["text"]
        cu = bpy.data.curves.new("w%d" % i, type="FONT")
        cu.body = body
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = cfg.get("text_size", 1.0)
        cu.extrude = cfg.get("extrude", 0.09)
        cu.bevel_depth = cfg.get("bevel", 0.015)
        cu.bevel_resolution = 3
        if font:
            cu.font = font
        ob = bpy.data.objects.new("w%d" % i, cu)
        bpy.context.collection.objects.link(ob)
        ob.data.materials.append(mats[w["line"] % len(mats)])
        ob.parent = cam
        ob.location = (rnd.uniform(-0.7, 0.7), rnd.uniform(-0.35, 0.35), -dist)

        f0 = int(round(w["start"] * fps)) + 1
        f1 = int(round(w.get("display_end", w["end"]) * fps)) + 1
        f1 = max(f1, f0 + 4)
        fit = min(1.0, 7.0 / max(len(body), 1))
        sc = fit
        key(ob, "scale", f0 - 1, (0.001, 0.001, 0.001))
        key(ob, "scale", f0, (0.45 * sc, 0.45 * sc, 0.45 * sc))
        key(ob, "scale", f0 + 3, (1.14 * sc, 1.14 * sc, 1.14 * sc))
        key(ob, "scale", f0 + 6, (sc, sc, sc))
        key(ob, "scale", f1, (sc, sc, sc))
        key(ob, "scale", f1 + 4, (0.001, 0.001, 0.001))

    render_animation(scene, cfg, total)


'''


def main() -> None:
    ap = argparse.ArgumentParser(description="Emit a Blender scene for the pastel storybook look")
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
    print("scene script: %s  (%d words, %d frames @ %d fps)"
          % (args.out, len(timeline["words"]),
             int(round(timeline["duration"] * cfg["fps"])), cfg["fps"]))


if __name__ == "__main__":
    main()
