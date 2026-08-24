Can you please explain the rerandomization process you have folllowed and the python program you have integrated in the project ?

The project contains two separate assignment methods:

1. Standard deterministic randomization
2. Covariate-balanced rerandomization

The rerandomization Python implementation is available through:

```http
POST /api/v1/rerandomize
```

Its purpose is to repeatedly generate valid random allocations until it finds one with acceptable balance across selected pre-treatment covariates.

## 1. Why rerandomization is used

Ordinary randomization is unbiased on average, but one particular random split may accidentally produce imbalance.

For example:

| Covariate                | Control | Treatment |
| ------------------------ | ------: | --------: |
| Average age              |      34 |        42 |
| Historical revenue       |  ₹2,100 |    ₹3,200 |
| Previous conversion rate |      9% |       15% |

The treatment group already looks stronger before receiving the treatment. Rerandomization rejects such an allocation and generates another random allocation.

The process is:

```mermaid
flowchart TD
    A["Eligible experimental units"] --> B["Generate random allocation"]
    B --> C["Calculate covariate imbalance"]
    C --> D{"Mahalanobis distance ≤ threshold?"}
    D -->|Yes| E["Accept and freeze allocation"]
    D -->|No| F["Reject allocation"]
    F --> B
```

Only pre-treatment variables should be used, such as:

* Customer age
* Country or market
* Device type
* Historical revenue
* Historical conversion
* Previous sessions
* Customer tenure
* Pre-experiment engagement

Post-treatment variables such as clicks or purchases occurring after assignment must not be used.

# 2. Request model implemented

The input validation is defined in `backend/app/schemas.py`:

```python
class RerandomizeRequest(BaseModel):
    unit_ids: list[str]
    covariates: list[list[float]]
    experiment_salt: str = Field(..., min_length=3)
    treatment_share: float = Field(0.5, gt=0, lt=1)
    max_mahalanobis: float = Field(1, gt=0)
    max_attempts: int = Field(
        1000,
        ge=1,
        le=100000
    )
```

## Input explanation

| Input             | Meaning                                              |
| ----------------- | ---------------------------------------------------- |
| `unit_ids`        | Users, accounts, stores or other randomization units |
| `covariates`      | Pre-treatment numeric features for every unit        |
| `experiment_salt` | Experiment-specific reproducibility key              |
| `treatment_share` | Planned treatment allocation                         |
| `max_mahalanobis` | Maximum acceptable imbalance                         |
| `max_attempts`    | Maximum allocations to try                           |

The number of covariate rows must equal the number of unit IDs.

For example:

```json
{
  "unit_ids": [
    "user_001",
    "user_002",
    "user_003",
    "user_004"
  ],
  "covariates": [
    [32, 1500, 4],
    [45, 3100, 8],
    [36, 1800, 5],
    [42, 2900, 7]
  ],
  "experiment_salt": "checkout-redesign-v1",
  "treatment_share": 0.5,
  "max_mahalanobis": 1.0,
  "max_attempts": 1000
}
```

The covariate columns could represent:

```text
[age, historical_revenue, previous_sessions]
```

# 3. Convert covariates into a NumPy matrix

The first step is:

```python
x = np.asarray(
    req.covariates,
    float
)
```

The input becomes a matrix:

[
X =
\begin{bmatrix}
32 & 1500 & 4 \
45 & 3100 & 8 \
36 & 1800 & 5 \
42 & 2900 & 7
\end{bmatrix}
]

Each row represents one experimental unit, and each column represents one pre-treatment covariate.

The code then validates the shape:

```python
if len(x) != len(req.unit_ids) or x.ndim != 2:
    raise ValueError(
        "One covariate row is required per unit"
    )
```

# 4. Calculate the covariance matrix

The program calculates the covariance matrix:

```python
np.cov(x, rowvar=False)
```

This measures:

* Variance of each covariate
* Covariance between covariates
* Differences in the measurement scales

This matters because age may range from 18–80 while revenue may range from ₹0–₹100,000. Euclidean distance would let revenue dominate the balance score.

Mahalanobis distance accounts for those different scales and correlations.

# 5. Calculate the inverse covariance matrix

The code uses:

```python
inv = np.linalg.pinv(
    np.cov(x, rowvar=False)
)
```

`pinv()` means Moore–Penrose pseudoinverse.

It is used instead of:

```python
np.linalg.inv()
```

because an ordinary inverse fails when the covariance matrix is singular—for example, when:

* Two covariates are highly correlated
* One covariate is a direct combination of others
* There are more covariates than observations
* A covariate has almost no variation

Using `pinv()` makes the program less likely to fail, although constant and duplicate covariates should still be removed during data validation.

# 6. Calculate exact treatment-group size

The program determines how many units should be assigned to treatment:

```python
target = round(
    len(x) * req.treatment_share
)
```

For 10,000 users and 50% treatment:

[
n_T = \operatorname{round}(10000 \times 0.50)
= 5000
]

For 10,000 users and 30% treatment:

[
n_T = \operatorname{round}(10000 \times 0.30)
= 3000
]

The remaining users enter control:

[
n_C = n - n_T
]

Unlike independent hashing, this produces the requested group counts directly.

# 7. Generate a reproducible seed

For every attempt, the program creates a different deterministic seed:

```python
seed = int.from_bytes(
    hashlib.sha256(
        f"{req.experiment_salt}:{attempt}".encode()
    ).digest()[:8],
    "big"
) % (2**32)
```

For attempt zero, the seed source might be:

```text
checkout-redesign-v1:0
```

For attempt one:

```text
checkout-redesign-v1:1
```

This provides two important properties:

* Different attempts generate different allocations.
* Repeating the program with identical inputs produces the same accepted allocation.

The experiment salt should be unique and frozen, for example:

```text
checkout-redesign-v1
```

It should not be changed after assignments are issued.

# 8. Randomly shuffle all units

The seed initializes NumPy’s random generator:

```python
rng = np.random.default_rng(seed)
```

The program then generates a random permutation:

```python
idx = rng.permutation(len(x))
```

Suppose the result is:

```python
[3, 0, 2, 1]
```

For a 50/50 split with four units:

```python
tidx = idx[:2]
cidx = idx[2:]
```

This might produce:

```text
Treatment indices: [3, 0]
Control indices:   [2, 1]
```

Every attempt is a genuine random allocation, conditional on the reproducible seed.

# 9. Calculate group covariate means

The treatment mean is calculated with:

```python
x[tidx].mean(axis=0)
```

The control mean is:

```python
x[cidx].mean(axis=0)
```

The difference vector is:

```python
diff = (
    x[tidx].mean(axis=0)
    - x[cidx].mean(axis=0)
)
```

For three covariates, the result may be:

[
d =
\begin{bmatrix}
2.1 \
350 \
0.8
\end{bmatrix}
]

This means treatment is different from control by:

* 2.1 years in age
* ₹350 in historical revenue
* 0.8 historical sessions

# 10. Calculate Mahalanobis distance

The current program calculates:

```python
m = float(
    diff @ inv @ diff
)
```

Mathematically:

[
M =
(\bar X_T-\bar X_C)^T
S^{-1}
(\bar X_T-\bar X_C)
]

where:

* (\bar X_T) = treatment covariate means
* (\bar X_C) = control covariate means
* (S^{-1}) = pseudoinverse of the covariance matrix
* (M) = overall balance distance

Interpretation:

* Small (M): groups are similar
* Large (M): groups are imbalanced
* (M=0): group means are identical across included covariates

# 11. Accept or reject the assignment

The decision rule is:

```python
if m <= req.max_mahalanobis:
```

For example, if:

```text
Calculated distance = 0.72
Maximum distance    = 1.00
```

then:

```text
0.72 ≤ 1.00
```

The assignment is accepted.

If the distance is 1.46:

```text
1.46 > 1.00
```

the allocation is rejected and the program tries again.

# 12. Return the accepted assignment

When a valid allocation is found, the treatment indices are converted to a set:

```python
selected = set(tidx.tolist())
```

The response is then constructed:

```python
return {
    "attempts": attempt + 1,
    "mahalanobis": m,
    "assignments": [
        {
            "unit_id": unit_id,
            "group": (
                "treatment"
                if index in selected
                else "control"
            )
        }
        for index, unit_id
        in enumerate(req.unit_ids)
    ]
}
```

Example response:

```json
{
  "attempts": 6,
  "mahalanobis": 0.7428,
  "assignments": [
    {
      "unit_id": "user_001",
      "group": "control"
    },
    {
      "unit_id": "user_002",
      "group": "treatment"
    },
    {
      "unit_id": "user_003",
      "group": "control"
    },
    {
      "unit_id": "user_004",
      "group": "treatment"
    }
  ]
}
```

This means the first five candidate allocations were rejected and the sixth satisfied the balance threshold.

# 13. What happens when no assignment passes

If no allocation passes within `max_attempts`, the program raises:

```python
raise ValueError(
    "No acceptable allocation found; "
    "relax threshold or increase attempts"
)
```

FastAPI converts this into an HTTP 422 response.

A failure can mean:

* Threshold is unrealistically strict
* Too few experimental units
* Too many covariates
* Strong outliers
* Constant or redundant covariates
* Allocation ratio makes balance difficult

The threshold should be selected before inspecting candidate assignments.

# 14. Separate post-assignment balance endpoint

The project also provides:

```http
POST /api/v1/design/balance
```

It calculates standardized mean differences:

[
SMD_j =
\frac{
\bar X_{T,j}-\bar X_{C,j}
}{
\sqrt{
\frac{s_{T,j}^2+s_{C,j}^2}{2}
}
}
]

Current decision rule:

```python
balanced = abs(smd) < 0.1
```

Example request:

```json
{
  "control": {
    "age": [30, 35, 42],
    "historical_revenue": [1200, 1800, 2100]
  },
  "treatment": {
    "age": [32, 37, 40],
    "historical_revenue": [1300, 1750, 2200]
  }
}
```

It returns the SMD for every covariate and the largest absolute SMD.

Mahalanobis distance gives one overall balance score, while SMD shows which individual covariates remain imbalanced.

# 15. Important issue in the current formula

The code currently calculates:

[
M=d^T S^{-1}d
]

The Morgan–Rubin scaled Mahalanobis measure is generally expressed as:

[
M=
\frac{n_Tn_C}{n}
(\bar X_T-\bar X_C)^T
S^{-1}
(\bar X_T-\bar X_C)
]

The current implementation is therefore an unscaled Mahalanobis distance.

That means the default:

```python
max_mahalanobis = 1
```

does not have a consistent interpretation across different experiment sizes.

For a closer Morgan–Rubin implementation, the calculation should be:

```python
n_t = len(tidx)
n_c = len(cidx)
n = n_t + n_c

scaling_factor = (n_t * n_c) / n

m = float(
    scaling_factor
    * diff
    @ inv
    @ diff
)
```

The acceptance threshold should preferably be derived from:

* A prespecified acceptance probability, such as 1%
* The number of covariates
* A chi-square quantile
* Simulation of candidate allocations

For example:

```python
from scipy.stats import chi2

acceptance_probability = 0.01
number_of_covariates = x.shape[1]

threshold = chi2.ppf(
    acceptance_probability,
    df=number_of_covariates
)
```

This is more defensible than entering an arbitrary threshold of `1`.

# 16. Current implementation status

The backend rerandomization engine is functional, reproducible and available through `/api/v1/rerandomize`.

However, the current React “Sampling & assignment” tab calls the standard `/api/v1/randomize` endpoint. It mentions rerandomization, but it does not yet provide the full UI for:

* Selecting pre-treatment covariate columns
* Setting acceptance probability
* Reviewing the scaled Mahalanobis threshold
* Viewing rejected allocation counts
* Comparing before/after SMD
* Exporting the accepted assignment
* Freezing the assignment in PostgreSQL

Therefore, the rerandomization backend is integrated, but the rerandomization UI workflow is not yet complete.

For production Morgan–Rubin rerandomization, the next correction should be to use the scaled distance, derive the threshold from a prespecified acceptance probability, show individual SMDs, and persist the accepted assignment so units can never be reassigned.
