"""Blender render configuration and headless video rendering.

Handles Workbench engine settings, resolution, and FFMPEG MP4 output
compatible with Blender 5.2 LTS.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Tuple

import bpy
from src.augment.params import Sample


def configure_workbench_engine(
    scene: bpy.types.Scene,
    resolution: Tuple[int, int] = (320, 240),
    fps: int = 24,
) -> None:
    """Configure fast Workbench render engine for pipeline augmentation.

    Args:
        scene: Target scene.
        resolution: (width, height) in pixels.
        fps: Frames per second.
    """
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    # Ensure material colors are rendered by Workbench
    scene.display.shading.color_type = "MATERIAL"


def render_video_sample(
    scene: bpy.types.Scene,
    output_dir: Path,
    sample: Sample,
    frame_start: int,
    frame_end: int,
) -> Path:
    """Render an animation clip to an MP4 video file.

    Blender 5.2 LTS requires setting `image_settings.media_type = 'VIDEO'`
    before assigning `file_format = 'FFMPEG'`.

    Blender appends the frame range to the render filepath. This function
    normalizes the file so it matches `sample.video_file` exactly.

    Args:
        scene: Configured scene.
        output_dir: Directory where the video should be saved.
        sample: Current sample metadata.
        frame_start: First frame to render.
        frame_end: Last frame to render.

    Returns:
        Path to the finalized MP4 file.
    """
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    scene.frame_start = frame_start
    scene.frame_end = frame_end

    img_settings = scene.render.image_settings

    # Blender 5.x LTS API requirement
    if hasattr(img_settings, "media_type"):
        img_settings.media_type = "VIDEO"

    img_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"

    # Temporary stem for Blender's native render output
    temp_stem = output_dir / f"_tmp_{sample.sample_id:04d}_"
    scene.render.filepath = str(temp_stem)

    # Render animation headlessly
    bpy.ops.render.render(animation=True)

    # Locate generated output file (Blender appends e.g. 0001-0060.mp4)
    target_file = output_dir / sample.video_file
    generated_files = list(output_dir.glob(f"_tmp_{sample.sample_id:04d}_*.mp4"))

    if generated_files:
        raw_file = generated_files[0]
        if target_file.exists():
            target_file.unlink()
        shutil.move(str(raw_file), str(target_file))
        return target_file

    # Fallback check if exact filepath was used
    if temp_stem.with_suffix(".mp4").exists():
        shutil.move(str(temp_stem.with_suffix(".mp4")), str(target_file))
        return target_file

    raise RuntimeError(
        f"Blender failed to produce expected MP4 file for sample {sample.sample_id} at {temp_stem}"
    )
