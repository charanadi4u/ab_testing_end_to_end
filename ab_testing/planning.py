"""Prospective sample-size and fixed-horizon duration planning."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from scipy.stats import norm


@dataclass(frozen=True)
class SampleSizePlan:
    baseline_rate: float
    target_rate: float
    mde_absolute: float
    alpha: float
    power: float
    alternative: str
    raw_n_per_arm: float
    required_n_per_arm: int
    required_total: int
    attrition_rate: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class DurationPlan:
    required_total: int
    eligible_users_per_day: float
    raw_days: int
    minimum_duration_days: int
    rounded_experiment_days: int
    outcome_window_days: int
    total_calendar_days_until_mature: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def two_proportion_sample_size(
    baseline_rate: float,
    mde_absolute: float,
    alpha: float = 0.05,
    power: float = 0.80,
    alternative: str = "two-sided",
    attrition_rate: float = 0.0,
) -> SampleSizePlan:
    """Normal-approximation planning formula for equal-allocation binary outcomes."""
    target_rate = baseline_rate + mde_absolute
    if not (0 < baseline_rate < 1 and 0 < target_rate < 1):
        raise ValueError("Baseline and target rates must be between 0 and 1")
    if not 0 <= attrition_rate < 1:
        raise ValueError("attrition_rate must be in [0, 1)")
    alpha_tail = alpha / 2 if alternative == "two-sided" else alpha
    z_alpha = norm.ppf(1 - alpha_tail)
    z_power = norm.ppf(power)
    pooled = (baseline_rate + target_rate) / 2
    numerator = (
        z_alpha * math.sqrt(2 * pooled * (1 - pooled))
        + z_power * math.sqrt(baseline_rate * (1 - baseline_rate) + target_rate * (1 - target_rate))
    ) ** 2
    raw = numerator / (mde_absolute**2)
    adjusted = math.ceil(raw / (1 - attrition_rate))
    return SampleSizePlan(
        baseline_rate=baseline_rate,
        target_rate=target_rate,
        mde_absolute=mde_absolute,
        alpha=alpha,
        power=power,
        alternative=alternative,
        raw_n_per_arm=raw,
        required_n_per_arm=adjusted,
        required_total=2 * adjusted,
        attrition_rate=attrition_rate,
    )


def fixed_horizon_duration(
    required_total: int,
    eligible_users_per_day: float,
    minimum_duration_days: int,
    outcome_window_days: int,
    round_to_full_weeks: bool = True,
) -> DurationPlan:
    """Convert sample size into runtime, preserving complete weekly cycles."""
    if eligible_users_per_day <= 0:
        raise ValueError("eligible_users_per_day must be positive")
    raw_days = math.ceil(required_total / eligible_users_per_day)
    experiment_days = max(raw_days, minimum_duration_days)
    if round_to_full_weeks:
        experiment_days = math.ceil(experiment_days / 7) * 7
    return DurationPlan(
        required_total=required_total,
        eligible_users_per_day=eligible_users_per_day,
        raw_days=raw_days,
        minimum_duration_days=minimum_duration_days,
        rounded_experiment_days=experiment_days,
        outcome_window_days=outcome_window_days,
        total_calendar_days_until_mature=experiment_days + outcome_window_days,
    )
