import json
import unittest
from pathlib import Path

from scaling_lab.metrics import compare, summarize
from scaling_lab.report import html_report


class TestScaling(unittest.TestCase):
    def setUp(self):
        file = Path(__file__).resolve().parents[1] / "examples" / "demo.json"
        self.data = json.loads(file.read_text(encoding="utf-8"))

    def test_matched_statistics(self):
        pairs = compare(self.data)
        row = pairs[1]
        self.assertAlmostEqual(row["speedup"], 320 / 210)
        self.assertAlmostEqual(row["sync_ms"], 15)
        self.assertAlmostEqual(row["sync_share"], 100 * 24 / 210)
        self.assertAlmostEqual(row["gap"], 0.3)
        self.assertAlmostEqual(row["epoch_s"], 210 / 8)
        self.assertAlmostEqual(row["efficiency"], 50 * 320 / 210)
        self.assertAlmostEqual(summarize(pairs)[1]["speedup"], 320 / 210)

    def test_negative_gap_is_preserved(self):
        self.assertAlmostEqual(compare(self.data)[4]["gap"], -0.2)

    def test_input_order_does_not_matter(self):
        before = compare(self.data)
        self.data["runs"].reverse()
        self.assertEqual(compare(self.data), before)

    def test_unmatched_pair(self):
        self.data["runs"].pop(0)
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            compare(self.data)

    def test_duplicate_row(self):
        self.data["runs"].append(self.data["runs"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compare(self.data)

    def test_bad_measurements(self):
        for key, value in (("train_s", 0), ("train_s", float("nan")), ("sync_s", -1),
                           ("sync_s", 400), ("accuracy_pct", 121), ("workers", True)):
            with self.subTest(field=key, value=value):
                data = dict(self.data)
                data["runs"] = [dict(row) for row in data["runs"]]
                data["runs"][1][key] = value
                with self.assertRaises(ValueError):
                    compare(data)

    def test_refuse_extra_metadata(self):
        self.data["runs"][0]["name"] = "example"
        with self.assertRaisesRegex(ValueError, "extra fields"):
            compare(self.data)

    def test_single_worker_sync_is_zero(self):
        self.data["runs"][0]["sync_s"] = 3
        with self.assertRaisesRegex(ValueError, "zero collective"):
            compare(self.data)

    def test_offline_demo_label(self):
        pairs = compare(self.data)
        page = html_report(self.data, pairs, summarize(pairs))
        self.assertIn("Synthetic example", page)
        self.assertNotIn("<script", page)
        self.assertNotIn("https:", page)
        self.assertEqual(page.count("<tr>"), 10)


if __name__ == "__main__":
    unittest.main()
