import unittest
from src.analysis.utilization_review import rounding_bounds

class ReviewTests(unittest.TestCase):
    def test_target_rounding_sensitivity(self):
        for g,c,u in [(558,576,96.7),(537,588,91.5),(541,588,92.2),(571,596,96.0),(544,598,90.8)]:
            self.assertTrue(rounding_bounds(g,c,u)[2])
    def test_historical_residual_not_rounding(self):
        self.assertFalse(rounding_bounds(509,520,98.8)[2])
        self.assertAlmostEqual(509/520*100-98.8,-.9153846153846104)
