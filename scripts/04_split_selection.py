"""Demonstrate deterministic user-level 50/50 assignment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from ab_testing.assignment import create_assignment_table
from ab_testing.config import load_config
from ab_testing.data import load_experiment_data
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    frame = load_experiment_data(DEFAULT_DATA)
    subjects = frame["subject_key"]
    assert isinstance(subjects, pd.Series)
    assignments = create_assignment_table(subjects, config.assignment_salt, config.control_allocation)
    path = DEFAULT_OUTPUT / "tables" / "deterministic_assignment_example.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    assignments.to_csv(path, index=False)
    print(assignments["assigned_arm"].value_counts())
    print(f"Created {path}")


if __name__ == "__main__":
    main()
