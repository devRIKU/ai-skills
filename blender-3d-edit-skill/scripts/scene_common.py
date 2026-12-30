"""
scene_common.py — the shared Blender (bpy) preamble that every generated
scene script is built from. Nothing here runs outside Blender; the builders
concatenate HEADER + BODY into a standalone scene.py and run it with
`blender -b -P scene.py`.

Only stable bpy API is used (4.x and 3.x): mesh/material datablocks,
keyframe_insert, the two EEVEE engine ids, look_at via mathutils.
"""

HEADER = r'''
import bpy
import json
import math
import os
from mathutils import Vector

CFG = json.loads(r"""__CFG_JSON__""")
TIMELINE = json.loads(r"""__TIMELINE_JSON__""")


FONTS = {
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


def pick_font(cfg):
    """cfg["font_path"] if set, else the first installed candidate for cfg["font_kind"]."""
    cands = []
    if cfg.get("font_path"):
        cands.append(cfg["font_path"])
    cands += FONTS.get(cfg.get("font_kind", "sans"), FONTS["sans"])
    for c in cands:
        if os.path.exists(c):
            try:
                return bpy.data.fonts.load(c)
            except Exception:
                pass
    return None


def setup_scene(cfg):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = cfg["width"]
    scene.render.resolution_y = cfg["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = cfg["fps"]
    scene.render.image_settings.file_format = cfg.get("image_format", "PNG")
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    if scene.render.image_settings.file_format == "JPEG":
        scene.render.image_settings.quality = int(cfg.get("jpeg_quality", 88))
    try:
        scene.render.use_persistent_data = True      # keep scene data between frames
    except AttributeError:
        pass
    if cfg.get("threads"):
        try:
            scene.render.threads_mode = "FIXED"
            scene.render.threads = int(cfg["threads"])
        except Exception:
            pass
    engines = ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE")
    if cfg.get("engine"):
        engines = (cfg["engine"],) + engines
    for eng in engines:
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = int(cfg.get("samples", 32))
    except AttributeError:
        pass
    try:
        scene.render.use_motion_blur = bool(cfg.get("motion_blur", True))
        scene.render.motion_blur_shutter = 0.4
    except Exception:
        pass
    if cfg.get("view_transform"):
        try:
            scene.view_settings.view_transform = cfg["view_transform"]
        except TypeError:
            pass
    return scene


def make_world(color, strength=1.0):
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (color[0], color[1], color[2], 1.0)
    bg.inputs[1].default_value = strength
    return world


def make_material(name, color, metallic=0.0, roughness=0.4, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission > 0:
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (color[0], color[1], color[2], 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def add_camera(lens=50, loc=(0.0, -6.5, 0.0), rot=(math.radians(90), 0.0, 0.0)):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = rot
    bpy.context.scene.camera = cam
    return cam


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_light(kind, loc, energy, color=(1.0, 1.0, 1.0), size=2.0, target=(0.0, 0.0, 0.0)):
    data = bpy.data.lights.new("L_" + kind, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
    ob = bpy.data.objects.new("L_" + kind, data)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def key(obj, path, frame, value):
    setattr(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame)


def render_animation(scene, cfg, total_frames):
    out_dir = cfg.get("out_dir", "frames")
    os.makedirs(out_dir, exist_ok=True)
    scene.frame_start = 1
    scene.frame_end = int(total_frames)
    scene.render.filepath = os.path.join(out_dir, "frame_")
    bpy.ops.render.render(animation=True)
    print("rendered %d frames -> %s" % (int(total_frames), out_dir))
'''

FOOTER = r'''
main()
'''
