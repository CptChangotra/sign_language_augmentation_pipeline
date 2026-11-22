"""Unit tests for parameter sampling logic (pure Python)."""

import math
import random
import unittest

from src.augment.params import (
    Sample,
    generate_dataset_manifest,
    sample_parameters,
)


class TestParams(unittest.TestCase):
    """Test suite for parameter generation and reproducibility."""

    def test_sample_bounds(self):
        """Verify all sampled parameters fall strictly within physically valid ranges."""
        rng = random.Random(12345)
        for i in range(50):
            sample = sample_parameters(sample_id=i, rng=rng, base_seed=12345, label="wave")

            self.assertIsInstance(sample, Sample)
            self.assertEqual(sample.sample_id, i)
            self.assertEqual(sample.seed, 12345)
            self.assertEqual(sample.label, "wave")
            self.assertEqual(sample.video_file, f"sample_{i:04d}.mp4")

            # Camera bounds
            self.assertGreaterEqual(sample.cam_angle_rad, -0.6)
            self.assertLessEqual(sample.cam_angle_rad, 0.6)
            self.assertGreaterEqual(sample.cam_distance, 7.0)
            self.assertLessEqual(sample.cam_distance, 9.2)
            self.assertGreaterEqual(sample.cam_height, 1.2)
            self.assertLessEqual(sample.cam_height, 2.5)

            # Check geometry conversion
            expected_x = round(sample.cam_distance * math.sin(sample.cam_angle_rad), 4)
            self.assertAlmostEqual(sample.cam_x, expected_x, places=3)

            # Light bounds
            self.assertGreaterEqual(sample.light_energy, 2.0)
            self.assertLessEqual(sample.light_energy, 5.0)
            self.assertGreaterEqual(sample.light_pitch_deg, 30.0)
            self.assertLessEqual(sample.light_pitch_deg, 70.0)
            self.assertGreaterEqual(sample.light_yaw_deg, 0.0)
            self.assertLessEqual(sample.light_yaw_deg, 360.0)

            # Avatar scale & speed
            self.assertGreaterEqual(sample.avatar_scale, 0.85)
            self.assertLessEqual(sample.avatar_scale, 1.15)
            self.assertGreaterEqual(sample.speed, 0.75)
            self.assertLessEqual(sample.speed, 1.35)

    def test_reproducibility_same_seed(self):
        """Verify identical seed generates strictly identical sample parameters."""
        manifest_a = generate_dataset_manifest(num_samples=10, seed=42)
        manifest_b = generate_dataset_manifest(num_samples=10, seed=42)

        self.assertEqual(len(manifest_a), 10)
        self.assertEqual(len(manifest_b), 10)

        for sa, sb in zip(manifest_a, manifest_b):
            self.assertEqual(sa, sb)
            self.assertEqual(sa.to_dict(), sb.to_dict())

    def test_divergence_different_seeds(self):
        """Verify distinct seeds generate distinct parameter values."""
        manifest_a = generate_dataset_manifest(num_samples=5, seed=1)
        manifest_b = generate_dataset_manifest(num_samples=5, seed=2)

        differences = 0
        for sa, sb in zip(manifest_a, manifest_b):
            if sa.cam_location != sb.cam_location:
                differences += 1
        self.assertGreater(differences, 0)


if __name__ == "__main__":
    unittest.main()
