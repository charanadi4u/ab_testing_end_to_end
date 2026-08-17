"""End-to-end orchestration from raw CSV to decision memo."""

from __future__ import annotations

from pathlib import Path

from .config import load_config
from .data import assert_analysis_ready, audit_data, load_experiment_data
from .diagnostics import aa_test, assess_adjustment_suitability, categorical_balance, srm_test
from .eda import descriptive_tables
from .inference import analyze_experiment, primary_decision
from .metrics import aggregate_metric
from .planning import fixed_horizon_duration, two_proportion_sample_size
from .reporting import write_decision_memo, write_json
from .visualization import create_visualizations


def run_pipeline(config_path: str | Path, data_path: str | Path, output_dir: str | Path) -> dict[str, object]:
    """Run validation, planning, diagnostics, inference, plots, and reporting."""
    out = Path(output_dir)
    tables_dir = out / "tables"
    charts_dir = out / "charts"
    tables_dir.mkdir(parents=True, exist_ok=True)
    charts_dir.mkdir(parents=True, exist_ok=True)

    config = load_config(config_path)
    frame = load_experiment_data(data_path)
    audit = audit_data(frame, config)
    assert_analysis_ready(audit)

    tables = descriptive_tables(frame, config)
    for name, table in tables.items():
        table.to_csv(tables_dir / f"{name}.csv", index=False)

    control = frame[frame["variant_name"] == config.control_variant]
    # The file has no separate historical baseline. This is explicitly a retrospective planning demonstration.
    baseline_rate = aggregate_metric(control, config.primary_kpi)
    sample_size = two_proportion_sample_size(
        baseline_rate=baseline_rate,
        mde_absolute=config.mde_absolute,
        alpha=config.alpha,
        power=config.power,
        alternative=config.alternative,
    )
    eligible_users_per_day = len(frame) / audit.assignment_days
    duration = fixed_horizon_duration(
        required_total=sample_size.required_total,
        eligible_users_per_day=eligible_users_per_day,
        minimum_duration_days=config.minimum_duration_days,
        outcome_window_days=config.outcome_window_days,
        round_to_full_weeks=config.duration_round_to_full_weeks,
    )

    srm = srm_test(frame, config.control_allocation, config.srm_alpha)
    balance = categorical_balance(frame, ["device_type", "acquisition_channel"])
    balance.to_csv(tables_dir / "pretreatment_balance.csv", index=False)
    aa = aa_test(frame, config.assignment_salt, config.alpha)
    suitability_objects = assess_adjustment_suitability(frame)
    suitability = [item.to_dict() for item in suitability_objects]

    results = analyze_experiment(frame, config)
    results.to_csv(tables_dir / "statistical_results.csv", index=False)
    decision = primary_decision(results, config)
    chart_paths = create_visualizations(
        frame,
        tables["daily_metrics"],
        results,
        balance,
        config,
        charts_dir,
    )

    payload = {
        "protocol": {
            "experiment_name": config.experiment_name,
            "business_decision": config.business_decision,
            "control": config.control_variant,
            "treatment": config.treatment_variant,
            "randomization_unit": config.randomization_unit,
            "primary_kpi": config.primary_kpi,
            "secondary_kpis": list(config.secondary_kpis),
            "alpha": config.alpha,
            "power": config.power,
            "mde_absolute": config.mde_absolute,
            "alternative": config.alternative,
            "stopping_rule": config.stopping_rule,
        },
        "data_audit": audit.to_dict(),
        "sample_size": sample_size.to_dict(),
        "duration": duration.to_dict(),
        "planning_limit": "Control rate and traffic are synthetic-file proxies; replace with pre-experiment production history.",
        "srm": srm,
        "aa_test": aa,
        "pretreatment_balance_max_abs_smd": float(balance["abs_smd"].max()),
        "adjustment_suitability": suitability,
        "results": results.to_dict(orient="records"),
        "decision": decision,
        "charts": [str(path) for path in chart_paths],
    }
    write_json(payload, out / "analysis_results.json")
    write_decision_memo(
        out / "decision_memo.md",
        config,
        audit,
        sample_size,
        duration,
        srm,
        aa,
        suitability,
        results,
        decision,
    )
    return payload
