How the primary and secondary KPIs mapped into the dataset and how both KPIs used in A/B testing ?


The most important point is:

> Primary and secondary KPIs were not placed into one combined statistical test.

We performed four separate comparisons:

```text
1 primary KPI test
+
3 secondary KPI tests
```

The results were then interpreted using a hierarchy:

```text
Primary KPI → determines the main experiment decision

Secondary KPIs → explain business impact and support interpretation
```

## Overall testing flow

```text
10,000 randomized users
        │
        ├── 5,000 control users
        └── 5,000 treatment users
                  │
                  ▼
         Calculate four KPIs
                  │
     ┌────────────┼────────────────────────┐
     │            │           │            │
   ATC rate    Revenue      Orders        CTR
   Primary     Secondary    Secondary    Secondary
     │            │           │            │
2-proportion   Welch +     Welch +      Clustered
 z-test        bootstrap    bootstrap    ratio test
     │            │           │            │
     │            └──── Holm correction ───┘
     │
Primary decision rule
     │
     ▼
Launch / Do not launch / Larger experiment
```

# Step 1: Separate control and treatment

The first operation was:

```python
control = frame[
    frame["variant_name"] == "control_existing_card"
]

treatment = frame[
    frame["variant_name"] == "treatment_larger_atc"
]
```

This produced:

```text
Control users   = 5,000
Treatment users = 5,000
```

All assigned users were retained under intention-to-treat.

---

# Step 2: Primary KPI statistical test

## Primary KPI

```text
add_to_cart_rate
```

The analysis column was:

```text
has_atc
```

It is binary:

```text
1 = user performed at least one ATC
0 = user performed no ATC
```

## Control and treatment values

```text
Control ATC users   = 673
Control users       = 5,000

Treatment ATC users = 758
Treatment users     = 5,000
```

Therefore:

[
p_c = \frac{673}{5000}=0.1346
]

[
p_t = \frac{758}{5000}=0.1516
]

## Statistical test used

Because the outcome is binary, we used:

```text
Two-proportion z-test
```

The test examines:

```text
H0: p_t − p_c = 0
H1: p_t − p_c ≠ 0
```

The result was:

| Primary result          |                   Value |
| ----------------------- | ----------------------: |
| Control rate            |                  13.46% |
| Treatment rate          |                  15.16% |
| Absolute effect         | +1.70 percentage points |
| Relative lift           |                 +12.63% |
| 95% confidence interval |        +0.33% to +3.07% |
| p-value                 |                  0.0152 |
| Alpha                   |                    0.05 |
| MDE                     | +2.00 percentage points |

## Statistical conclusion

```text
p-value = 0.0152
alpha   = 0.05

0.0152 < 0.05
```

Therefore, the statistical test rejects the null hypothesis.

The confidence interval also excludes zero:

```text
95% CI = +0.33% to +3.07%
```

That means the treatment effect is statistically positive.

## Practical conclusion

However:

```text
Observed effect = +1.70 percentage points
Required MDE    = +2.00 percentage points
```

Therefore:

```text
Statistically significant = Yes
Meets business MDE        = No
```

The primary decision was:

```text
Do not launch based on the current rule.
```

---

# Step 3: Secondary KPI statistical tests

Each secondary KPI was tested separately.

## Secondary KPI 1: `revenue_per_user`

The user-level analysis column was:

```text
revenue
```

Each user contributes their total revenue:

```text
User A = 0
User B = 45.20
User C = 0
User D = 109.50
```

The KPI is the mean of those user-level values:

```python
control_revenue_per_user = control["revenue"].mean()
treatment_revenue_per_user = treatment["revenue"].mean()
```

Because revenue is continuous, heavily zero-inflated and skewed, the project used:

```text
Welch independent-samples t-test
+
3,000-iteration user-level bootstrap confidence interval
```

Result:

| Revenue result  |              Value |
| --------------- | -----------------: |
| Control         |             3.3192 |
| Treatment       |             4.0941 |
| Absolute effect |            +0.7750 |
| Relative lift   |            +23.35% |
| Raw p-value     |             0.0363 |
| Bootstrap CI    | +0.0467 to +1.4988 |

Before correcting for multiple secondary tests:

```text
0.0363 < 0.05
```

It appears statistically significant.

But this is not the final secondary conclusion. Holm correction must be applied.

---

## Secondary KPI 2: `orders_per_user`

The user-level analysis column was:

```text
purchases
```

Example:

```text
User A = 0 orders
User B = 1 order
User C = 0 orders
User D = 2 orders
```

The KPI calculation was:

```python
control_orders_per_user = control["purchases"].mean()
treatment_orders_per_user = treatment["purchases"].mean()
```

The test was:

```text
Welch independent-samples t-test
+
3,000-iteration user-level bootstrap confidence interval
```

Result:

| Orders result   |              Value |
| --------------- | -----------------: |
| Control         |             0.0474 |
| Treatment       |             0.0584 |
| Absolute effect |            +0.0110 |
| Relative lift   |            +23.21% |
| Raw p-value     |             0.0198 |
| Bootstrap CI    | +0.0014 to +0.0202 |

Before multiple-testing correction:

```text
0.0198 < 0.05
```

It also appears statistically significant.

---

## Secondary KPI 3: `click_through_rate`

CTR is not treated as a simple user-level mean.

It was calculated as:

[
CTR =
\frac{\sum clicks}
{\sum impressions}
]

Control:

[
CTR_c =
\frac{3790}{33529}
==================

0.113036
]

Treatment:

[
CTR_t =
\frac{3794}{33570}
==================

0.113018
]

The test was:

```text
User-clustered ratio delta-method test
```

It accounts for the fact that one user may generate multiple impressions and clicks.

Result:

| CTR result      |                     Value |
| --------------- | ------------------------: |
| Control         |                  11.3036% |
| Treatment       |                  11.3018% |
| Absolute effect | −0.0019 percentage points |
| Relative lift   |                  −0.0167% |
| p-value         |                    0.9939 |
| 95% CI          |      −0.4879% to +0.4841% |

Conclusion:

```text
0.9939 > 0.05
```

No statistically detectable CTR difference was found.

---

# Step 4: Why the secondary KPIs required correction

We tested three secondary hypotheses:

```text
H1: Revenue per user is different
H2: Orders per user is different
H3: CTR is different
```

When several hypotheses are tested, the probability of finding at least one false-positive result increases.

Therefore, the three secondary p-values were corrected together using the Holm method.

The primary p-value was not included in this correction because there was only one prespecified primary KPI.

## Raw secondary p-values

```text
Orders per user  = 0.019784
Revenue per user = 0.036323
CTR              = 0.993919
```

Sort from smallest to largest:

```text
1. Orders  = 0.019784
2. Revenue = 0.036323
3. CTR     = 0.993919
```

## Holm calculation

Three secondary tests were performed.

### Smallest p-value

```text
Orders adjusted p-value
= 0.019784 × 3
= 0.059353
```

### Second p-value

```text
Revenue adjusted p-value
= 0.036323 × 2
= 0.072646
```

### Third p-value

```text
CTR adjusted p-value
= 0.993919 × 1
= 0.993919
```

## Final secondary results

| Secondary KPI    | Raw p-value | Holm p-value | Significant after Holm? |
| ---------------- | ----------: | -----------: | ----------------------- |
| Orders per user  |      0.0198 |       0.0594 | No                      |
| Revenue per user |      0.0363 |       0.0726 | No                      |
| CTR              |      0.9939 |       0.9939 | No                      |

Although orders and revenue had raw p-values below 0.05, neither remained significant after correcting the three-secondary-metric family.

---

# Step 5: How the code selected each test

The metric configuration defines the KPI type:

```python
METRICS = {
    "add_to_cart_rate": {
        "kind": "binary",
        "numerator": "has_atc",
    },
    "revenue_per_user": {
        "kind": "mean",
        "numerator": "revenue",
    },
    "orders_per_user": {
        "kind": "mean",
        "numerator": "purchases",
    },
    "click_through_rate": {
        "kind": "ratio",
        "numerator": "clicks",
        "denominator": "impressions",
    },
}
```

The testing loop works conceptually like this:

```python
for metric_name in metric_names:

    metric = METRICS[metric_name]

    if metric.kind == "binary":
        result = two_proportion_test(
            control,
            treatment,
        )

    elif metric.kind == "mean":
        result = welch_test_with_bootstrap(
            control,
            treatment,
        )

    elif metric.kind == "ratio":
        result = clustered_ratio_test(
            control,
            treatment,
        )
```

After all four tests:

```python
secondary_p_values = [
    revenue_p_value,
    orders_p_value,
    ctr_p_value,
]

adjusted_secondary_p_values = holm_adjust(
    secondary_p_values
)
```

The implementation is available in:

[inference.py](sandbox:/workspace/scratch/7287afc14d47/deliverables/muse-shopping-fastapi-python-stage-2/ab_testing_end_to_end/ab_testing/inference.py)

The final results are available in:

[statistical_results.csv](sandbox:/workspace/scratch/7287afc14d47/deliverables/muse-shopping-fastapi-python-stage-2/ab_testing_end_to_end/outputs/tables/statistical_results.csv)

---

# Step 6: How primary and secondary results were combined for the decision

They were not numerically averaged or merged.

We did not calculate something like:

```text
Final score =
ATC result + revenue result + order result + CTR result
```

That would not be statistically valid because the KPIs have different units and roles.

Instead, we used a decision hierarchy.

## Decision hierarchy

```text
Step 1: Did the primary KPI pass the statistical test?
        ↓
Step 2: Did the primary effect meet the MDE?
        ↓
Step 3: Are secondary KPI directions supportive?
        ↓
Step 4: Do secondary results remain significant after Holm?
        ↓
Step 5: Are guardrails acceptable?
```

For this dataset:

```text
Primary statistically significant?       Yes
Primary meets 2% MDE?                    No
Revenue significant after Holm?          No
Orders significant after Holm?           No
CTR significant after Holm?              No
Guardrails available?                    No
```

Therefore:

```text
Final synthetic decision:
Do not launch based on the current frozen rule.
```

## Simple interpretation

The primary KPI says:

> The treatment probably increased the percentage of users adding an item to cart, but the observed increase was smaller than the minimum business effect we required.

The secondary KPIs say:

> Revenue and orders moved in a favorable direction, but the evidence was not strong enough after correcting for three secondary tests. CTR did not change.

So the primary and secondary KPIs were used together like this:

```text
Primary KPI   = decision metric
Secondary KPIs = explanation and supporting evidence
```

The secondary KPIs did not override the primary KPI.
