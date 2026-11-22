"""Unit tests for CSV labels writing/reading and JSON pose parsing (pure Python)."""

import tempfile
import unittest
from pathlib import Path

from src.augment.io import (
    load_pose_json,
    read_labels_csv,
    save_pose_json,
    write_labels_csv,
)
from src.augment.params import generate_dataset_manifest


class TestIO(unittest.TestCase):
    """Test suite for I/O operations and data validation."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_csv_roundtrip(self):
        """Verify writing and reading labels.csv preserves all samples and fields."""
        manifest = generate_dataset_manifest(num_samples=5, seed=77)
        csv_file = self.temp_path / "labels.csv"

        written_path = write_labels_csv(manifest, csv_file)
        self.assertTrue(written_path.is_file())

        rows = read_labels_csv(csv_file)
        self.assertEqual(len(rows), 5)

        for idx, row in enumerate(rows):
            sample = manifest[idx]
            self.assertEqual(int(row["sample_id"]), sample.sample_id)
            self.assertEqual(int(row["seed"]), sample.seed)
            self.assertEqual(row["label"], sample.label)
            self.assertEqual(row["video_file"], sample.video_file)
            self.assertAlmostEqual(float(row["cam_x"]), sample.cam_x, places=4)
            self.assertAlmostEqual(float(row["speed"]), sample.speed, places=3)
            self.assertAlmostEqual(float(row["avatar_scale"]), sample.avatar_scale, places=3)

    def test_json_pose_valid(self):
        """Verify valid JSON pose schema parses correctly."""
        pose_dict = {
            "label": "wave",
            "fps": 24,
            "base_frames": 48,
            "keyframes": [
                {"frame": 1, "bones": {"fore": [0.0, 0.0, 0.0]}},
                {"frame": 24, "bones": {"fore": [0.8, 0.0, 0.0]}},
                {"frame": 48, "bones": {"fore": [0.0, 0.0, 0.0]}},
            ],
        }
        json_file = self.temp_path / "test_pose.json"
        save_pose_json(pose_dict, json_file)

        loaded = load_pose_json(json_file)
        self.assertEqual(loaded["label"], "wave")
        self.assertEqual(len(loaded["keyframes"]), 3)

    def test_json_pose_invalid_schema(self):
        """Verify malformed JSON pose schemas raise descriptive ValueError."""
        # Missing keyframes
        bad_json_1 = self.temp_path / "bad1.json"
        bad_json_1.write_text('{"label": "wave"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            load_pose_json(bad_json_1)

        # Empty keyframes
        bad_json_2 = self.temp_path / "bad2.json"
        bad_json_2.write_text('{"keyframes": []}', encoding="utf-8")
        with self.assertRaises(ValueError):
            load_pose_json(bad_json_2)

        # Wrong bone angle dimension (must be 3)
        bad_json_3 = self.temp_path / "bad3.json"
        bad_json_3.write_text(
            '{"keyframes": [{"frame": 1, "bones": {"fore": [0.0, 1.0]}}]}',
            encoding="utf-8",
        )
        with self.assertRaises(ValueError):
            load_pose_json(bad_json_3)


if __name__ == "__main__":
    unittest.main()
