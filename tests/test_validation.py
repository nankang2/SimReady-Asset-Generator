import unittest
from simulation.validation import validate_motion

class MotionTests(unittest.TestCase):
    def run_case(self, opening, closing):
        return validate_motion(["A","B"], {"A":(-.2,0),"B":(-.2,0)},
                               [-.1,0], opening, closing, set(), 0)
    def test_pass(self):
        self.assertTrue(all(c["passed"] for c in self.run_case([[0,0],[-.1,0]], [[-.1,0],[0,0]])))
    def test_transient(self):
        checks=self.run_case([[0,0],[-.05,-.005],[-.1,0]], [[-.1,0],[0,0]])
        self.assertTrue(any(c["metric"]=="uncommanded_joint_displacement" and not c["passed"] for c in checks))
    def test_limit(self):
        self.assertTrue(any(c["metric"]=="joint_limit_violation" and not c["passed"] for c in self.run_case([[0,0],[-.21,0],[-.1,0]], [[-.1,0],[0,0]])))
    def test_target(self):
        self.assertTrue(any(c["metric"]=="target_position_error" and not c["passed"] for c in self.run_case([[0,0],[-.08,0]], [[-.08,0],[0,0]])))
    def test_close(self):
        self.assertTrue(any(c["metric"]=="return_to_zero_error" and not c["passed"] for c in self.run_case([[0,0],[-.1,0]], [[-.1,0],[-.01,0]])))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.run_case([[float("nan"),0]], [[0,0]])
