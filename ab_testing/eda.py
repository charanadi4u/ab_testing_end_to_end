"""Exploratory analysis that respects the randomized-user grain."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ExperimentConfig
from .metrics import variant_kpi_table


def descriptive_tables(frame: pd.DataFrame, config: ExperimentConfig) -> dict[str, pd.DataFrame]:
    """Produce compact tables for missingness, distributions, daily traffic, and KPIs."""
    metric_names = [config.primary_kpi, *config.secondary_kpis]
    numeric_columns = ["sessions", "impressions", "clicks", "add_to_carts", "purchases", "revenue"]
    missing = (
        frame.isna().sum().rename("missing_count").to_frame().assign(missing_share=lambda x: x["missing_count"] / len(frame))
    )
    distributions = frame.groupby("variant_name")[numeric_columns].agg(
        ["count", "mean", "std", "median", lambda series: series.quantile(0.95), "max"]
    )
    distributions.columns = [f"{column}_{stat if isinstance(stat, str) else 'p95'}" for column, stat in distributions.columns]
    distributions = distributions.reset_index()

    daily = (
        frame.groupby(["assignment_date", "variant_name"])
        .agg(
            assigned_users=("subject_key", "nunique"),
            exposed_users=("exposed", "sum"),
            atc_users=("has_atc", "sum"),
            purchases=("purchases", "sum"),
            revenue=("revenue", "sum"),
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
        )
        .reset_index()
    )
    daily["add_to_cart_rate"] = daily["atc_users"] / daily["assigned_users"]
    daily["click_through_rate"] = np.divide(
        daily["clicks"], daily["impressions"], out=np.zeros(len(daily), dtype=float), where=daily["impressions"] != 0
    )

    segment = (
        frame.groupby(["device_type", "acquisition_channel", "variant_name"])
        .agg(users=("subject_key", "nunique"), atc_rate=("has_atc", "mean"), revenue_per_user=("revenue", "mean"))
        .reset_index()
    )
    zeros = []
    for column in ["impressions", "clicks", "add_to_carts", "purchases", "revenue"]:
        for variant, group in frame.groupby("variant_name"):
            zeros.append({"variant_name": variant, "column": column, "zero_share": float((group[column] == 0).mean())})
    return {
        "kpi_by_variant": variant_kpi_table(frame, metric_names),
        "missingness": missing.reset_index(names="column"),
        "numeric_distributions": distributions,
        "daily_metrics": daily,
        "segment_summary_exploratory": segment,
        "zero_inflation": pd.DataFrame(zeros),
    }
