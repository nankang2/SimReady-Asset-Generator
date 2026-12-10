# Run from repository root: python -m unittest discover -s tests
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "mass", Path(__file__).resolve().parents[1] / "simready" / "mass.py")
mass = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mass)


class MassTests(unittest.TestCase):
    def test_single_box(self):
        m, c, I = mass.integrate_boxes([((0, 0, 0), (2, 3, 4), 10)])
        self.assertAlmostEqual(m, 240)
        self.assertEqual(c, [1, 1.5, 2])
        for i, expected in enumerate([500, 400, 260]):
            self.assertAlmostEqual(I[4*i], expected)

    def test_overlap(self):
        m, c, I = mass.integrate_boxes([
            ((0, 0, 0), (2, 1, 1), 1),
            ((1, 0, 0), (3, 1, 1), 1)])
        self.assertAlmostEqual(m, 3)
        self.assertEqual(c, [1.5, .5, .5])

    def test_mixed_density(self):
        m, c, I = mass.integrate_boxes([
            ((0, 0, 0), (1, 1, 1), 1),
            ((1, 0, 0), (2, 1, 1), 3)])
        self.assertAlmostEqual(m, 4)
        self.assertAlmostEqual(c[0], 1.25)
        self.assertAlmostEqual(I[4], 4/6 + .75)

    def test_off_diagonal(self):
        m, c, I = mass.integrate_boxes([
            ((0, 0, 0), (1, 1, 1), 1),
            ((2, 2, 0), (3, 3, 1), 1)])
        self.assertAlmostEqual(I[1], -2)
        self.assertAlmostEqual(I[3], -2)


if __name__ == "__main__":
    unittest.main()
