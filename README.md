# End-to-end A/B testing project

This folder analyzes `ab_testing_kpis_10000.csv` using the protocol in `A_B_Testing_Design(2).xlsx`. It is intentionally split into small scripts so each step is easy to understand and test.

## Folder structure

```text
ab_testing_end_to_end/
├── ab_testing/                 reusable analysis modules
├── config/experiment_config.json
├── data/                       input CSV and source design workbook
├── scripts/                    numbered runnable steps
├── tests/                      unit and integration tests
├── outputs/                    generated tables, charts, JSON, and memo
├── EXPERIMENT_DESIGN.md        frozen analysis plan
├── pyproject.toml
├── setup_local.sh
└── run_all.sh
```

## Local setup

Linux/macOS/Git Bash:

```bash
chmod +x setup_local.sh run_all.sh
./setup_local.sh
./run_all.sh
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python scripts\08_run_end_to_end.py
python -m unittest discover -s tests -p "test_*.py" -v
```

## Run individual stages

```bash
python scripts/00_validate_data.py
python scripts/01_eda.py
python scripts/02_experiment_design.py
python scripts/03_sample_size_duration.py
python scripts/04_split_selection.py
python scripts/05_bias_variance.py
python scripts/06_statistical_tests.py
python scripts/07_visualizations.py
python scripts/08_run_end_to_end.py
```

## Important interpretation rules

- Raw CSV data is never overwritten or trimmed.
- Primary analysis is intention-to-treat at the randomized-user level.
- Sample size is planned from the binary primary KPI, not from observed treatment lift.
- The included sample-size run uses the synthetic control rate only as a demonstration baseline. Use production historical control traffic before a real launch.
- Ratio KPIs use ratio of summed numerators and denominators, not the average of per-row percentages.
- Holm correction applies to the three secondary KPIs.
- CUPED and DiD are not applied because this file lacks genuine pre-period outcomes. Post-treatment fields are not valid CUPED covariates.
- Daily plots are descriptive; they are not permission to peek and stop a fixed-horizon test.
- This synthetic result demonstrates code behavior and is not real customer evidence.
