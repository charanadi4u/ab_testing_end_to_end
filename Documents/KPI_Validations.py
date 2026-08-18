Yes, you should validate whether the KPIs are suitable—but there is no single statistical test that automatically selects the correct primary KPI.

KPI selection must be completed before examining the treatment-versus-control results. Selecting KPIs because they produced favorable p-values is p-hacking and makes the experiment conclusions unreliable.

## 1. Eight primary KPIs is usually too many

For most A/B tests, the recommended structure is:

| Classification              | Recommended number | Purpose                                  |
| --------------------------- | -----------------: | ---------------------------------------- |
| Primary KPI                 |                  1 | Determines the final experiment decision |
| Confirmatory secondary KPIs |                2–4 | Explain supporting business effects      |
| Guardrail KPIs              |          As needed | Detect harmful effects                   |
| Exploratory KPIs            |  Remaining metrics | Generate future hypotheses               |

For your shopping experiment, a reasonable structure would be:

* Primary: `add_to_cart_rate`
* Secondary: `revenue_per_user`, `orders_per_user`, `click_through_rate`
* Guardrails: cancellation rate, return rate, page latency, error rate
* Exploratory: the remaining metrics

Secondary KPIs should not rescue an experiment when its primary KPI fails, unless you defined such a rule before launching the experiment.

## 2. How to validate each KPI

Use these pre-experiment checks.

### Business suitability

For every KPI, confirm:

* Is it directly connected to the experiment hypothesis?
* Would a change in this KPI affect the launch decision?
* Is its desired direction clear?
* Can the treatment influence it during the experiment?
* Is it resistant to manipulation?

For example, if you change the add-to-cart button, `add_to_cart_rate` is causally closer to the treatment than long-term customer lifetime value.

### Definition and instrumentation

Every metric should have a frozen definition containing:

* Numerator
* Denominator
* Eligibility conditions
* Analysis unit: user, session, order, or impression
* Measurement window
* Duplicate-event handling
* Missing-event handling
* Outlier handling

Example:

[
ATC\ Rate =
\frac{\text{eligible users with at least one add-to-cart}}
{\text{eligible exposed users}}
]

Write automated data tests for:

* Missing user or experiment identifiers
* Duplicate events
* Impossible values such as negative revenue
* Users appearing in multiple variants
* Events occurring before assignment
* Delayed or incomplete events
* Denominator changes between variants

### Historical stability

Using historical data, examine:

* Baseline mean or conversion rate
* Daily and weekly variation
* Seasonality
* Missing-data rate
* Outlier sensitivity
* Metric variance
* Logging changes
* Sample coverage

A metric that changes dramatically because of weekends, reporting delays, or tracking failures may not be a reliable primary KPI.

### Sensitivity and power

Calculate sample size separately for every confirmatory KPI using its:

* Baseline value
* Variance
* Minimum detectable effect
* Alpha
* Power
* Planned allocation ratio

A KPI requiring millions of users to detect a commercially useful effect may be unsuitable for a short experiment.

For multiple confirmatory KPIs, required experiment size must account for the hardest-to-detect metric and the declared joint success rule.

### A/A testing

An A/A test checks the experiment platform when both variants are identical.

Across many A/A simulations or historical random splits, verify:

* Estimated lift is centered around zero
* False-positive rate is approximately the selected alpha
* P-values are approximately uniform
* Sample ratio mismatch is not detected
* Metric distributions are similar across random groups

One non-significant A/A test is not sufficient. Repeated A/A simulations are much more informative.

### Correlation and redundancy

Calculate correlations among the KPI candidates.

If several metrics measure almost the same behavior—for example, orders per user, conversion rate and purchasers per user—you may not need all of them as primary KPIs.

Correlation does not decide which KPI is correct. It helps identify redundancy and supports multiple-testing and joint-power planning.

## 3. If you keep eight primary KPIs

You must define exactly what constitutes experiment success.

### Rule A: Any one KPI can declare success

This has a serious false-positive problem. With eight independent tests at 5%:

[
P(\text{at least one false positive})
=1-(1-0.05)^8
\approx 33.7%
]

Use family-wise error correction such as Holm or Bonferroni.

A simple Bonferroni threshold is:

[
\alpha_i=\frac{0.05}{8}=0.00625
]

Holm correction is normally more powerful than ordinary Bonferroni.

```python
from statsmodels.stats.multitest import multipletests

reject, adjusted_pvalues, _, _ = multipletests(
    primary_pvalues,
    alpha=0.05,
    method="holm",
)
```

These must be eight prespecified KPIs. This procedure should not be used to search through numerous metrics and subsequently label the winning metric as primary.

### Rule B: All eight KPIs must improve

This is an all-must-pass or co-primary endpoint rule:

```python
experiment_success = all(
    result.p_value < 0.05
    and result.effect > 0
    and result.effect >= result.minimum_effect
    for result in primary_results
)
```

This produces a very strict decision rule. The required sample size is generally larger because you need adequate joint power—the probability that all eight metrics pass. KPI correlations must be considered, usually through simulation.

### Rule C: Ordered primary KPIs

A fixed-sequence procedure is often easier to interpret:

1. Test KPI 1 at alpha 0.05.
2. Only if KPI 1 passes, test KPI 2.
3. Continue through the predefined order.
4. Stop when one KPI fails.

This preserves the error rate when the order is fixed before the experiment.

### Rule D: Composite KPI

You could create one combined score only when its components have a defensible business meaning.

Do not simply average unrelated KPIs such as ATC rate, revenue, latency and return rate. The weighting, scaling and direction must be defined and validated before launch.

## 4. Handling ten secondary KPIs

Divide the secondary metrics into two groups.

### Confirmatory secondary metrics

Use Holm correction and preferably test them only after the primary KPI passes.

```python
if primary_result.p_value < 0.05:
    reject, adjusted_pvalues, _, _ = multipletests(
        secondary_pvalues,
        alpha=0.05,
        method="holm",
    )
```

### Exploratory secondary metrics

For hypothesis generation, use Benjamini–Hochberg false-discovery-rate control:

```python
reject, adjusted_pvalues, _, _ = multipletests(
    exploratory_pvalues,
    alpha=0.05,
    method="fdr_bh",
)
```

Clearly report these results as exploratory; they should normally be confirmed in a future experiment.

## 5. Recommended KPI selection record

Create a table like this before running the experiment:

| KPI          | Role      | Definition                     |                Baseline |            MDE | Direction | Test                     | Multiplicity family |
| ------------ | --------- | ------------------------------ | ----------------------: | -------------: | --------- | ------------------------ | ------------------- |
| ATC rate     | Primary   | Users with ATC / exposed users |                  13.46% |          +2 pp | Higher    | Two-proportion z-test    | Primary             |
| Revenue/user | Secondary | Revenue / exposed users        | Calculated historically |        Defined | Higher    | Bootstrap or robust test | Secondary           |
| Orders/user  | Secondary | Orders / exposed users         | Calculated historically |        Defined | Higher    | Bootstrap or count model | Secondary           |
| CTR          | Secondary | Clicks / impressions           | Calculated historically |        Defined | Higher    | Proportion test          | Secondary           |
| Return rate  | Guardrail | Returned orders / orders       | Calculated historically | Harm threshold | Lower     | Proportion test          | Guardrail           |

## Recommendation for your project

Keep `add_to_cart_rate` as the single primary KPI if the experiment changes product cards or add-to-cart controls. Treat revenue, orders and CTR as supporting secondary KPIs. Classify reliability, cancellation, returns, latency and similar measures as guardrails.

Only use eight primary KPIs if the business decision genuinely requires all eight or if you have a prespecified hierarchical testing order. Otherwise, it will make the experiment harder to power, harder to interpret and more vulnerable to false-positive conclusions.
