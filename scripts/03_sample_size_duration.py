"""Calculate binary-primary sample size and fixed-horizon duration."""

import json
import sys
from pathlib import Path
from typing import cast

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from ab_testing.config import load_config
from ab_testing.data import audit_data, load_experiment_data
from ab_testing.metrics import aggregate_metric
from ab_testing.planning import fixed_horizon_duration, two_proportion_sample_size
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    frame = load_experiment_data(DEFAULT_DATA)
    audit = audit_data(frame, config)
    control = cast(pd.DataFrame, frame[frame["variant_name"] == config.control_variant])
    plan = two_proportion_sample_size(
        aggregate_metric(control, config.primary_kpi),
        config.mde_absolute,
        config.alpha,
        config.power,
        config.alternative,
    )
    duration = fixed_horizon_duration(
        plan.required_total,
        len(frame) / audit.assignment_days,
        config.minimum_duration_days,
        config.outcome_window_days,
        config.duration_round_to_full_weeks,
    )
    print(json.dumps({"sample_size": plan.to_dict(), "duration": duration.to_dict()}, indent=2))
    print("NOTE: Replace the synthetic baseline and traffic proxy with production pre-experiment history.")


if __name__ == "__main__":
    main()
