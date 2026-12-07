"""Armature generation, cylinder skin mesh binding, and animation keyframing.

Bridges skeletal hierarchies and mesh deformations with speed-scaled keyframing.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

import bpy
from src.augment.params import Sample


def build_armature(scene: bpy.types.Scene) -> bpy.types.Object:
    """Build a 3-bone kinematic chain: upper arm, forearm, hand.

    Edit bones define skeletal rest geometry. After switching to OBJECT mode,
    the structure is evaluated into pose bones for animation.

    Args:
        scene: Target scene.

    Returns:
        Armature bpy.types.Object.
    """
    arm_data = bpy.data.armatures.new("SignArmData")                # skeleton to build on
    arm_obj = bpy.data.objects.new("SignArm", arm_data)
    scene.collection.objects.link(arm_obj)                          # now added to scene

    bpy.context.view_layer.objects.active = arm_obj                 # clicked on it
    arm_obj.select_set(True)                                        # selected -- you can have multiple selected (shift + click) but only one active at a time.

    # 1. Edit Mode: construct bone hierarchy
    bpy.ops.object.mode_set(mode="EDIT")                            # hit tab, switched to edit mode
    eb = arm_data.edit_bones                                        # eb is an alias. time and sanity saver. one dot rule in SE-Lab

    # Bone 1: upper arm (parallel to floor, extending out from right shoulder)
    upper = eb.new("upper")
    upper.head = (-0.06, 0.0, 1.25)
    upper.tail = (0.45, 0.0, 1.25)

    # Bone 2: forearm (vertical from elbow)
    fore = eb.new("fore")
    fore.head = (0.45, 0.0, 1.25)
    fore.tail = (0.45, 0.0, 1.75)
    fore.parent = upper
    fore.use_connect = True

    # Bone 3: hand
    hand = eb.new("hand")
    hand.head = (0.45, 0.0, 1.75)
    hand.tail = (0.45, 0.0, 2.05)
    hand.parent = fore
    hand.use_connect = True

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def build_skin_mesh(scene: bpy.types.Scene, arm_obj: bpy.types.Object) -> list[bpy.types.Object]:
    """Generate visual cylinder geometry for each bone and bind via Armature modifier.

    Bones themselves are never rendered by Blender cameras. We must attach
    renderable mesh geometry bound via vertex groups named exactly as the bones.

    Args:
        scene: Target scene.
        arm_obj: Armature object.

    Returns:
        List of created skin mesh objects.
    """
    skin_objects = []

    palette = {
        "upper": (0.22, 0.48, 0.85, 1.0),   # Blue sleeve
        "fore":  (0.85, 0.45, 0.18, 1.0),   # Orange arm
        "hand":  (0.85, 0.72, 0.55, 1.0),   # Flesh/glove
    }

    for bone in arm_obj.data.bones:
        mid = (bone.head_local + bone.tail_local) / 2.0                     # mid-point for bone
        rot = (bone.tail_local - bone.head_local).to_track_quat("Z", "Y").to_euler()
        radius = 0.09 if bone.name != "hand" else 0.07

        bpy.ops.mesh.primitive_cylinder_add(                                # shift + A, finally
            radius=radius,
            depth=bone.length,
            location=mid,
            rotation=rot,
        )
        seg = bpy.context.active_object
        seg.name = f"skin_{bone.name}"

        # 1. Vertex group mapping: name must match the bone name
        vg = seg.vertex_groups.new(name=bone.name)
        vg.add([v.index for v in seg.data.vertices], 1.0, "REPLACE")

        # 2. Armature modifier to deform mesh according to bone poses
        mod = seg.modifiers.new("ArmatureDeform", "ARMATURE")               # modifier defined
        mod.object = arm_obj                                                # assigned to arm_obj, not applied yet

        # 3. Hierarchy parenting to follow armature transforms
        seg.parent = arm_obj

        # 4. Workbench material styling
        mat = bpy.data.materials.new(f"mat_{bone.name}")
        mat.diffuse_color = palette.get(bone.name, (0.7, 0.7, 0.7, 1.0))
        seg.data.materials.append(mat)

        skin_objects.append(seg)

    # Static torso + head standing on floor (z=0) with right shoulder touching upper arm (x=0, z=1.25)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.30, 0.0, 0.70))
    torso = bpy.context.active_object
    torso.name = "body_torso"
    torso.scale = (0.48, 0.26, 1.40)
    torso.parent = arm_obj
    mat_torso = bpy.data.materials.new("mat_torso")
    mat_torso.diffuse_color = palette["upper"]
    torso.data.materials.append(mat_torso)
    skin_objects.append(torso)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=(-0.30, 0.0, 1.65))
    head = bpy.context.active_object
    head.name = "body_head"
    head.parent = arm_obj
    mat_head = bpy.data.materials.new("mat_head")
    mat_head.diffuse_color = palette["hand"]
    head.data.materials.append(mat_head)
    skin_objects.append(head)

    return skin_objects


def apply_wave_animation(                                                       # FK: micro-managing
    arm_obj: bpy.types.Object,
    scene: bpy.types.Scene,
    speed: float = 1.0,
    base_frames: int = 60,
    amplitude_deg: float = 25.0,
) -> Tuple[int, int]:
    """Apply a sign language waving gesture with speed scaling.

    Args:
        arm_obj: Armature object.
        scene: Scene to update timeline limits.
        speed: Speed multiplier (>1 faster, <1 slower).
        base_frames: Nominal duration at speed=1.0.
        amplitude_deg: Maximum forearm sweep angle in degrees.

    Returns:
        Tuple of (frame_start, frame_end).
    """
    total_frames = max(12, int(round(base_frames / speed)))
    scene.frame_start = 1
    scene.frame_end = total_frames

    # Forearm rotation
    pb_fore = arm_obj.pose.bones["fore"]
    pb_fore.rotation_mode = "XYZ"                                               # R

    # Hand wrist rotation for natural gesture
    pb_hand = arm_obj.pose.bones["hand"]                                        # R
    pb_hand.rotation_mode = "XYZ"

    f_q1 = total_frames // 4
    f_mid = total_frames // 2                                                   # half-way through the clip
    f_q3 = (3 * total_frames) // 4

    # Symmetric two-way wave: center -> +amp -> center -> -amp -> center
    wave_keys = [
        (1, 0.0),
        (f_q1, amplitude_deg),
        (f_mid, 0.0),
        (f_q3, -amplitude_deg),
        (total_frames, 0.0),
    ]

    for frame, deg in wave_keys:
        pb_fore.rotation_euler = (0, 0, math.radians(deg))
        pb_fore.keyframe_insert(data_path="rotation_euler", frame=frame)

        pb_hand.rotation_euler = (0, 0, math.radians(deg * 0.5))
        pb_hand.keyframe_insert(data_path="rotation_euler", frame=frame)

    return (1, total_frames)                                                    # bounds defined for the renderer


def apply_json_animation(
    arm_obj: bpy.types.Object,
    scene: bpy.types.Scene,
    pose_data: Dict[str, Any],
    speed: float = 1.0,
) -> Tuple[int, int]:
    """Apply pose animation defined in a JSON file, scaling frame times by speed.

    Args:
        arm_obj: Armature object.
        scene: Scene to update timeline limits.
        pose_data: Validated pose dictionary (from io.load_pose_json).
        speed: Speed multiplier.

    Returns:
        Tuple of (frame_start, frame_end).
    """
    keyframes = pose_data["keyframes"]
    scaled_frames = []                                                                              # scaled_frames[keyframe] = (frame_number, rotation data)

    for kf in keyframes:
        nominal_f = kf["frame"]
        # Rescale frame index
        scaled_f = max(1, int(round(1 + (nominal_f - 1) / speed)))                                  # adjust frames to given speed
        scaled_frames.append((scaled_f, kf["bones"]))

    # Sort by frame index
    scaled_frames.sort(key=lambda x: x[0])

    f_start = scaled_frames[0][0]
    f_end = max(f_start + 1, scaled_frames[-1][0])

    scene.frame_start = f_start
    scene.frame_end = f_end

    for f, bones_dict in scaled_frames:
        for bone_name, angles in bones_dict.items():
            if bone_name in arm_obj.pose.bones:
                pb = arm_obj.pose.bones[bone_name]                                                  # 1 dot rule, get this bone and apply R
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (float(angles[0]), float(angles[1]), float(angles[2]))
                pb.keyframe_insert(data_path="rotation_euler", frame=f)

    return (f_start, f_end)


def apply_ik_reach_animation(                                                                       # IK: locations set, blender decides
    arm_obj: bpy.types.Object,
    scene: bpy.types.Scene,
    speed: float = 1.0,
    base_frames: int = 72,
) -> Tuple[int, int]:
    """Animate using an IK target and bake into bone keyframes (Section 10 MMS mechanism).

    Demonstrates "inflection in miniature":
    1. Create empty object as IK target.
    2. Keyframe target moving on a reaching arc.
    3. Add IK constraint to the forearm bone ('fore') with chain_count=1 (upper arm stays FK).
    4. Bake evaluated kinematic poses into bone keyframes via `bpy.ops.nla.bake`.
    5. Clear constraints and remove target empty: motion lives in bone keyframes.

    Args:
        arm_obj: Armature object.
        scene: Active scene.
        speed: Speed multiplier.
        base_frames: Nominal gesture duration.

    Returns:
        Tuple of (frame_start, frame_end).
    """
    total_frames = max(12, int(round(base_frames / speed)))
    scene.frame_start = 1
    scene.frame_end = total_frames

    f_q1 = total_frames // 4
    f_mid = total_frames // 2
    f_q3 = (3 * total_frames) // 4

    # FK for the upper arm, so it stays stiff
    pb_upper = arm_obj.pose.bones["upper"]
    pb_upper.rotation_mode = "XYZ"
    for frame, deg in [(1, 0.0), (f_q1, 8.0), (f_mid, 0.0), (f_q3, -8.0), (total_frames, 0.0)]:
        pb_upper.rotation_euler = (math.radians(deg), 0, 0)
        pb_upper.keyframe_insert(data_path="rotation_euler", frame=frame)

    # IK target for the wrist rotation
    target = bpy.data.objects.new("IK_Target", None)                                            # target empty template to define IK
    target.empty_display_type = "SPHERE"
    scene.collection.objects.link(target)

    # Keyframes for wrist rotation (straight in X-Z plane, y=0.0)
    wrist_arc = [
        (1, (0.45, 0.0, 1.75)),
        (f_q1, (0.65, 0.0, 1.71)),
        (f_mid, (0.45, 0.0, 1.75)),
        (f_q3, (0.25, 0.0, 1.71)),
        (total_frames, (0.45, 0.0, 1.75)),
    ]
    for frame, loc in wrist_arc:
        target.location = loc
        target.keyframe_insert(data_path="location", frame=frame)

    # 4. Add IK constraint on 'fore' (tail = wrist), chain_count=1 so upper stays FK
    pb_fore = arm_obj.pose.bones["fore"]
    ik_constraint = pb_fore.constraints.new("IK")                                               # create new IK constraint
    ik_constraint.target = target                                                               # set target template on wrist (not applied yet)
    ik_constraint.chain_count = 1

    # 4. Bake constraint into bone keyframes (tested for Blender 5.x)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")                                                        # switch to pose mode
    bpy.ops.nla.bake(                                                                           # let blender do it now
        frame_start=1,
        frame_end=total_frames,
        only_selected=False,
        visual_keying=True,                                                                     # record it all
        clear_constraints=True,                                                                 # needed for line 283
        use_current_action=True,
        bake_types={"POSE"},
    )
    bpy.ops.object.mode_set(mode="OBJECT")

    # 5. Remove target empty to verify independent baked motion
    bpy.data.objects.remove(target, do_unlink=True)

    return (1, total_frames)


def apply_animation(
    arm_obj: bpy.types.Object,
    scene: bpy.types.Scene,
    sample: Sample,
    pose_data: Optional[Dict[str, Any]] = None,
    gesture_mode: str = "wave",
) -> Tuple[int, int]:
    """Unified entry point to apply motion (JSON driven, algorithmic wave, or IK reach bake)."""
    if pose_data:
        return apply_json_animation(arm_obj, scene, pose_data, speed=sample.speed)
    if gesture_mode == "ik":
        return apply_ik_reach_animation(arm_obj, scene, speed=sample.speed)
    return apply_wave_animation(arm_obj, scene, speed=sample.speed)
