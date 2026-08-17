"""Reproducible EDA and experiment-result charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import ExperimentConfig

CONTROL_COLOR = "#345995"
TREATMENT_COLOR = "#E07A5F"


def _finish(path: Path, title: str) -> None:
    plt.title(title, loc="left", fontweight="bold")
    plt.tight_layout()
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()


def create_visualizations(
    frame: pd.DataFrame,
    daily: pd.DataFrame,
    results: pd.DataFrame,
    balance: pd.DataFrame,
    config: ExperimentConfig,
    output_dir: str | Path,
) -> list[Path]:
    """Create charts that support data-quality and decision review."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    palette = {config.control_variant: CONTROL_COLOR, config.treatment_variant: TREATMENT_COLOR}
    paths: list[Path] = []

    path = out / "01_assignment_counts.png"
    plt.figure(figsize=(8, 5))
    counts = frame["variant_name"].value_counts().rename_axis("variant_name").reset_index(name="users")
    sns.barplot(data=counts, x="variant_name", y="users", hue="variant_name", palette=palette, legend=False)
    plt.xlabel("")
    plt.ylabel("Randomized users")
    _finish(path, "Assignment counts (SRM visual check)")
    paths.append(path)

    path = out / "02_daily_atc_rate.png"
    plt.figure(figsize=(11, 5))
    sns.lineplot(data=daily, x="assignment_date", y="add_to_cart_rate", hue="variant_name", palette=palette, marker="o")
    plt.axhline(0, color="#333333", linewidth=0.5)
    plt.ylabel("Add-to-cart rate")
    plt.xlabel("Assignment date")
    plt.legend(title="Variant")
    _finish(path, "Daily primary KPI — descriptive monitoring only")
    paths.append(path)

    path = out / "03_revenue_distribution.png"
    plt.figure(figsize=(10, 5))
    plot_frame = frame.assign(log1p_revenue=np.log1p(frame["revenue"]))
    sns.histplot(
        data=plot_frame,
        x="log1p_revenue",
        hue="variant_name",
        palette=palette,
        bins=40,
        stat="density",
        common_norm=False,
        element="step",
    )
    plt.xlabel("log(1 + user revenue)")
    _finish(path, "Revenue is zero-inflated and right-skewed")
    paths.append(path)

    path = out / "04_funnel_totals.png"
    funnel = frame.groupby("variant_name")[["impressions", "clicks", "add_to_carts", "purchases"]].sum().reset_index()
    long = funnel.melt(id_vars="variant_name", var_name="stage", value_name="events")
    plt.figure(figsize=(10, 5))
    sns.barplot(data=long, x="stage", y="events", hue="variant_name", palette=palette)
    plt.yscale("log")
    plt.ylabel("Events (log scale)")
    plt.xlabel("")
    _finish(path, "Experiment funnel totals")
    paths.append(path)

    path = out / "05_effects_with_confidence_intervals.png"
    plt.figure(figsize=(10, 5))
    ordered = results.reset_index(drop=True).copy()
    y = np.arange(len(ordered))
    # Metrics have different units, so display effects relative to each control mean.
    control_values = ordered["control_value"].to_numpy(float)
    effects = ordered["absolute_effect"].to_numpy(float) / control_values
    ci_low_relative = ordered["ci_low"].to_numpy(float) / control_values
    ci_high_relative = ordered["ci_high"].to_numpy(float) / control_values
    low = effects - ci_low_relative
    high = ci_high_relative - effects
    plt.errorbar(effects, y, xerr=[low, high], fmt="o", color="#183B56", capsize=4)
    plt.axvline(0, color="#B42318", linestyle="--", linewidth=1)
    plt.yticks(y, ordered["metric"])
    plt.xlabel("Relative treatment lift")
    plt.gca().xaxis.set_major_formatter(lambda value, _: f"{value:.0%}")
    _finish(path, "ITT relative lifts with 95% confidence intervals")
    paths.append(path)

    path = out / "06_pretreatment_balance.png"
    plt.figure(figsize=(10, 6))
    ordered_balance = balance.sort_values("abs_smd", ascending=True)
    labels = ordered_balance["covariate"] + ": " + ordered_balance["level"]
    colors = np.where(ordered_balance["abs_smd"] >= 0.10, "#B42318", "#2E7D32")
    plt.barh(labels, ordered_balance["abs_smd"], color=colors)
    plt.axvline(0.10, color="#B42318", linestyle="--", label="0.10 diagnostic threshold")
    plt.xlabel("Absolute standardized mean difference")
    plt.legend()
    _finish(path, "Pre-treatment categorical balance diagnostics")
    paths.append(path)

    return paths
