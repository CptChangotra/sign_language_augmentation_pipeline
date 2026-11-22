"""Pure Python I/O utilities for labels CSV and JSON pose definitions.

Zero `bpy` imports: fully testable outside Blender.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Union

from src.augment.params import Sample


def write_labels_csv(samples: List[Sample], output_path: Union[str, Path]) -> Path:
    """Write sample metadata into a CSV labels file.

    Args:
        samples: List of Sample dataclass instances.
        output_path: Path to target CSV file.

    Returns:
        Resolved Path of written file.
    """
    path = Path(output_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    if not samples:
        path.write_text("", encoding="utf-8")
        return path

    fieldnames = list(samples[0].to_dict().keys())

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for sample in samples:
            writer.writerow(sample.to_dict())

    return path


def read_labels_csv(input_path: Union[str, Path]) -> List[Dict[str, str]]:
    """Read a labels CSV file into a list of row dictionaries.

    Args:
        input_path: Path to the CSV file.

    Returns:
        List of row dicts.
    """
    path = Path(input_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Labels file does not exist: {path}")

    with open(path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def load_pose_json(json_path: Union[str, Path]) -> Dict[str, Any]:
    """Load and validate an animation pose specification from JSON.

    Expected JSON schema:
    {
      "label": "wave",
      "base_frames": 60,
      "keyframes": [
        {"frame": 1, "bones": {"fore": [0.0, 0.0, 0.0]}},
        {"frame": 30, "bones": {"fore": [1.047, 0.0, 0.0]}},
        {"frame": 60, "bones": {"fore": [0.0, 0.0, 0.0]}}
      ]
    }

    Args:
        json_path: Path to pose JSON file.

    Returns:
        Validated dictionary containing pose data.

    Raises:
        ValueError: If JSON schema or content is invalid.
        FileNotFoundError: If file does not exist.
    """
    path = Path(json_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Pose JSON file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("Root of pose JSON must be an object/dict")

    if "keyframes" not in data or not isinstance(data["keyframes"], list):
        raise ValueError("Pose JSON must contain a 'keyframes' list")

    if len(data["keyframes"]) == 0:
        raise ValueError("'keyframes' list cannot be empty")

    for idx, kf in enumerate(data["keyframes"]):
        if not isinstance(kf, dict):
            raise ValueError(f"Keyframe at index {idx} must be a dictionary")
        if "frame" not in kf or not isinstance(kf["frame"], (int, float)):
            raise ValueError(f"Keyframe {idx} missing valid 'frame' number")
        if "bones" not in kf or not isinstance(kf["bones"], dict):
            raise ValueError(f"Keyframe {idx} missing 'bones' dictionary")
        for bone_name, angles in kf["bones"].items():
            if not isinstance(angles, (list, tuple)) or len(angles) != 3:
                raise ValueError(
                    f"Bone '{bone_name}' in keyframe {idx} must have 3 rotation angles [x, y, z]"
                )

    return data


def save_pose_json(pose_data: Dict[str, Any], json_path: Union[str, Path]) -> Path:
    """Save pose data to a JSON file.

    Args:
        pose_data: Validated pose dictionary.
        json_path: Target path.

    Returns:
        Path of written JSON file.
    """
    path = Path(json_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pose_data, f, indent=2)
    return path
