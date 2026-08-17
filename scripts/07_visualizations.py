"""Build all decision-supporting charts by running the complete pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.pipeline import run_pipeline
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT

if __name__ == "__main__":
    result = run_pipeline(DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT)
    print("Created charts:")
    charts = result.get("charts", [])
    if isinstance(charts, list):
        print("\n".join(str(c) for c in charts))
