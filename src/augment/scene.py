"""Blender scene setup: reset, camera tracking, sun light, world background, scale.

Integrates with `bpy` and `mathutils`.
"""

from __future__ import annotations

import math
from typing import Optional

import bpy
from mathutils import Vector

from src.augment.params import Sample


def reset_scene() -> bpy.types.Scene:
    """Reset Blender to a clean empty scene without default cube or lights.

    Returns:
        Active bpy.types.Scene.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_camera(
    scene: bpy.types.Scene,
    sample: Sample,
    target_offset_z: float = 1.0,
) -> bpy.types.Object:
    """Create and position camera looking at avatar center.

    In Blender, cameras look down their local -Z axis with +Y pointing up.
    We compute the look vector and convert it via `to_track_quat("-Z", "Y")`.

    Args:
        scene: Target scene.
        sample: Sample parameter set.
        target_offset_z: Vertical target point for look-at tracking.

    Returns:
        Camera bpy.types.Object.
    """
    cam_data = bpy.data.cameras.new("AugCamera")
    cam_data.lens = 50.0  # standard 50mm focal length
    cam_obj = bpy.data.objects.new("AugCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cam_obj.location = sample.cam_location

    # Track center of avatar adjusted for scale
    look_target = Vector((0.0, 0.0, target_offset_z * sample.avatar_scale))
    direction = look_target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    return cam_obj


def setup_light(scene: bpy.types.Scene, sample: Sample) -> bpy.types.Object:
    """Create sunlight object with randomized energy, color, and orientation.

    Args:
        scene: Target scene.
        sample: Sample parameter set.

    Returns:
        Light bpy.types.Object.
    """
    light_data = bpy.data.lights.new("Sun", type="SUN")
    light_data.energy = sample.light_energy
    light_data.color = sample.light_color

    light_obj = bpy.data.objects.new("Sun", light_data)
    scene.collection.objects.link(light_obj)

    light_obj.rotation_euler = (
        math.radians(sample.light_pitch_deg),
        0.0,
        math.radians(sample.light_yaw_deg),
    )
    return light_obj


def setup_background(scene: bpy.types.Scene, sample: Sample) -> bpy.types.World:
    """Configure world background color.

    In Blender 5.x, worlds have nodes enabled by default. We retrieve
    the 'Background' node and update its input color.

    Args:
        scene: Target scene.
        sample: Sample parameter set.

    Returns:
        Configured bpy.types.World.
    """
    world = bpy.data.worlds.new(f"World_{sample.sample_id}")
    scene.world = world

    if hasattr(world, "use_nodes") and not world.node_tree:
        world.use_nodes = True

    if world.node_tree and "Background" in world.node_tree.nodes:
        bg_node = world.node_tree.nodes["Background"]
        bg_node.inputs[0].default_value = sample.bg_color
        bg_node.inputs[1].default_value = 1.0

    return world


def apply_avatar_scale(arm_obj: bpy.types.Object, scale: float) -> None:
    """Scale the armature uniformly to simulate signer morphology differences.

    Args:
        arm_obj: Armature object.
        scale: Scale factor (e.g. 0.85 to 1.15).
    """
    arm_obj.scale = (scale, scale, scale)
