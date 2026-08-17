"""Print the frozen experiment charter and hypothesis before analysis."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.config import load_config
from scripts.common import DEFAULT_CONFIG


def main() -> None:
    config = load_config(DEFAULT_CONFIG)
    charter = {
        "business_decision": config.business_decision,
        "control": config.control_variant,
        "treatment": config.treatment_variant,
        "mechanism": "A larger ATC button should improve the probability of adding an item to cart.",
        "randomization_unit": config.randomization_unit,
        "allocation": {"control": config.control_allocation, "treatment": config.treatment_allocation},
        "primary_kpi": config.primary_kpi,
        "secondary_kpis": config.secondary_kpis,
        "H0": "treatment ATC rate - control ATC rate = 0",
        "H1": "treatment ATC rate - control ATC rate != 0",
        "alpha": config.alpha,
        "power": config.power,
        "mde_absolute": config.mde_absolute,
        "stopping_rule": config.stopping_rule,
    }
    print(json.dumps(charter, indent=2))


if __name__ == "__main__":
    main()
