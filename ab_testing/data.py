"""Data loading, schema enforcement, and experiment-quality validation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from .config import ExperimentConfig

REQUIRED_COLUMNS = {
    "subject_key",
    "assignment_date",
    "variant_name",
    "is_control",
    "traffic_weight",
    "device_type",
    "acquisition_channel",
    "sessions",
    "impressions",
    "clicks",
    "add_to_carts",
    "purchases",
    "revenue",
    "has_atc",
    "has_purchase",
    "exposed",
}

COUNT_COLUMNS = ["sessions", "impressions", "clicks", "add_to_carts", "purchases"]
BINARY_COLUMNS = ["is_control", "has_atc", "has_purchase", "exposed"]


@dataclass(frozen=True)
class DataAudit:
    rows: int
    unique_subjects: int
    duplicate_subjects: int
    missing_cells: int
    invalid_variant_rows: int
    invalid_binary_rows: int
    negative_count_rows: int
    impossible_funnel_rows: int
    revenue_without_purchase_rows: int
    cross_arm_subjects: int
    assignment_start: str
    assignment_end: str
    assignment_days: int
    passed: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def load_experiment_data(path: str | Path) -> pd.DataFrame:
    """Load the CSV with explicit date parsing while preserving the source file."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"Dataset not found: {source}")
    frame = pd.read_csv(source, parse_dates=["assignment_date"])
    missing = sorted(REQUIRED_COLUMNS - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    working = frame.copy(deep=True)
    for column in COUNT_COLUMNS + BINARY_COLUMNS + ["traffic_weight"]:
        working[column] = pd.to_numeric(working[column], errors="raise").astype("int64")
    working["revenue"] = pd.to_numeric(working["revenue"], errors="raise").astype("float64")
    return working


def audit_data(frame: pd.DataFrame, config: ExperimentConfig) -> DataAudit:
    """Check row grain, assignment, funnel integrity, missingness, and contamination."""
    valid_variants = {config.control_variant, config.treatment_variant}
    invalid_variant_rows = int((~frame["variant_name"].isin(valid_variants)).sum())
    invalid_binary_rows = int(
        sum((~frame[column].isin([0, 1])).sum() for column in BINARY_COLUMNS)
    )
    negative_count_rows = int(frame[COUNT_COLUMNS].lt(0).any(axis=1).sum())
    impossible_funnel_rows = int(
        (~(
            (frame["purchases"] <= frame["add_to_carts"])
            & (frame["add_to_carts"] <= frame["clicks"])
            & (frame["clicks"] <= frame["impressions"])
        )).sum()
    )
    revenue_without_purchase_rows = int(((frame["purchases"] == 0) & (frame["revenue"] != 0)).sum())
    duplicate_subjects = int(frame["subject_key"].duplicated().sum())
    cross_arm_subjects = int((frame.groupby("subject_key")["variant_name"].nunique() > 1).sum())
    start = frame["assignment_date"].min()
    end = frame["assignment_date"].max()
    days = int((end - start).days + 1)
    failures = [
        duplicate_subjects,
        int(frame.isna().sum().sum()),
        invalid_variant_rows,
        invalid_binary_rows,
        negative_count_rows,
        impossible_funnel_rows,
        revenue_without_purchase_rows,
        cross_arm_subjects,
    ]
    return DataAudit(
        rows=len(frame),
        unique_subjects=int(frame["subject_key"].nunique()),
        duplicate_subjects=duplicate_subjects,
        missing_cells=int(frame.isna().sum().sum()),
        invalid_variant_rows=invalid_variant_rows,
        invalid_binary_rows=invalid_binary_rows,
        negative_count_rows=negative_count_rows,
        impossible_funnel_rows=impossible_funnel_rows,
        revenue_without_purchase_rows=revenue_without_purchase_rows,
        cross_arm_subjects=cross_arm_subjects,
        assignment_start=start.date().isoformat(),
        assignment_end=end.date().isoformat(),
        assignment_days=days,
        passed=not any(failures),
    )


def assert_analysis_ready(audit: DataAudit) -> None:
    """Stop analysis when a protocol-breaking data defect is present."""
    if not audit.passed:
        raise ValueError(f"Data-quality checks failed: {audit.to_dict()}")
