"""Frozen KPI definitions and user-level/aggregate calculation helpers."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class MetricDefinition:
    name: str
    kind: str
    numerator: str
    denominator: str | None
    test: str


METRICS: dict[str, MetricDefinition] = {
    "add_to_cart_rate": MetricDefinition("add_to_cart_rate", "binary", "has_atc", None, "two_proportion_z"),
    "revenue_per_user": MetricDefinition(
        "revenue_per_user", "mean", "revenue", None, "welch_t_plus_bootstrap_ci"
    ),
    "orders_per_user": MetricDefinition(
        "orders_per_user", "mean", "purchases", None, "welch_t_plus_bootstrap_ci"
    ),
    "click_through_rate": MetricDefinition(
        "click_through_rate", "ratio", "clicks", "impressions", "user_clustered_delta_method"
    ),
}


def aggregate_metric(frame: pd.DataFrame, metric_name: str) -> float:
    """Calculate a KPI at the randomized-user level using its frozen denominator."""
    spec = METRICS[metric_name]
    if frame.empty:
        return float("nan")
    if spec.kind in {"binary", "mean"}:
        return float(frame[spec.numerator].mean())
    denominator = float(frame[spec.denominator].sum())
    return float(frame[spec.numerator].sum() / denominator) if denominator else float("nan")


def variant_kpi_table(frame: pd.DataFrame, metric_names: list[str]) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for variant, group in frame.groupby("variant_name", sort=False):
        row: dict[str, object] = {"variant_name": variant, "assigned_users": len(group)}
        row.update({name: aggregate_metric(group, name) for name in metric_names})
        rows.append(row)
    return pd.DataFrame(rows)
