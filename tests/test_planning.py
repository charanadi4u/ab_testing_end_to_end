import unittest

from ab_testing.planning import fixed_horizon_duration, two_proportion_sample_size


class PlanningTests(unittest.TestCase):
    def test_sample_size_is_positive_and_even_total(self) -> None:
        plan = two_proportion_sample_size(0.13, 0.02, 0.05, 0.80)
        self.assertGreater(plan.required_n_per_arm, 0)
        self.assertEqual(plan.required_total, 2 * plan.required_n_per_arm)

    def test_duration_respects_minimum_and_full_weeks(self) -> None:
        plan = fixed_horizon_duration(7000, 500, 14, 7, True)
        self.assertGreaterEqual(plan.rounded_experiment_days, 14)
        self.assertEqual(plan.rounded_experiment_days % 7, 0)
        self.assertEqual(plan.total_calendar_days_until_mature, plan.rounded_experiment_days + 7)


if __name__ == "__main__":
    unittest.main()
