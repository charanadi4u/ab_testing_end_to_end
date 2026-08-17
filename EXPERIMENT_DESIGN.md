# Product-card A/B experiment design

## Decision and causal mechanism

Decide whether the larger add-to-cart button should replace the existing product-card design. Random assignment changes the button presentation; this should change add-to-cart behavior and may subsequently affect orders and revenue.

## Frozen protocol

| Property | Definition |
|---|---|
| Control | `control_existing_card` |
| Treatment | `treatment_larger_atc` |
| Eligibility | Users eligible to see the tested product card |
| Randomization unit | User |
| Allocation | 50% control / 50% treatment |
| Primary KPI | `add_to_cart_rate = users with >=1 ATC / assigned users` |
| Secondary KPI family | `revenue_per_user`, `orders_per_user`, `click_through_rate` |
| Alpha | 0.05 |
| Power | 0.80 |
| MDE | 0.02 absolute ATC-rate difference |
| Alternative | Two-sided |
| Stopping | Fixed horizon; no result-based peeking or early stopping |
| Analysis | Intention-to-treat at the assigned-user level |

Primary hypothesis:

- H0: treatment ATC rate − control ATC rate = 0.
- H1: treatment ATC rate − control ATC rate ≠ 0.

Launch-candidate rule: the primary effect must be statistically positive, its confidence interval must exclude zero in the favorable direction, and the point estimate must meet the prespecified 0.02 absolute MDE. Secondary KPIs support interpretation; they do not rescue a failed primary endpoint. Production launch also requires acceptable guardrails, which are unavailable in this synthetic dataset.

## Test selection

| KPI | Estimand | Method |
|---|---|---|
| `add_to_cart_rate` | Difference in user conversion probabilities | Two-proportion z-test and Newcombe-style 95% CI |
| `revenue_per_user` | Difference in mean user revenue | Welch test plus user-level bootstrap CI |
| `orders_per_user` | Difference in mean orders per randomized user | Welch test plus user-level bootstrap CI |
| `click_through_rate` | Difference in ratio-of-sums CTR | User-clustered delta-method CI/test |

Holm correction controls family-wise error across the three secondary KPIs. The single primary KPI is tested at alpha 0.05 without correction.

## Split selection

Use deterministic SHA-256 hashing of `experiment_salt:subject_key`. This gives stable assignment across devices and retries when the identity key is stable. Keep the salt/version fixed after launch. Do not use Python's built-in `hash()` because it can change between processes.

Use 50/50 because it minimizes variance for a fixed total sample when both arms have similar cost. Change the ratio only for documented capacity, risk, or cost constraints; then calculate sample size and SRM expectations using that planned ratio.

## Monitoring and finalization

During the fixed horizon monitor SRM, missing assignments, exposure failures, duplicate events, contamination, logging discontinuities, and serious operational guardrails. Do not repeatedly test the primary p-value. Freeze the final extract only after the required sample, minimum full-week duration, and outcome window have matured.

## CUPED and DiD

CUPED requires a predictive metric measured before assignment. DiD requires repeated pre/post outcomes and a credible parallel-trends assumption. The provided file contains neither. The pipeline therefore reports both methods as unavailable instead of using post-treatment impressions, clicks, ATCs, or purchases as adjustment covariates. Reusable implementations are included for a future valid schema.
