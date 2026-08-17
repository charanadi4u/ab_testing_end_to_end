How do you chose the baseline rate 13.46%


The value `baseline_rate = 0.1346` was calculated from the synthetic dataset’s control group. It was not provided in the Excel experiment-design file.

## Exact calculation

The control group contains:

```text
Assigned control users          = 5,000
Control users with at least ATC = 673
```

The primary KPI definition is:

[
\text{add_to_cart_rate}
=======================

\frac{\text{assigned users with at least one ATC}}
{\text{total assigned users}}
]

Therefore:

[
\text{Baseline rate}
====================

# \frac{673}{5000}

# 0.1346

13.46%
]

In Python:

```python
control = df[
    df["variant_name"] == "control_existing_card"
]

control_users = len(control)
control_atc_users = control["has_atc"].sum()

baseline_rate = control_atc_users / control_users

print(control_users)      # 5000
print(control_atc_users)  # 673
print(baseline_rate)      # 0.1346
```

The project obtains it with:

```python
baseline_rate = aggregate_metric(
    control,
    config.primary_kpi,
)
```

## What `has_atc` represents

Each user has:

```text
has_atc = 1  → user performed one or more ATC events
has_atc = 0  → user performed no ATC events
```

Even if a user performs five ATC events, that user contributes only `1` to the binary primary KPI.

For example:

| User   | ATC events | has_atc |
| ------ | ---------: | ------: |
| User 1 |          0 |       0 |
| User 2 |          1 |       1 |
| User 3 |          4 |       1 |
| User 4 |          0 |       0 |

The primary metric is based on users with ATC, not total ATC events.

---

## Was 13.46% chosen before the experiment?

No. That is the important limitation.

The Excel design specified:

```text
Primary KPI = add_to_cart_rate
Alpha       = 0.05
Power       = 0.80
MDE         = 0.02
Alternative = Two-sided
```

But it did not provide a historical baseline rate.

Because no separate historical dataset was available, the project used the synthetic control group’s observed rate as a demonstration baseline.

That means:

```text
13.46% = observed synthetic control rate
```

It is suitable for demonstrating the sample-size code, but it is not the preferred industry-standard approach for planning a real experiment.

## How the synthetic 13.46% emerged

The synthetic-data generator did not directly hardcode:

```python
add_to_cart_rate = 0.1346
```

Instead, it simulated a funnel:

```text
User
  ↓
Sessions
  ↓
Impressions
  ↓
Clicks
  ↓
Add-to-cart events
  ↓
Purchases
```

The control click-to-cart probability started around:

```python
0.185 + user_engagement_adjustment
```

But users first had to receive impressions and clicks. After all funnel stages and user-level variation, 673 of the 5,000 control users had at least one ATC:

```text
673 / 5,000 = 13.46%
```

Therefore, 13.46% is an emergent value from the simulation, not a separately selected business assumption.

---

# Correct industry approach

For a real experiment, the baseline rate must come from historical control experience before starting the A/B test.

The preferred order is:

```text
1. Collect historical pre-experiment data.
2. Apply the exact future experiment eligibility rules.
3. Aggregate at the randomization unit—user.
4. Use the same KPI numerator and denominator.
5. Use a representative and stable historical window.
6. Freeze the baseline assumption.
7. Perform the sample-size calculation.
8. Start the experiment.
```

## Recommended historical calculation

Suppose you have the previous 28 days of production data:

```python
historical = pd.read_csv(
    "historical_product_card_data.csv"
)

eligible = historical[
    historical["eligible_for_product_card"] == 1
].copy()

user_level = (
    eligible.groupby("subject_key")
    .agg(
        has_atc=("add_to_carts", lambda values: int(values.sum() > 0))
    )
    .reset_index()
)

historical_baseline_rate = user_level["has_atc"].mean()

print(historical_baseline_rate)
```

The baseline must use:

```text
Numerator   = eligible users with at least one ATC
Denominator = all eligible users
Unit        = user
```

It should not use:

```text
ATC events / impressions
ATC events / clicks
ATC events / sessions
ATC events / total event rows
```

Those are different metrics.

---

# Selecting the historical window

Use a window that represents expected experiment traffic.

For example:

```text
Historical window = previous 4–8 complete weeks
```

Check whether the ATC rate is stable by week:

```python
weekly_baseline = (
    historical.groupby("week")
    .agg(
        eligible_users=("subject_key", "nunique"),
        atc_users=("has_atc", "sum"),
    )
)

weekly_baseline["atc_rate"] = (
    weekly_baseline["atc_users"]
    / weekly_baseline["eligible_users"]
)

print(weekly_baseline)
```

Example:

| Week   | Eligible users | ATC users | ATC rate |
| ------ | -------------: | --------: | -------: |
| Week 1 |         18,000 |     2,358 |   13.10% |
| Week 2 |         18,500 |     2,535 |   13.70% |
| Week 3 |         17,900 |     2,399 |   13.40% |
| Week 4 |         18,300 |     2,452 |   13.40% |

The weighted historical baseline would be:

[
\frac{\text{total historical ATC users}}
{\text{total historical eligible users}}
]

Do not simply average weekly percentages when weekly traffic volumes differ.

---

# Baseline sensitivity analysis

Because the required sample size changes with the baseline rate, calculate multiple scenarios.

For example:

| Baseline scenario | Meaning                            |
| ----------------- | ---------------------------------- |
| 12%               | Conservative historical scenario   |
| 13.46%            | Current synthetic-control estimate |
| 15%               | Higher historical scenario         |

```python
baseline_scenarios = [
    0.12,
    0.1346,
    0.15,
]

for baseline in baseline_scenarios:
    result = calculate_sample_size(
        baseline_rate=baseline,
        mde_absolute=0.02,
        alpha=0.05,
        power=0.80,
    )

    print(baseline, result)
```

Use the largest reasonable sample-size requirement when there is uncertainty about the future baseline.

# Final clarification

```text
13.46% was used because:
673 synthetic control users had ATC
÷
5,000 assigned synthetic control users
=
13.46%
```

It was used as a retrospective demonstration because no historical pre-experiment baseline was provided.

For a real A/B test, replace `0.1346` with a frozen rate calculated from historical, eligible, user-level control traffic before the experiment begins.
