import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"simulation"))
from dynamics import linear_gains, trajectory

class DynamicsTests(unittest.TestCase):
    def test_gains(self):
        self.assertEqual(linear_gains(10), (640,160))
    def test_invalid_mass(self):
        with self.assertRaises(ValueError):
            linear_gains(0)
    def test_overshoot(self):
        r=trajectory([0,-1.2,-1,-1],[1,1,1],-1,.01)
        self.assertAlmostEqual(r["overshoot"],.2)
        self.assertEqual(r["settling_time_s"],2)
        self.assertEqual(r["identical_tail_samples"],2)
    def test_unsettled(self):
        self.assertIsNone(trajectory([0,.8,.8],[1,1],1,.01)["settling_time_s"])
    def test_initial_settled(self):
        self.assertEqual(trajectory([1,1],[1],1,.01)["settling_time_s"],0)
    def test_invalid_samples(self):
        with self.assertRaises(ValueError):
            trajectory([0,1],[0],1,.01)
