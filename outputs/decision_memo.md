# A/B Experiment Decision Memo

## 1. Prespecified protocol

- Business decision: Decide whether to launch the larger add-to-cart button on the product card.
- Control: `control_existing_card`
- Treatment: `treatment_larger_atc`
- Randomization/analysis unit: user
- Primary KPI: `add_to_cart_rate`
- Secondary KPI family: `revenue_per_user`, `orders_per_user`, `click_through_rate`
- Alpha: 0.05; power: 0.8; MDE: 2.00% absolute; alternative: two-sided
- Stopping: fixed_horizon; analyze by intention-to-treat after the fixed horizon and outcome maturation.

## 2. Data audit and implementation diagnostics

- Rows / unique users: 10,000 / 10,000
- Assignment window in this synthetic file: 2026-07-01 through 2026-07-28 (28 days)
- Data-quality status: PASS
- SRM: `no_mismatch_detected` (p=1, SRM alpha=0.001)
- A/A pipeline diagnostic: `no_difference_detected` (p=0.739056)

Balance tests are diagnostics, not proof that randomization is valid.

## 3. Sample size and duration

- Planning baseline: 13.46% control ATC rate
- Detectable target: 15.46%
- Required sample: 4,853 users per arm (9,706 total)
- Synthetic traffic proxy: 357.1 eligible users/day
- Fixed experiment collection period: 28 days
- Outcome maturation: 7 additional days
- Earliest final analysis: 35 calendar days after launch

The traffic estimate is a synthetic-file proxy. Replace it with pre-experiment production eligibility traffic before launch.

## 4. Primary result

- Control: 13.46%
- Treatment: 15.16%
- Absolute effect: 1.70%
- Relative lift: 12.63%
- 95% CI: [0.33%, 3.07%]
- Two-sided p-value: 0.0152092
- Prespecified MDE: 2.00% absolute

## 5. Secondary results

- `revenue_per_user`: control=3.319154, treatment=4.094112, effect=0.774958, 95% CI [0.046653, 1.498846], raw p=0.0363231, Holm p=0.0726462.
- `orders_per_user`: control=0.047400, treatment=0.058400, effect=0.011000, 95% CI [0.001400, 0.020200], raw p=0.0197843, Holm p=0.0593529.
- `click_through_rate`: control=0.113036, treatment=0.113018, effect=-0.000019, 95% CI [-0.004879, 0.004841], raw p=0.993919, Holm p=0.993919.

Holm correction is applied only across the three secondary KPIs. The single primary KPI is not multiplicity-adjusted.

## 6. CUPED and DiD suitability

- **CUPED**: not applicable — No genuine pre-period outcome is present. Post-assignment impressions/clicks/ATCs must not be used.
- **Difference-in-Differences**: not applicable — The file has one post-assignment row per user, not repeated pre/post outcomes; parallel trends cannot be assessed.

## 7. Decision

**do_not_launch_on_current_rule** — Primary KPI is statistically positive but the observed effect is smaller than the prespecified MDE.

The result is based on synthetic data and demonstrates the pipeline; it is not a real product launch recommendation. A production decision also requires valid eligibility/exposure logs, guardrail metrics, operational review, and a frozen analysis extract.
