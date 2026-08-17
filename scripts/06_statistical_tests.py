"""Run primary and multiplicity-corrected secondary ITT tests."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.config import load_config
from ab_testing.data import load_experiment_data
from ab_testing.inference import analyze_experiment, primary_decision
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    results = analyze_experiment(load_experiment_data(DEFAULT_DATA), config)
    path = DEFAULT_OUTPUT / "tables" / "statistical_results.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(path, index=False)
    print(results.to_string(index=False))
    print(primary_decision(results, config))


if __name__ == "__main__":
    main()
