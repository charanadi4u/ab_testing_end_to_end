These libraries are to determining experiment sample size, My question is how do i support the split to make (50:50, 60:40,70:30,80:20 etc). Is there any python libraries which will supoort my split what i choose it is correct split ?


Yes, Python libraries support 50:50, 60:40, 70:30 and 80:20 allocations. But there is no library that can automatically declare a ratio “correct” without business constraints.

A library can answer:

> “If I choose 70:30, how many users do I need to maintain 80% power?”

The ratio itself must be chosen based on statistical efficiency, treatment risk, cost, capacity and business requirements.

## Two separate library requirements

| Requirement                                     | Recommended tool                                |
| ----------------------------------------------- | ----------------------------------------------- |
| Check sample size required for a selected ratio | `statsmodels`                                   |
| Calculate achieved power for a selected ratio   | `statsmodels`                                   |
| Compare ratios using simulation                 | `scipy.stats.power`                             |
| Split a fixed offline dataset                   | `scikit-learn`                                  |
| Assign live users consistently                  | Python `hashlib` or an experimentation platform |
| Validate the observed split                     | `scipy.stats.chisquare` SRM test                |

## 1. Checking whether a selected ratio has enough power

The `statsmodels` sample-size function has a `ratio` parameter. It represents:

```text
ratio = sample size in group 2 / sample size in group 1
```

The official function supports unequal sample sizes directly. [Statsmodels sample-size documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.samplesize_proportions_2indep_onetail.html)

For clarity, define:

```text
Group 1 = Treatment
Group 2 = Control
```

Therefore:

```text
ratio = control sample / treatment sample
```

### Ratio conversions

If your notation is `Control:Treatment`:

| Control:Treatment | Control share | Treatment share | Statsmodels `ratio` |
| ----------------- | ------------: | --------------: | ------------------: |
| 50:50             |          0.50 |            0.50 |              1.0000 |
| 60:40             |          0.60 |            0.40 |              1.5000 |
| 70:30             |          0.70 |            0.30 |              2.3333 |
| 80:20             |          0.80 |            0.20 |              4.0000 |

Formula:

```python
ratio = control_share / treatment_share
```

## Python implementation

```python
import math

from statsmodels.stats.proportion import (
    power_proportions_2indep,
    samplesize_proportions_2indep_onetail,
)


def calculate_split_size(
    baseline_rate: float,
    mde_absolute: float,
    control_share: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> dict:
    """
    Calculate treatment and control sample sizes for a selected allocation.

    Group 1: treatment
    Group 2: control
    """

    if not 0 < control_share < 1:
        raise ValueError("control_share must be between 0 and 1")

    treatment_share = 1 - control_share

    # statsmodels ratio = group 2 / group 1
    # Here: group 2 = control and group 1 = treatment.
    ratio = control_share / treatment_share

    treatment_size = math.ceil(
        samplesize_proportions_2indep_onetail(
            diff=mde_absolute,
            prop2=baseline_rate,
            power=power,
            ratio=ratio,
            alpha=alpha,
            alternative="two-sided",
        )
    )

    control_size = math.ceil(treatment_size * ratio)
    total_size = control_size + treatment_size

    achieved_power = power_proportions_2indep(
        diff=mde_absolute,
        prop2=baseline_rate,
        nobs1=treatment_size,
        ratio=ratio,
        alpha=alpha,
        alternative="two-sided",
        return_results=False,
    )

    return {
        "control_share": control_share,
        "treatment_share": treatment_share,
        "statsmodels_ratio": ratio,
        "control_size": control_size,
        "treatment_size": treatment_size,
        "total_size": total_size,
        "achieved_power": float(achieved_power),
    }
```

Run different scenarios:

```python
for control_share in [0.50, 0.60, 0.70, 0.80]:
    result = calculate_split_size(
        baseline_rate=0.1346,
        mde_absolute=0.02,
        control_share=control_share,
        alpha=0.05,
        power=0.80,
    )

    print(result)
```

## Results for your ATC experiment

Using:

```text
Baseline ATC rate = 13.46%
MDE               = 2 percentage points
Alpha             = 0.05
Power             = 80%
Alternative       = Two-sided
```

The approximate requirements are:

| Control:Treatment | Control required | Treatment required | Total required | Increase over 50:50 |
| ----------------- | ---------------: | -----------------: | -------------: | ------------------: |
| 50:50             |            4,853 |              4,853 |          9,706 |                   — |
| 60:40             |            6,039 |              4,026 |         10,065 |               +3.7% |
| 70:30             |            8,013 |              3,434 |         11,447 |              +17.9% |
| 80:20             |           11,961 |              2,990 |         14,951 |              +54.0% |

This demonstrates why 50:50 is normally preferred: it requires the smallest total sample.

## 2. Is your existing 10,000-user dataset sufficient?

If you keep the total sample fixed at 10,000, the approximate power becomes:

| Split | Control | Treatment | Approximate power | Meets 80% target?          |
| ----- | ------: | --------: | ----------------: | -------------------------- |
| 50:50 |   5,000 |     5,000 |             81.2% | Yes                        |
| 60:40 |   6,000 |     4,000 |             79.8% | Almost, but slightly below |
| 70:30 |   7,000 |     3,000 |             74.6% | No                         |
| 80:20 |   8,000 |     2,000 |             63.4% | No                         |

For your current 10,000-user dataset:

> **50:50 is the only clearly suitable allocation for the prespecified 80% power.**

A 60:40 allocation needs approximately 10,065 total users. It falls short by approximately 65 users if the total remains 10,000.

## 3. Creating the chosen offline split

For an already available dataset, `scikit-learn` supports arbitrary percentages through `train_test_split`. [Scikit-learn documentation](https://scikit-learn.org/1.4/modules/generated/sklearn.model_selection.train_test_split.html)

```python
from sklearn.model_selection import train_test_split


def split_users(
    users,
    control_share: float,
    random_state: int = 20260817,
):
    treatment_share = 1 - control_share

    control, treatment = train_test_split(
        users,
        test_size=treatment_share,
        random_state=random_state,
        shuffle=True,
    )

    return control, treatment
```

Examples:

```python
# 50% control, 50% treatment
control, treatment = split_users(users, control_share=0.50)

# 60% control, 40% treatment
control, treatment = split_users(users, control_share=0.60)

# 70% control, 30% treatment
control, treatment = split_users(users, control_share=0.70)

# 80% control, 20% treatment
control, treatment = split_users(users, control_share=0.80)
```

But this only performs the split. It does not determine whether the split has enough statistical power. Use `statsmodels` first.

## 4. Live production allocation

For live users arriving one at a time, do not repeatedly use `train_test_split`. Use stable hash-based bucketing:

```python
import hashlib


def stable_bucket(
    subject_key: str,
    experiment_salt: str,
) -> float:
    payload = f"{experiment_salt}:{subject_key}"

    digest = hashlib.sha256(
        payload.encode("utf-8")
    ).digest()

    return int.from_bytes(
        digest[:8],
        byteorder="big",
    ) / 2**64


def assign_variant(
    subject_key: str,
    experiment_salt: str,
    control_share: float,
) -> str:
    bucket = stable_bucket(
        subject_key=subject_key,
        experiment_salt=experiment_salt,
    )

    if bucket < control_share:
        return "control"

    return "treatment"
```

This supports every ratio:

```python
assign_variant("user_001", "product-card-v1", 0.50)  # 50:50
assign_variant("user_001", "product-card-v1", 0.60)  # 60:40
assign_variant("user_001", "product-card-v1", 0.70)  # 70:30
assign_variant("user_001", "product-card-v1", 0.80)  # 80:20
```

However, do not change `control_share` or the salt after the experiment begins. Changing either may move existing users between variants.

## 5. Validate whether the observed split matches the planned split

After assignment, run a Sample Ratio Mismatch test.

Use:

```python
from scipy.stats import chisquare


def check_srm(
    observed_control: int,
    observed_treatment: int,
    planned_control_share: float,
    alpha: float = 0.001,
) -> dict:
    total = observed_control + observed_treatment

    expected_control = total * planned_control_share
    expected_treatment = total * (1 - planned_control_share)

    result = chisquare(
        f_obs=[
            observed_control,
            observed_treatment,
        ],
        f_exp=[
            expected_control,
            expected_treatment,
        ],
    )

    return {
        "observed": {
            "control": observed_control,
            "treatment": observed_treatment,
        },
        "expected": {
            "control": expected_control,
            "treatment": expected_treatment,
        },
        "chi_square": float(result.statistic),
        "p_value": float(result.pvalue),
        "srm_detected": bool(result.pvalue < alpha),
    }
```

For a planned 70:30 split with 10,000 users:

```python
result = check_srm(
    observed_control=6990,
    observed_treatment=3010,
    planned_control_share=0.70,
)

print(result)
```

Do not test a planned 70:30 experiment against a 50:50 expectation. SRM must always use the actual planned allocation.

## How to decide the correct ratio

Use these rules:

| Situation                                 | Suggested allocation                                         |
| ----------------------------------------- | ------------------------------------------------------------ |
| Same cost and risk for both variants      | 50:50                                                        |
| Treatment has moderate operational risk   | 60:40                                                        |
| Limited treatment capacity                | 70:30                                                        |
| High-risk treatment or controlled ramp-up | 80:20 temporarily                                            |
| Treatment is more expensive               | Optimize ratio using cost and variance                       |
| Cluster/store/region randomization        | Use cluster-aware power calculations                         |
| More than two variants                    | Divide traffic based on planned comparisons and multiplicity |

A 70:30 or 80:20 split is not statistically wrong. It is simply less efficient and requires more total users.

## Recommended process

```text
1. Select a candidate allocation based on risk and capacity.
2. Use statsmodels to calculate required control and treatment sizes.
3. Check whether available traffic can reach both arm requirements.
4. Calculate the resulting experiment duration.
5. Freeze the ratio before launch.
6. Assign users using stable hashing.
7. Monitor the observed allocation using an SRM test.
8. Do not change the ratio during the experiment unless adaptive allocation
   was part of a prespecified valid design.
```

For your current experiment, I recommend:

```text
Allocation: 50:50
Reason: Equal treatment cost/risk was assumed, and the available 10,000 users
        provide approximately 81.2% power.
```
