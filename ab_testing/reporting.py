"""Machine-readable outputs and a concise decision memo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import ExperimentConfig
from .data import DataAudit
from .planning import DurationPlan, SampleSizePlan


def json_default(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    raise TypeError(f"Cannot serialize {type(value)!r}")


def write_json(payload: dict[str, object], path: str | Path) -> None:
    Path(path).write_text(json.dumps(payload, indent=2, default=json_default), encoding="utf-8")


def write_decision_memo(
    path: str | Path,
    config: ExperimentConfig,
    audit: DataAudit,
    sample_size: SampleSizePlan,
    duration: DurationPlan,
    srm: dict[str, object],
    aa: dict[str, object],
    suitability: list[dict[str, object]],
    results: pd.DataFrame,
    decision: dict[str, object],
) -> None:
    primary = results.loc[results["metric"] == config.primary_kpi].iloc[0]
    secondary_lines = []
    for _, row in results.loc[~results["is_primary"]].iterrows():
        secondary_lines.append(
            f"- `{row['metric']}`: control={row['control_value']:.6f}, treatment={row['treatment_value']:.6f}, "
            f"effect={row['absolute_effect']:.6f}, 95% CI [{row['ci_low']:.6f}, {row['ci_high']:.6f}], "
            f"raw p={row['p_value']:.6g}, Holm p={row['adjusted_p_value']:.6g}."
        )
    adjustment_lines = [
        f"- **{item['method']}**: {'applicable' if item['applicable'] else 'not applicable'} — {item['reason']}"
        for item in suitability
    ]
    text = f"""# A/B Experiment Decision Memo

## 1. Prespecified protocol

- Business decision: {config.business_decision}
- Control: `{config.control_variant}`
- Treatment: `{config.treatment_variant}`
- Randomization/analysis unit: {config.randomization_unit}
- Primary KPI: `{config.primary_kpi}`
- Secondary KPI family: {', '.join(f'`{name}`' for name in config.secondary_kpis)}
- Alpha: {config.alpha}; power: {config.power}; MDE: {config.mde_absolute:.2%} absolute; alternative: {config.alternative}
- Stopping: {config.stopping_rule}; analyze by intention-to-treat after the fixed horizon and outcome maturation.

## 2. Data audit and implementation diagnostics

- Rows / unique users: {audit.rows:,} / {audit.unique_subjects:,}
- Assignment window in this synthetic file: {audit.assignment_start} through {audit.assignment_end} ({audit.assignment_days} days)
- Data-quality status: {'PASS' if audit.passed else 'FAIL'}
- SRM: `{srm['status']}` (p={srm['p_value']:.6g}, SRM alpha={srm['alpha']})
- A/A pipeline diagnostic: `{aa['status']}` (p={aa['p_value']:.6g})

Balance tests are diagnostics, not proof that randomization is valid.

## 3. Sample size and duration

- Planning baseline: {sample_size.baseline_rate:.2%} control ATC rate
- Detectable target: {sample_size.target_rate:.2%}
- Required sample: {sample_size.required_n_per_arm:,} users per arm ({sample_size.required_total:,} total)
- Synthetic traffic proxy: {duration.eligible_users_per_day:.1f} eligible users/day
- Fixed experiment collection period: {duration.rounded_experiment_days} days
- Outcome maturation: {duration.outcome_window_days} additional days
- Earliest final analysis: {duration.total_calendar_days_until_mature} calendar days after launch

The traffic estimate is a synthetic-file proxy. Replace it with pre-experiment production eligibility traffic before launch.

## 4. Primary result

- Control: {primary['control_value']:.2%}
- Treatment: {primary['treatment_value']:.2%}
- Absolute effect: {primary['absolute_effect']:.2%}
- Relative lift: {primary['relative_lift']:.2%}
- 95% CI: [{primary['ci_low']:.2%}, {primary['ci_high']:.2%}]
- Two-sided p-value: {primary['p_value']:.6g}
- Prespecified MDE: {config.mde_absolute:.2%} absolute

## 5. Secondary results

{chr(10).join(secondary_lines)}

Holm correction is applied only across the three secondary KPIs. The single primary KPI is not multiplicity-adjusted.

## 6. CUPED and DiD suitability

{chr(10).join(adjustment_lines)}

## 7. Decision

**{decision['decision']}** — {decision['reason']}

The result is based on synthetic data and demonstrates the pipeline; it is not a real product launch recommendation. A production decision also requires valid eligibility/exposure logs, guardrail metrics, operational review, and a frozen analysis extract.
"""
    Path(path).write_text(text, encoding="utf-8")
