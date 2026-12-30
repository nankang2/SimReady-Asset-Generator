"""The demo's pure-Python contracts: no GPU, Pillow, Blender or Isaac required."""
import copy
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from demo.presentation import DURATIONS, MODES, experiment, runtime_label, subtitles
from generate_demo import check_baseline_hashes, digest, reuse_isaac_capture, snapshot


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

    def test_runtime_label_uses_real_status(self):
        self.assertIn("PASS", runtime_label(True))
        self.assertIn("FAIL", runtime_label(False))
        self.assertIn("not real time", runtime_label(True))
        with self.assertRaises(ValueError):
            runtime_label(None)

    def test_reuse_isaac_capture_checks_asset_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            old, new = Path(d) / "old", Path(d) / "new"
            for folder in (old, new):
                (folder / "blender").mkdir(parents=True)
                (folder / "isaac").mkdir()
                (folder / "blender" / "demo_cabinet.usda").write_text("same demo USD")
            (old / "demo_manifest.json").write_text(json.dumps(
                {"runtime_validation_passed": True, "status": "complete"}))
            (old / "isaac" / "isaac_capture.json").write_text(json.dumps(
                {"frames": 2, "mode": "adaptive"}))
            report = old / "isaac" / "isaac_report.json"
            report.write_text(json.dumps({"validation": {"passed": True},
                                          "experiment": {"mode": "adaptive"}}))
            for i in range(2):
                (old / "isaac" / f"isaac_{i:06d}.png").write_bytes(b"test fixture")
            # This test covers file provenance and copying, not real image quality.
            with patch("generate_demo.verify_isaac_frames") as verify:
                reuse_isaac_capture(old, new)
                verify.assert_called_once_with(old, 2)
                self.assertEqual((new / "isaac" / report.name).read_bytes(), report.read_bytes())
                report.write_text(json.dumps({"validation": {"passed": False},
                                              "experiment": {"mode": "adaptive"}}))
                with self.assertRaises(ValueError):
                    reuse_isaac_capture(old, new)
            (new / "blender" / "demo_cabinet.usda").write_text("different asset")
            with self.assertRaisesRegex(ValueError, "different demo USD"):
                reuse_isaac_capture(old, new)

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
