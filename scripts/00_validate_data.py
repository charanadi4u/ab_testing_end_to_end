"""Validate schema, row grain, assignment, funnel, and revenue consistency."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.config import load_config
from ab_testing.data import assert_analysis_ready, audit_data, load_experiment_data
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    audit = audit_data(load_experiment_data(DEFAULT_DATA), config)
    print(json.dumps(audit.to_dict(), indent=2))
    assert_analysis_ready(audit)


if __name__ == "__main__":
    main()
