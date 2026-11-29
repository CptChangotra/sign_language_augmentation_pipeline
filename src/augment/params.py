"""Pure Python parameter sampling and dataclass definitions.

Zero `bpy` imports: fully testable with standard Python and pytest.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class Sample:
    """Immutable representation of one augmented synthetic training sample."""

    sample_id: int
    seed: int
    label: str
    video_file: str

    # Camera parameters
    cam_x: float
    cam_y: float
    cam_z: float
    cam_angle_rad: float
    cam_distance: float
    cam_height: float

    # Lighting parameters
    light_energy: float
    light_pitch_deg: float
    light_yaw_deg: float
    light_color_r: float
    light_color_g: float
    light_color_b: float

    # Background world color (RGBA)
    bg_color_r: float
    bg_color_g: float
    bg_color_b: float

    # Avatar & Motion variations
    avatar_scale: float
    speed: float

    @property
    def cam_location(self) -> Tuple[float, float, float]:
        """Camera coordinates as (x, y, z)."""
        return (self.cam_x, self.cam_y, self.cam_z)

    @property
    def light_color(self) -> Tuple[float, float, float]:
        """Sunlight color as (R, G, B)."""
        return (self.light_color_r, self.light_color_g, self.light_color_b)

    @property
    def bg_color(self) -> Tuple[float, float, float, float]:
        """World background color as (R, G, B, A)."""
        return (self.bg_color_r, self.bg_color_g, self.bg_color_b, 1.0)

    def to_dict(self) -> Dict[str, Any]:
        """Convert sample to dictionary for CSV serialization."""
        return asdict(self)


def sample_parameters(
    sample_id: int,
    rng: random.Random,
    base_seed: int,
    label: str = "wave",
) -> Sample:
    """Sample one parameter configuration deterministically from a seeded RNG.

    Args:
        sample_id: Sequential index of the sample.
        rng: Seeded random.Random instance (never use global random).
        base_seed: The master pipeline seed for record keeping.
        label: Semantic class label of the gesture.

    Returns:
        Sample dataclass instance with all physical parameters.
    """
    # 1. Camera orbit around avatar: wide azimuth angle (+-80 deg), distance, elevation
    cam_angle_rad = round(rng.uniform(-1.4, 1.4), 4)
    cam_distance = round(rng.uniform(5.5, 9.5), 4)
    cam_height = round(rng.uniform(1.0, 3.2), 4)

    # Convert cylindrical coords to Cartesian (assuming avatar centered at origin)
    cam_x = round(cam_distance * math.sin(cam_angle_rad), 4)
    cam_y = round(-cam_distance * math.cos(cam_angle_rad), 4)
    cam_z = round(cam_height, 4)

    # 2. Lighting: energy strength, directional orientation, color tint
    light_energy = round(rng.uniform(2.0, 5.0), 3)
    light_pitch_deg = round(rng.uniform(30.0, 70.0), 2)
    light_yaw_deg = round(rng.uniform(0.0, 360.0), 2)
    light_color_r = round(rng.uniform(0.92, 1.0), 3)
    light_color_g = round(rng.uniform(0.90, 1.0), 3)
    light_color_b = round(rng.uniform(0.85, 0.98), 3)

    # 3. Background studio backdrop hue
    bg_color_r = round(rng.uniform(0.05, 0.22), 3)
    bg_color_g = round(rng.uniform(0.05, 0.22), 3)
    bg_color_b = round(rng.uniform(0.08, 0.32), 3)

    # 4. Morphology and Kinematics
    avatar_scale = round(rng.uniform(0.85, 1.15), 3)
    speed = round(rng.uniform(0.75, 1.15), 3)

    video_file = f"sample_{sample_id:04d}.mp4"

    return Sample(
        sample_id=sample_id,
        seed=base_seed,
        label=label,
        video_file=video_file,
        cam_x=cam_x,
        cam_y=cam_y,
        cam_z=cam_z,
        cam_angle_rad=cam_angle_rad,
        cam_distance=cam_distance,
        cam_height=cam_height,
        light_energy=light_energy,
        light_pitch_deg=light_pitch_deg,
        light_yaw_deg=light_yaw_deg,
        light_color_r=light_color_r,
        light_color_g=light_color_g,
        light_color_b=light_color_b,
        bg_color_r=bg_color_r,
        bg_color_g=bg_color_g,
        bg_color_b=bg_color_b,
        avatar_scale=avatar_scale,
        speed=speed,
    )


def generate_dataset_manifest(
    num_samples: int,
    seed: int,
    label: str = "wave",
) -> List[Sample]:
    """Generate an entire deterministic manifest of augmented samples.

    Args:
        num_samples: Total number of samples to generate.
        seed: Master random seed.
        label: Label name.

    Returns:
        List of Sample objects.
    """
    rng = random.Random(seed)
    return [
        sample_parameters(sample_id=i, rng=rng, base_seed=seed, label=label)
        for i in range(num_samples)
    ]
