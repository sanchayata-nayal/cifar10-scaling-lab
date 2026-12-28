import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scaling_lab.__main__ import main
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

    def test_faster_tied_and_slower_by_seed(self):
        self.data["runs"][4]["train_s"] = 310
        self.data["runs"][7]["train_s"] = 331
        rows = compare(self.data)
        summary = summarize(rows)
        base, two, four = summary
        for row, expected in ((base, (0, 0, 0)), (two, (1, 1, 1)), (four, (3, 0, 0))):
            self.assertEqual((row["faster"], row["tied"], row["slower"]), expected)
        page = html_report(self.data, rows, summary)
        self.assertIn("1 faster / 1 tied / 1 slower", page)
        self.assertIn("Single-worker reference", page)

    def test_rounded_display_does_not_create_ties(self):
        self.data["runs"][1]["train_s"] = 319.99
        self.data["runs"][4]["train_s"] = 310.01
        rows = compare(self.data)
        self.assertEqual([format(rows[i]["speedup"], ".2f") for i in (1, 4)], ["1.00", "1.00"])
        two = summarize(rows)[1]
        self.assertEqual((two["faster"], two["tied"], two["slower"]), (2, 0, 1))

    def test_console_and_html_agree(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "demo.json"
        buf = io.StringIO()
        with patch("sys.argv", ["scaling_lab", str(path)]), redirect_stdout(buf):
            main()
        rows = compare(self.data)
        page = html_report(self.data, rows, summarize(rows))
        for output in (buf.getvalue(), page):
            self.assertEqual(output.count("3 faster / 0 tied / 0 slower"), 2)
            self.assertEqual(output.count("Single-worker reference"), 1)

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
