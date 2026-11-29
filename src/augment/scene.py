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
    cam_data = bpy.data.cameras.new("AugCamera")                    # blueprint for the camera
    cam_data.lens = 50.0  # standard 50mm focal length              # adjusting the blueprint
    cam_obj = bpy.data.objects.new("AugCamera", cam_data)           # camera comes to life
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cam_obj.location = sample.cam_location

    # Track center of avatar adjusted for scale
    look_target = Vector((0.0, 0.0, target_offset_z * sample.avatar_scale))         # keep in frame
    direction = look_target - cam_obj.location                                      # camera -> target
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()          # lock the directions for the camera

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
        bg_node.inputs[0].default_value = sample.bg_color                   # color
        bg_node.inputs[1].default_value = 1.0                               # strengths

    return world


def apply_avatar_scale(arm_obj: bpy.types.Object, scale: float) -> None:
    """Scale the armature uniformly to simulate signer morphology differences.

    Args:
        arm_obj: Armature object.
        scale: Scale factor (e.g. 0.85 to 1.15).
    """
    arm_obj.scale = (scale, scale, scale)


def setup_floor(
    scene: bpy.types.Scene,
    grid_size: int = 12,
    tile_size: float = 1.0,
) -> bpy.types.Object:
    """Builds a chessboard floor plane at z=0.

    Args:
        scene: Target scene.
        grid_size: Number of tiles along each axis.
        tile_size: Side length of each square tile in meters.

    Returns:
        Floor bpy.types.Object.
    """
    half = (grid_size * tile_size) / 2.0
    verts = [
        (c * tile_size - half, r * tile_size - half, 0.0)           # align to center
        for r in range(grid_size + 1)
        for c in range(grid_size + 1)
    ]

    stride = grid_size + 1
    faces = []
    mat_indices = []

    # create chess vertices
    for r in range(grid_size):
        for c in range(grid_size):
            # vertices
            # stride++ -> (X, Y+1)
            v0 = r * stride + c                                     # bottom left
            v1 = v0 + 1                                             # bottom right
            v2 = v1 + stride                                        # top right
            v3 = v0 + stride                                        # top left
            faces.append((v0, v1, v2, v3))                          # F
            mat_indices.append((r + c) % 2)

    mesh = bpy.data.meshes.new("FloorMesh")
    mesh.from_pydata(verts, [], faces)                              # create mesh from the vertices map we made
    for poly, mat_idx in zip(mesh.polygons, mat_indices):
        poly.material_index = mat_idx                               # assign colour index

    mat_light = bpy.data.materials.new("FloorLight")
    mat_light.diffuse_color = (0.78, 0.78, 0.78, 1.0)
    mat_dark = bpy.data.materials.new("FloorDark")
    mat_dark.diffuse_color = (0.22, 0.22, 0.25, 1.0)
    mesh.materials.append(mat_light)                                # materials[0] = white
    mesh.materials.append(mat_dark)                                 # materials[1] = dark

    floor_obj = bpy.data.objects.new("Floor", mesh)
    scene.collection.objects.link(floor_obj)
    return floor_obj
