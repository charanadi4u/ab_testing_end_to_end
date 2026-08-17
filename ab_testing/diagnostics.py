"""SRM, covariate balance, A/A, CUPED, and DiD diagnostics."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .assignment import assign_variant


@dataclass(frozen=True)
class AdjustmentSuitability:
    method: str
    applicable: bool
    reason: str
    required_columns: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def srm_test(frame: pd.DataFrame, expected_control_share: float = 0.5, alpha: float = 0.001) -> dict[str, object]:
    """Chi-square goodness-of-fit test against the planned allocation."""
    control = int(frame["is_control"].sum())
    total = len(frame)
    observed = np.array([control, total - control], dtype=float)
    expected = np.array([total * expected_control_share, total * (1 - expected_control_share)], dtype=float)
    statistic = float(((observed - expected) ** 2 / expected).sum())
    p_value = float(stats.chi2.sf(statistic, df=1))
    return {
        "test": "chi_square_goodness_of_fit",
        "alpha": alpha,
        "chi_square": statistic,
        "p_value": p_value,
        "status": "mismatch" if p_value < alpha else "no_mismatch_detected",
        "observed_control": int(observed[0]),
        "observed_treatment": int(observed[1]),
        "expected_control": float(expected[0]),
        "expected_treatment": float(expected[1]),
    }


def categorical_balance(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Compare pre-treatment category proportions; report maximum absolute SMD."""
    rows: list[dict[str, object]] = []
    control = frame[frame["is_control"] == 1]
    treatment = frame[frame["is_control"] == 0]
    for column in columns:
        levels = sorted(set(frame[column].dropna().astype(str)))
        for level in levels:
            p_c = float((control[column].astype(str) == level).mean())
            p_t = float((treatment[column].astype(str) == level).mean())
            pooled = (p_c + p_t) / 2
            denominator = math.sqrt(pooled * (1 - pooled)) if 0 < pooled < 1 else 0.0
            smd = (p_t - p_c) / denominator if denominator else 0.0
            rows.append(
                {
                    "covariate": column,
                    "level": level,
                    "control_share": p_c,
                    "treatment_share": p_t,
                    "standardized_mean_difference": smd,
                    "abs_smd": abs(smd),
                    "flag_abs_smd_ge_0_10": abs(smd) >= 0.10,
                }
            )
    return pd.DataFrame(rows)


def aa_test(frame: pd.DataFrame, salt: str, alpha: float = 0.05) -> dict[str, object]:
    """Re-split the original control users to exercise the analysis pipeline as A/A."""
    source = frame[frame["is_control"] == 1].copy()
    source["aa_arm"] = source["subject_key"].map(lambda key: assign_variant(str(key), f"{salt}:aa", 0.5))
    a = source[source["aa_arm"] == "control"]["has_atc"].to_numpy(dtype=float)
    b = source[source["aa_arm"] == "treatment"]["has_atc"].to_numpy(dtype=float)
    p_a, p_b = float(a.mean()), float(b.mean())
    pooled = float((a.sum() + b.sum()) / (len(a) + len(b)))
    se = math.sqrt(pooled * (1 - pooled) * (1 / len(a) + 1 / len(b)))
    z = (p_b - p_a) / se if se else 0.0
    p_value = float(2 * stats.norm.sf(abs(z))) if se else 1.0
    return {
        "source_population": "original_control_only",
        "n_a": len(a),
        "n_b": len(b),
        "rate_a": p_a,
        "rate_b": p_b,
        "absolute_difference": p_b - p_a,
        "p_value": p_value,
        "alpha": alpha,
        "status": "unexpected_difference" if p_value < alpha else "no_difference_detected",
        "interpretation": "An A/A pass checks the pipeline but does not prove perfect randomization.",
    }


def assess_adjustment_suitability(frame: pd.DataFrame) -> list[AdjustmentSuitability]:
    """Prevent invalid use of post-treatment fields as variance-reduction covariates."""
    cuped_candidates = ("pre_period_atc_rate", "pre_period_orders", "pre_period_revenue")
    cuped_found = tuple(column for column in cuped_candidates if column in frame.columns)
    did_required = ("subject_key", "variant_name", "period", "outcome")
    did_found = all(column in frame.columns for column in did_required)
    return [
        AdjustmentSuitability(
            method="CUPED",
            applicable=bool(cuped_found),
            reason=(
                f"Available genuine pre-treatment covariate(s): {cuped_found}."
                if cuped_found
                else "No genuine pre-period outcome is present. Post-assignment impressions/clicks/ATCs must not be used."
            ),
            required_columns=cuped_candidates,
        ),
        AdjustmentSuitability(
            method="Difference-in-Differences",
            applicable=did_found,
            reason=(
                "Longitudinal pre/post outcome structure is available."
                if did_found
                else "The file has one post-assignment row per user, not repeated pre/post outcomes; parallel trends cannot be assessed."
            ),
            required_columns=did_required,
        ),
    ]


def apply_cuped(outcome: pd.Series, pre_treatment_covariate: pd.Series) -> tuple[pd.Series, dict[str, float]]:
    """Apply CUPED only to a caller-certified pre-treatment covariate."""
    y = outcome.astype(float)
    x = pre_treatment_covariate.astype(float)
    if len(y) != len(x) or x.var(ddof=1) == 0:
        raise ValueError("CUPED requires aligned rows and a nonconstant pre-treatment covariate")
    theta = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1))
    adjusted = y - theta * (x - x.mean())
    variance_reduction = 1 - float(adjusted.var(ddof=1) / y.var(ddof=1)) if y.var(ddof=1) else 0.0
    return adjusted, {"theta": theta, "variance_reduction": variance_reduction}


def did_two_period(
    frame: pd.DataFrame,
    outcome: str,
    treatment: str,
    post: str,
) -> dict[str, float]:
    """Two-period DiD point estimate; caller must establish parallel-trends credibility."""
    means = frame.groupby([treatment, post])[outcome].mean()
    needed = [(0, 0), (0, 1), (1, 0), (1, 1)]
    if any(key not in means.index for key in needed):
        raise ValueError("DiD requires control/treatment observations in both pre and post periods")
    control_change = float(means.loc[(0, 1)] - means.loc[(0, 0)])
    treatment_change = float(means.loc[(1, 1)] - means.loc[(1, 0)])
    return {
        "control_change": control_change,
        "treatment_change": treatment_change,
        "did_estimate": treatment_change - control_change,
    }
