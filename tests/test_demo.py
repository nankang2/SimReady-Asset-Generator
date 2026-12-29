"""The demo's pure-Python contracts: no GPU, Pillow, Blender or Isaac required."""
import copy
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from demo.presentation import DURATIONS, MODES, experiment, subtitles
from generate_demo import check_baseline_hashes, digest, snapshot


class DemoTests(unittest.TestCase):
    def fixture(self):
        manifest = {"seed": 42, "assets": [{"file": "cabinet_0000.usda", "status": "exported"}]}
        records = [{"mode": mode, "status": "passed" if mode != "baseline" else "failed",
                    "diagnostics": [{"unit": "m", "opening": {"overshoot": .003, "final_error": .0002}},
                                    {"unit": "rad", "opening": {"overshoot": 1, "final_error": 1}}]}
                   for mode in MODES]
        comparison = {"assets": {"cabinet_0000.usda": records},
                      "runs": [{"mode": r["mode"], "counts": {r["status"]: 1},
                                "pass_rate": float(r["status"] == "passed")} for r in records]}
        return manifest, comparison

    def test_metrics(self):
        a, b = self.fixture()
        rates = experiment(a, b)
        self.assertEqual([r["passed"] for r in rates], [0, 1, 1])
        self.assertEqual(rates[0]["trials"], 1)
        self.assertAlmostEqual(rates[0]["max_overshoot_mm"], 3)
        self.assertAlmostEqual(rates[0]["max_error_mm"], .2)

    def test_reject_mismatched_assets(self):
        a, b = self.fixture()
        b["assets"]["extra.usda"] = []
        with self.assertRaises(ValueError):
            experiment(a, b)

    def test_reject_counts_and_nonfinite(self):
        a, b = self.fixture()
        bad = copy.deepcopy(b)
        bad["runs"][0]["pass_rate"] = 1
        with self.assertRaises(ValueError):
            experiment(a, bad)
        bad = copy.deepcopy(b)
        bad["assets"]["cabinet_0000.usda"][0]["diagnostics"][0]["opening"]["overshoot"] = float("nan")
        with self.assertRaises(ValueError):
            experiment(a, bad)

    def test_subtitles_duration_and_status(self):
        self.assertEqual(sum(DURATIONS), 90)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "test.srt"
            subtitles(p, True)
            self.assertIn("00:01:30,000", p.read_text())
            self.assertIn("skipped", p.read_text())
            subtitles(p, False, False)
            self.assertIn("FAIL", p.read_text())

    def test_original_hashes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            asset = root / "cabinet_0000.usda"
            asset.write_text("USD")
            self.assertIsNone(check_baseline_hashes(root, snapshot(root), [asset.name]))
            with (root / "baseline_hashes.csv").open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["Path", "Hash"])
                w.writeheader()
                w.writerow({"Path": "D:\\data\\cabinet_0000.usda", "Hash": digest(asset).upper()})
            self.assertTrue(check_baseline_hashes(root, snapshot(root), [asset.name]))
            asset.write_text("changed")
            with self.assertRaises(ValueError):
                check_baseline_hashes(root, snapshot(root), [asset.name])


if __name__ == "__main__":
    unittest.main()
