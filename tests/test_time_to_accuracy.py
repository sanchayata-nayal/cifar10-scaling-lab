import json
import unittest
from pathlib import Path

from scaling_lab.time_to_accuracy import Hit, compare, first_hit


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        demo = Path(__file__).resolve().parents[1] / "examples" / "checkpoints.json"
        self.data = json.loads(demo.read_text(encoding="utf-8"))

    def test_first_hit_counts_equality_and_survives_a_dip(self):
        self.assertEqual(first_hit([[1, 65], [3, 70], [4, 69]], 70), Hit(2, 3.0))

    def test_miss_does_not_become_a_final_time(self):
        self.assertIsNone(first_hit([[2, 67], [5, 68]], 70))

    def test_no_extrapolation_when_nobody_reaches_target(self):
        report = compare(self.data, 99)
        self.assertIn("0/3 comparable", report)
        self.assertNotIn("0.000x", report)

    def test_synthetic_example(self):
        report = compare(self.data, 70)
        self.assertIn("SYNTHETIC", report)
        self.assertIn("1.333x", report)
        self.assertIn("0.867x", report)
        self.assertIn("2/3 comparable | 1 faster | 0 tied | 1 slower", report)
        self.assertIn("not reached", report)

    def test_bad_values_and_thresholds(self):
        for value in [False, float("inf"), float("nan"), -1, 101, "2", None]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    first_hit([[1, value]], 70)
                with self.assertRaises(ValueError):
                    first_hit([[1, 30]], value)

    def test_validate_times_even_after_first_hit(self):
        for points in [[], [[0, 71]], [[1, 71], [1, 75]], [[2, 71], [1, 75]],
                       [[1, 71], [float("nan"), 75]], [[1, 72], [3]]]:
            with self.subTest(points=points), self.assertRaises(ValueError):
                first_hit(points, 70)

    def test_missing_and_duplicate_pairs(self):
        lost = self.data["runs"].pop()
        with self.assertRaisesRegex(ValueError, "match all seeds"):
            compare(self.data, 70)
        self.data["runs"].extend([lost, lost])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            compare(self.data, 70)

    def test_incomplete_run(self):
        self.data["runs"][0]["checkpoints"].pop()
        with self.assertRaisesRegex(ValueError, "checkpoints"):
            compare(self.data, 70)

    def test_baseline_required(self):
        self.data["runs"] = [r for r in self.data["runs"] if r["workers"] > 1]
        with self.assertRaisesRegex(ValueError, "one worker"):
            compare(self.data, 70)

    def test_tie_and_reverse_order(self):
        a, b = self.data["runs"][:2]
        b["checkpoints"] = a["checkpoints"]
        self.data["runs"] = [b, a]
        self.assertIn("1 tied", compare(self.data, 70))


if __name__ == "__main__":
    unittest.main()
