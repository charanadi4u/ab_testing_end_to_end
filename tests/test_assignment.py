import unittest

import pandas as pd

from ab_testing.assignment import assign_variant, create_assignment_table


class AssignmentTests(unittest.TestCase):
    def test_assignment_is_stable(self) -> None:
        first = assign_variant("user_123", "experiment-v1")
        self.assertEqual(first, assign_variant("user_123", "experiment-v1"))

    def test_assignment_has_one_row_per_subject(self) -> None:
        result = create_assignment_table(pd.Series(["a", "a", "b"]), "salt")
        self.assertEqual(len(result), 2)
        self.assertEqual(result["subject_key"].nunique(), 2)


if __name__ == "__main__":
    unittest.main()
