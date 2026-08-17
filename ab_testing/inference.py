"""Industry-standard ITT estimators for the prespecified KPI family."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

from .config import ExperimentConfig
from .metrics import METRICS


def _relative_lift(control: float, treatment: float) -> float:
    return (treatment - control) / control if control else float("nan")


def _wilson(successes: int, total: int, alpha: float) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    z = stats.norm.ppf(1 - alpha / 2)
    p = successes / total
    denominator = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / denominator
    return center - half, center + half


def binary_difference(control: pd.DataFrame, treatment: pd.DataFrame, column: str, alpha: float) -> dict[str, object]:
    """Two-proportion z-test with a Newcombe-style difference interval."""
    x_c, n_c = int(control[column].sum()), len(control)
    x_t, n_t = int(treatment[column].sum()), len(treatment)
    p_c, p_t = x_c / n_c, x_t / n_t
    pooled = (x_c + x_t) / (n_c + n_t)
    null_se = math.sqrt(pooled * (1 - pooled) * (1 / n_c + 1 / n_t))
    z_score = (p_t - p_c) / null_se if null_se else 0.0
    p_value = float(2 * stats.norm.sf(abs(z_score))) if null_se else 1.0
    c_low, c_high = _wilson(x_c, n_c, alpha)
    t_low, t_high = _wilson(x_t, n_t, alpha)
    return {
        "test": "two_proportion_z_test_with_newcombe_ci",
        "n_control": n_c,
        "n_treatment": n_t,
        "control_value": p_c,
        "treatment_value": p_t,
        "absolute_effect": p_t - p_c,
        "relative_lift": _relative_lift(p_c, p_t),
        "ci_low": p_t - p_c - math.sqrt((p_t - t_low) ** 2 + (c_high - p_c) ** 2),
        "ci_high": p_t - p_c + math.sqrt((t_high - p_t) ** 2 + (p_c - c_low) ** 2),
        "p_value": p_value,
    }


def mean_difference(
    control: pd.DataFrame,
    treatment: pd.DataFrame,
    column: str,
    alpha: float,
    iterations: int,
    seed: int,
) -> dict[str, object]:
    """Welch test with a user-level percentile bootstrap confidence interval."""
    c = control[column].to_numpy(dtype=float)
    t = treatment[column].to_numpy(dtype=float)
    statistic, p_value = stats.ttest_ind(t, c, equal_var=False)
    rng = np.random.default_rng(seed)
    differences = np.empty(iterations)
    for index in range(iterations):
        differences[index] = rng.choice(t, len(t), replace=True).mean() - rng.choice(c, len(c), replace=True).mean()
    low, high = np.quantile(differences, [alpha / 2, 1 - alpha / 2])
    p_c, p_t = float(c.mean()), float(t.mean())
    return {
        "test": "welch_t_test_with_user_bootstrap_ci",
        "n_control": len(c),
        "n_treatment": len(t),
        "control_value": p_c,
        "treatment_value": p_t,
        "absolute_effect": p_t - p_c,
        "relative_lift": _relative_lift(p_c, p_t),
        "ci_low": float(low),
        "ci_high": float(high),
        "p_value": float(p_value),
        "welch_statistic": float(statistic),
        "bootstrap_iterations": iterations,
    }


def ratio_difference(
    control: pd.DataFrame,
    treatment: pd.DataFrame,
    numerator: str,
    denominator: str,
    alpha: float,
) -> dict[str, object]:
    """Ratio-of-sums estimator using user-clustered influence-function variance."""
    def estimate(group: pd.DataFrame) -> tuple[float, float]:
        num = group[numerator].to_numpy(dtype=float)
        den = group[denominator].to_numpy(dtype=float)
        mean_den = float(den.mean())
        if mean_den == 0:
            raise ValueError(f"Zero aggregate denominator for {denominator}")
        ratio = float(num.mean() / mean_den)
        influence = (num - ratio * den) / mean_den
        variance_of_mean = float(np.var(influence, ddof=1) / len(group))
        return ratio, variance_of_mean

    p_c, var_c = estimate(control)
    p_t, var_t = estimate(treatment)
    effect = p_t - p_c
    se = math.sqrt(var_c + var_t)
    z = effect / se if se else 0.0
    p_value = float(2 * stats.norm.sf(abs(z))) if se else 1.0
    critical = stats.norm.ppf(1 - alpha / 2)
    return {
        "test": "user_clustered_delta_method",
        "n_control": len(control),
        "n_treatment": len(treatment),
        "control_value": p_c,
        "treatment_value": p_t,
        "absolute_effect": effect,
        "relative_lift": _relative_lift(p_c, p_t),
        "ci_low": effect - critical * se,
        "ci_high": effect + critical * se,
        "p_value": p_value,
        "standard_error": se,
    }


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm family-wise error correction, preserving original KPI order."""
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values), dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        candidate = min(1.0, (len(p_values) - rank) * p_values[index])
        running = max(running, candidate)
        adjusted[index] = running
    return adjusted.tolist()


def analyze_experiment(frame: pd.DataFrame, config: ExperimentConfig) -> pd.DataFrame:
    """Run the frozen ITT analysis and apply Holm only to secondary KPIs."""
    control = frame[frame["variant_name"] == config.control_variant]
    treatment = frame[frame["variant_name"] == config.treatment_variant]
    metric_names = [config.primary_kpi, *config.secondary_kpis]
    results: list[dict[str, object]] = []
    for offset, metric_name in enumerate(metric_names):
        spec = METRICS[metric_name]
        if spec.kind == "binary":
            result = binary_difference(control, treatment, spec.numerator, config.alpha)
        elif spec.kind == "mean":
            result = mean_difference(
                control,
                treatment,
                spec.numerator,
                config.alpha,
                config.bootstrap_iterations,
                config.random_seed + offset,
            )
        else:
            result = ratio_difference(control, treatment, spec.numerator, str(spec.denominator), config.alpha)
        result.update(
            {
                "metric": metric_name,
                "metric_type": spec.kind,
                "is_primary": metric_name == config.primary_kpi,
                "alpha": config.alpha,
                "raw_significant": result["p_value"] < config.alpha,
            }
        )
        results.append(result)

    secondary_indexes = [index for index, row in enumerate(results) if not row["is_primary"]]
    adjusted = holm_adjust([float(results[index]["p_value"]) for index in secondary_indexes])
    for index, adjusted_p in zip(secondary_indexes, adjusted):
        results[index]["adjusted_p_value"] = adjusted_p
        results[index]["significant_after_holm"] = adjusted_p < config.alpha
    results[0]["adjusted_p_value"] = results[0]["p_value"]
    results[0]["significant_after_holm"] = results[0]["raw_significant"]
    return pd.DataFrame(results)


def primary_decision(results: pd.DataFrame, config: ExperimentConfig) -> dict[str, object]:
    """Apply the prespecified statistical plus practical-significance rule."""
    row = results.loc[results["metric"] == config.primary_kpi].iloc[0]
    statistically_positive = bool(row["p_value"] < config.alpha and row["ci_low"] > 0)
    practically_large = bool(row["absolute_effect"] >= config.mde_absolute)
    if statistically_positive and practically_large:
        decision = "launch_candidate"
        reason = "Primary KPI is statistically positive and meets the prespecified MDE."
    elif statistically_positive and not practically_large:
        decision = "do_not_launch_on_current_rule"
        reason = "Primary KPI is statistically positive but the observed effect is smaller than the prespecified MDE."
    elif row["ci_high"] >= config.mde_absolute:
        decision = "consider_larger_experiment"
        reason = "The confidence interval still includes the economically meaningful effect, so uncertainty remains decision-relevant."
    else:
        decision = "do_not_launch"
        reason = "The primary result does not establish a meaningful positive effect."
    return {
        "decision": decision,
        "reason": reason,
        "statistically_positive": statistically_positive,
        "meets_mde": practically_large,
        "observed_effect": float(row["absolute_effect"]),
        "mde_absolute": config.mde_absolute,
        "ci_low": float(row["ci_low"]),
        "ci_high": float(row["ci_high"]),
    }
