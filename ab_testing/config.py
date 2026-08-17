"""Typed experiment protocol loaded from a version-controlled JSON file."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExperimentConfig:
    experiment_name: str
    business_decision: str
    control_variant: str
    treatment_variant: str
    randomization_unit: str
    control_allocation: float
    treatment_allocation: float
    primary_kpi: str
    secondary_kpis: tuple[str, ...]
    alpha: float
    power: float
    mde_absolute: float
    alternative: str
    stopping_rule: str
    srm_alpha: float
    minimum_duration_days: int
    duration_round_to_full_weeks: bool
    outcome_window_days: int
    assignment_salt: str
    bootstrap_iterations: int
    random_seed: int


def load_config(path: str | Path) -> ExperimentConfig:
    """Load and validate the frozen experiment protocol."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    allocation = raw["allocation"]
    if abs(float(allocation["control"]) + float(allocation["treatment"]) - 1.0) > 1e-12:
        raise ValueError("Control and treatment allocations must sum to 1")
    if not 0 < float(raw["alpha"]) < 1:
        raise ValueError("alpha must be between 0 and 1")
    if not 0 < float(raw["power"]) < 1:
        raise ValueError("power must be between 0 and 1")
    if float(raw["mde_absolute"]) <= 0:
        raise ValueError("mde_absolute must be positive")
    return ExperimentConfig(
        experiment_name=raw["experiment_name"],
        business_decision=raw["business_decision"],
        control_variant=raw["control_variant"],
        treatment_variant=raw["treatment_variant"],
        randomization_unit=raw["randomization_unit"],
        control_allocation=float(allocation["control"]),
        treatment_allocation=float(allocation["treatment"]),
        primary_kpi=raw["primary_kpi"],
        secondary_kpis=tuple(raw["secondary_kpis"]),
        alpha=float(raw["alpha"]),
        power=float(raw["power"]),
        mde_absolute=float(raw["mde_absolute"]),
        alternative=raw["alternative"],
        stopping_rule=raw["stopping_rule"],
        srm_alpha=float(raw["srm_alpha"]),
        minimum_duration_days=int(raw["minimum_duration_days"]),
        duration_round_to_full_weeks=bool(raw["duration_round_to_full_weeks"]),
        outcome_window_days=int(raw["outcome_window_days"]),
        assignment_salt=raw["assignment_salt"],
        bootstrap_iterations=int(raw["bootstrap_iterations"]),
        random_seed=int(raw["random_seed"]),
    )
