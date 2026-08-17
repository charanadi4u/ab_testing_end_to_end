"""Run SRM, pre-treatment balance, A/A, and CUPED/DiD suitability checks."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.config import load_config
from ab_testing.data import load_experiment_data
from ab_testing.diagnostics import aa_test, assess_adjustment_suitability, categorical_balance, srm_test
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    frame = load_experiment_data(DEFAULT_DATA)
    balance = categorical_balance(frame, ["device_type", "acquisition_channel"])
    path = DEFAULT_OUTPUT / "tables" / "pretreatment_balance.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    balance.to_csv(path, index=False)
    output = {
        "srm": srm_test(frame, config.control_allocation, config.srm_alpha),
        "aa_test": aa_test(frame, config.assignment_salt, config.alpha),
        "max_abs_smd": float(balance["abs_smd"].max()),
        "adjustments": [item.to_dict() for item in assess_adjustment_suitability(frame)],
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
