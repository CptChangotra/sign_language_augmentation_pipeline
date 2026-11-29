"""Pipeline orchestrator and command-line interface.

Connects parameter sampling, scene setup, animation, rendering, and CSV labeling.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Optional

from src.augment.animate import apply_animation, build_armature, build_skin_mesh
from src.augment.io import load_pose_json, write_labels_csv
from src.augment.params import generate_dataset_manifest
from src.augment.render import configure_workbench_engine, render_video_sample
from src.augment.scene import (
    apply_avatar_scale,
    reset_scene,
    setup_background,
    setup_camera,
    setup_floor,
    setup_light,
)


def parse_cli_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Parse command line arguments passed after Blender's '--' separator.

    Args:
        argv: List of arguments. If None, extracts everything after '--' in sys.argv.

    Returns:
        Parsed argparse.Namespace.
    """
    if argv is None:
        if "--" in sys.argv:
            argv = sys.argv[sys.argv.index("--") + 1 :]
        else:
            argv = sys.argv[1:]

    parser = argparse.ArgumentParser(
        description="Sign Language Synthetic Augmentation Mini-Pipeline",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--num-samples",
        "-n",
        type=int,
        default=5,
        help="Number of augmented video samples to generate",
    )
    parser.add_argument(
        "--seed",
        "-s",
        type=int,
        default=42,
        help="Master random seed for full reproducibility",
    )
    parser.add_argument(
        "--out",
        "-o",
        type=str,
        default="out/dataset",
        help="Output directory for rendered MP4 clips and labels.csv",
    )
    parser.add_argument(
        "--resolution",
        type=str,
        default="320x240",
        help="Video resolution in WIDTHxHEIGHT format",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=24,
        help="Frames per second for output videos",
    )
    parser.add_argument(
        "--pose-json",
        type=str,
        default=None,
        help="Optional path to custom pose keyframes JSON (Project 3 spec)",
    )
    parser.add_argument(
        "--label",
        type=str,
        default="wave",
        help="Semantic gesture label name",
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["wave", "ik"],
        default="wave",
        help="Animation generator mode: 'wave' (direct FK keyframes) or 'ik' (IK target arc + NLA bake)",
    )

    return parser.parse_args(argv)


def run_pipeline(args: argparse.Namespace) -> Path:
    """Run the complete batch generation and rendering pipeline.

    Args:
        args: Parsed CLI namespace.

    Returns:
        Path to generated labels.csv.
    """
    start_time = time.time()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Parse resolution
    try:
        res_w, res_h = map(int, args.resolution.lower().split("x"))
    except Exception:
        res_w, res_h = 320, 240

    # Load optional custom pose JSON
    pose_data = None
    if args.pose_json:
        pose_data = load_pose_json(args.pose_json)
        print(f"[Pipeline] Loaded custom JSON pose from: {args.pose_json}")

    # 1. Deterministic pure-Python manifest generation
    print(f"[Pipeline] Generating manifest: {args.num_samples} samples (seed={args.seed})...")
    manifest = generate_dataset_manifest(
        num_samples=args.num_samples,
        seed=args.seed,
        label=args.label,
    )

    # 2. Sequential headless rendering in Blender
    print(f"[Pipeline] Rendering videos to: {out_dir}")
    for idx, sample in enumerate(manifest, start=1):
        sample_start = time.time()

        # Step A: Reset to clean scene
        scene = reset_scene()

        # Step B: Build skeletal armature and bound skin meshes
        arm = build_armature(scene)
        build_skin_mesh(scene, arm)
        apply_avatar_scale(arm, sample.avatar_scale)

        # Step C: Apply animation (speed-scaled)
        f_start, f_end = apply_animation(
            arm, scene, sample, pose_data=pose_data, gesture_mode=args.mode
        )

        # Step D: Configure camera, lighting, floor, and world backdrop
        setup_floor(scene)
        setup_camera(scene, sample)
        setup_light(scene, sample)
        setup_background(scene, sample)

        # Step E: Configure Workbench render engine
        configure_workbench_engine(scene, resolution=(res_w, res_h), fps=args.fps)

        # Step F: Render MP4 video
        video_path = render_video_sample(
            scene=scene,
            output_dir=out_dir,
            sample=sample,
            frame_start=f_start,
            frame_end=f_end,
        )

        sample_elapsed = time.time() - sample_start
        print(
            f"  [{idx}/{args.num_samples}] Rendered {video_path.name} "
            f"({f_end - f_start + 1} frames, speed={sample.speed:.2f}x, scale={sample.avatar_scale:.2f}) "
            f"in {sample_elapsed:.2f}s"
        )

    # 3. Write metadata labels.csv
    csv_path = out_dir / "labels.csv"
    write_labels_csv(manifest, csv_path)
    print(f"[Pipeline] Successfully saved metadata manifest: {csv_path}")

    total_elapsed = time.time() - start_time
    print(
        f"[Pipeline] Completed {args.num_samples} samples in {total_elapsed:.2f}s "
        f"({total_elapsed / max(1, args.num_samples):.2f}s/sample)."
    )
    return csv_path


def main() -> None:
    args = parse_cli_args()
    run_pipeline(args)


if __name__ == "__main__":
    main()
