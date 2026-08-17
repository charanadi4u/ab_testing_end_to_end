import unittest

import pandas as pd

from ab_testing.diagnostics import apply_cuped, did_two_period
from ab_testing.inference import binary_difference, holm_adjust


class StatisticsTests(unittest.TestCase):
    def test_binary_difference_direction(self) -> None:
        control = pd.DataFrame({"has_atc": [0] * 80 + [1] * 20})
        treatment = pd.DataFrame({"has_atc": [0] * 70 + [1] * 30})
        result = binary_difference(control, treatment, "has_atc", 0.05)
        self.assertAlmostEqual(result["absolute_effect"], 0.10)
        self.assertGreater(result["relative_lift"], 0)

    def test_holm_is_not_smaller_than_raw_p(self) -> None:
        raw = [0.01, 0.04, 0.20]
        adjusted = holm_adjust(raw)
        self.assertTrue(all(a >= p for a, p in zip(adjusted, raw)))

    def test_cuped_preserves_mean(self) -> None:
        outcome = pd.Series([1.0, 2.0, 4.0, 8.0])
        covariate = pd.Series([1.0, 1.5, 3.5, 7.5])
        adjusted, diagnostics = apply_cuped(outcome, covariate)
        self.assertAlmostEqual(float(adjusted.mean()), float(outcome.mean()))
        self.assertIn("theta", diagnostics)

    def test_did_point_estimate(self) -> None:
        frame = pd.DataFrame(
            {
                "treated": [0, 0, 1, 1],
                "post": [0, 1, 0, 1],
                "outcome": [10.0, 12.0, 11.0, 16.0],
            }
        )
        result = did_two_period(frame, "outcome", "treated", "post")
        self.assertAlmostEqual(result["did_estimate"], 3.0)


if __name__ == "__main__":
    unittest.main()
