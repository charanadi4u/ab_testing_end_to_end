"""Stable user assignment and split-selection utilities."""

from __future__ import annotations

import hashlib

import pandas as pd


def stable_uniform(subject_key: str, salt: str) -> float:
    """Map a user and experiment salt deterministically to [0, 1)."""
    digest = hashlib.sha256(f"{salt}:{subject_key}".encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def assign_variant(subject_key: str, salt: str, control_allocation: float = 0.5) -> str:
    """Assign a user without relying on process-randomized Python hash()."""
    if not 0 < control_allocation < 1:
        raise ValueError("control_allocation must be between 0 and 1")
    return "control" if stable_uniform(subject_key, salt) < control_allocation else "treatment"


def create_assignment_table(
    subjects: pd.Series,
    salt: str,
    control_allocation: float = 0.5,
) -> pd.DataFrame:
    """Create a reproducible assignment table with one row per unique user."""
    unique = subjects.astype(str).drop_duplicates().sort_values().reset_index(drop=True)
    return pd.DataFrame(
        {
            "subject_key": unique,
            "assigned_arm": unique.map(lambda key: assign_variant(key, salt, control_allocation)),
        }
    )
