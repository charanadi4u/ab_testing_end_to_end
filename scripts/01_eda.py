"""Generate EDA tables without changing or trimming the source data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.config import load_config
from ab_testing.data import load_experiment_data
from ab_testing.eda import descriptive_tables
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    tables = descriptive_tables(load_experiment_data(DEFAULT_DATA), config)
    output = DEFAULT_OUTPUT / "tables"
    output.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        path = output / f"{name}.csv"
        table.to_csv(path, index=False)
        print(f"Created {path}")


if __name__ == "__main__":
    main()
