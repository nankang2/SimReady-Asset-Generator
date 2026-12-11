import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

sample = load("randomization", "simready/randomization.py").sample_configs
layout = load("layout", "simready/layout.py").calculate_layout
classify = load("validate_batch", "scripts/validate_batch.py").classify

class BatchTests(unittest.TestCase):
    def test_reproducibility(self):
        self.assertEqual(sample(20,42,layout), sample(20,42,layout))
    def test_seed_variation(self):
        self.assertNotEqual(sample(20,42,layout), sample(20,43,layout))
    def test_valid_layouts(self):
        configs = sample(100,42,layout)
        self.assertEqual(len(configs),100)
        for c in configs:
            layout(SimpleNamespace(**c))
            self.assertTrue(.001 <= c["clearance"] <= .006)
            self.assertTrue(0 <= c["drawer_count"] <= 6)
    def test_invalid_count(self):
        with self.assertRaises(ValueError):
            sample(0,42,layout)
    def test_rejection_budget(self):
        def reject(s):
            raise ValueError("invalid")
        with self.assertRaises(RuntimeError):
            sample(1,42,reject)
    def test_classify(self):
        for value, status in [(True,"passed"),(False,"failed")]:
            self.assertEqual(classify({"validation":{"checks":[{"passed":value}],"passed":value}}),status)
    def test_invalid_report(self):
        for checks, passed in [([],True),([{"passed":False}],True),([{"passed":1}],True)]:
            with self.assertRaises(ValueError):
                classify({"validation":{"checks":checks,"passed":passed}})
