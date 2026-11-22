"""Run:  blender --background --python ref.py -- --seed 1 --out out"""
import sys
import math
import random
import argparse
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="out")
    return p.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def make_arm(scene):
    data = bpy.data.armatures.new("ArmData")
    obj = bpy.data.objects.new("Arm", data)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)                               # selected obj in blender
    bpy.ops.object.mode_set(mode="EDIT")               # now switched to edit mode
    eb = data.edit_bones
    upper = eb.new("upper"); upper.head = (0, 0, 0); upper.tail = (0, 0, 1)
    fore = eb.new("fore"); fore.head = (0, 0, 1); fore.tail = (0, 0, 2)
    fore.parent = upper; fore.use_connect = True
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def wave(arm, scene, frames=60, amplitude_deg=60):
    pb = arm.pose.bones["fore"]
    pb.rotation_mode = "XYZ"
    scene.frame_start, scene.frame_end = 1, frames
    for f, ang in [(1, 0), (frames // 2, amplitude_deg), (frames, 0)]:
        pb.rotation_euler = (math.radians(ang), 0, 0)
        pb.keyframe_insert(data_path="rotation_euler", frame=f)


def make_camera(scene, rng):
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam                                          # render through this camera
    a = rng.uniform(-0.6, 0.6)
    cam.location = (8 * math.sin(a), -8 * math.cos(a), rng.uniform(1, 3))
    look = Vector((0, 0, 1.2)) - cam.location
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()


def make_light(scene, rng):
    light = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", type="SUN"))
    light.data.energy = rng.uniform(2, 5)
    light.rotation_euler = (math.radians(rng.uniform(30, 70)), 0,
                            math.radians(rng.uniform(0, 360)))
    scene.collection.objects.link(light)


def add_skin(scene, arm):
    """One cylinder per bone, bound to that bone (vertex group + Armature modifier)."""
    for bone in arm.data.bones:
        mid = (bone.head_local + bone.tail_local) / 2
        bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=bone.length, location=mid)
        seg = bpy.context.active_object
        seg.name = f"skin_{bone.name}"
        vg = seg.vertex_groups.new(name=bone.name)
        vg.add([v.index for v in seg.data.vertices], 1.0, "REPLACE")
        mod = seg.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        seg.parent = arm
        mat = bpy.data.materials.new(f"mat_{bone.name}")
        mat.diffuse_color = (0.9, 0.5, 0.2, 1) if bone.name == "fore" else (0.2, 0.5, 0.9, 1)
        seg.data.materials.append(mat)


def set_video_output(scene, path):
    img = scene.render.image_settings
    if hasattr(img, "media_type"):      # Blender 5.0+
        img.media_type = "VIDEO"
    img.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.fps = 24
    scene.render.resolution_x, scene.render.resolution_y = 320, 240
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.filepath = str(path)


def main():
    args = parse_args()
    rng = random.Random(args.seed)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    scene = reset_scene()
    arm = make_arm(scene)
    wave(arm, scene)
    add_skin(scene, arm)
    make_camera(scene, rng)
    make_light(scene, rng)
    set_video_output(scene, out / f"wave_seed{args.seed}_")
    bpy.ops.render.render(animation=True)


main()