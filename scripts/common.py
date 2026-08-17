"""Shared command-line defaults for the numbered scripts."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

DEFAULT_CONFIG = PROJECT_ROOT / "config" / "experiment_config.json"
DEFAULT_DATA = PROJECT_ROOT / "data" / "ab_testing_kpis_10000.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs"

