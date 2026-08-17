#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export MPLCONFIGDIR="${MPLCONFIGDIR:-${project_dir}/.matplotlib-cache}"
export PYTHONPATH="${project_dir}${PYTHONPATH:+:${PYTHONPATH}}"
mkdir -p "$MPLCONFIGDIR"

cd "$project_dir"
python scripts/08_run_end_to_end.py "$@"
python -m unittest discover -s tests -p 'test_*.py' -v
