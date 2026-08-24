what is covariate and covariate columns , can you please explain it ?

A covariate is a characteristic or variable that describes an experimental participant and might influence the experiment’s outcome.

In your Experiment Design Studio, covariates are mainly used to ensure that the control and treatment groups are similar before the experiment begins.

## Simple example

Suppose you are testing whether a new website design increases purchases.

Your primary outcome is:

```text
Did the customer purchase? Yes or No
```

However, purchase behavior may also be influenced by:

* Customer age
* Country
* Device type
* Historical spending
* Previous purchase count
* Customer tenure
* Previous conversion rate

These supporting characteristics are covariates.

## What are covariate columns?

Covariate columns are simply the dataset columns containing those characteristics.

Consider this dataset:

| user_id | age | country | previous_orders | historical_revenue | converted |
| ------- | --: | ------- | --------------: | -----------------: | --------: |
| U001    |  25 | India   |               2 |              1,500 |         1 |
| U002    |  38 | India   |               8 |              6,200 |         0 |
| U003    |  44 | USA     |              12 |              9,400 |         1 |
| U004    |  31 | UK      |               4 |              3,100 |         0 |

Possible covariate columns are:

```text
age
country
previous_orders
historical_revenue
```

These columns describe the users before treatment assignment.

The columns below have different roles:

| Column               | Role                          |
| -------------------- | ----------------------------- |
| `user_id`            | Randomization-unit identifier |
| `age`                | Covariate                     |
| `country`            | Covariate                     |
| `previous_orders`    | Covariate                     |
| `historical_revenue` | Covariate                     |
| `converted`          | Outcome or KPI                |

## Why covariates matter

Imagine randomization produces these groups:

| Characteristic             | Control | Treatment |
| -------------------------- | ------: | --------: |
| Average historical revenue |  ₹2,000 |    ₹6,000 |
| Average previous orders    |       2 |         9 |

The treatment group already contains stronger customers. If it produces more purchases, you will not know whether the improvement came from:

* The new website design, or
* Treatment customers already being more valuable.

Rerandomization uses covariates to search for a more balanced allocation:

| Characteristic             | Control | Treatment |
| -------------------------- | ------: | --------: |
| Average historical revenue |  ₹3,980 |    ₹4,020 |
| Average previous orders    |     5.4 |       5.5 |

Now the groups are more comparable before the experiment starts.

## Pre-treatment versus post-treatment covariates

This distinction is extremely important.

### Valid pre-treatment covariates

These are measured before users enter the experiment:

* Customer age
* Signup date
* Country
* Device used before assignment
* Revenue during the previous 30 days
* Purchases during the previous 90 days
* Previous conversion rate
* Historical sessions

These can be used for:

* Stratified randomization
* Rerandomization
* Covariate-balance checks
* CUPED
* Regression adjustment

### Invalid post-treatment variables

These occur after the user receives control or treatment:

* Clicks during the experiment
* Ads viewed during the experiment
* Purchases during the experiment
* Session duration after treatment
* Revenue generated after treatment
* Add-to-cart events after treatment

These should not be used to create or adjust the primary experimental groups because treatment may have caused them.

## Covariates versus KPIs

They are not the same.

| Item          | When measured    | Purpose                                                |
| ------------- | ---------------- | ------------------------------------------------------ |
| Covariate     | Before treatment | Describe participants and improve balance or precision |
| Primary KPI   | After treatment  | Main decision-driving outcome                          |
| Secondary KPI | After treatment  | Explain how behavior changed                           |
| Guardrail KPI | After treatment  | Ensure treatment did not cause harm                    |

Example:

```text
Covariate:
Revenue generated in the 30 days before the experiment

Primary KPI:
Revenue generated during the experiment
```

They may represent similar business concepts, but they relate to different periods.

## Numerical and categorical covariates

### Numerical covariates

These already contain numbers:

```text
age
historical_revenue
previous_orders
customer_tenure_days
previous_sessions
```

They can be passed to the current rerandomization program after missing values and outliers are handled.

### Categorical covariates

These contain categories:

```text
country
device_type
subscription_plan
customer_segment
```

They must normally be encoded before being passed to the current NumPy calculation.

For example:

| user_id | device_type |
| ------- | ----------- |
| U001    | Mobile      |
| U002    | Desktop     |
| U003    | Tablet      |

One-hot encoding produces:

| user_id | device_mobile | device_desktop | device_tablet |
| ------- | ------------: | -------------: | ------------: |
| U001    |             1 |              0 |             0 |
| U002    |             0 |              1 |             0 |
| U003    |             0 |              0 |             1 |

These encoded columns can then be used as covariates.

## How the project receives covariates

The rerandomization endpoint expects a matrix:

```json
{
  "unit_ids": [
    "U001",
    "U002",
    "U003",
    "U004"
  ],
  "covariates": [
    [25, 2, 1500],
    [38, 8, 6200],
    [44, 12, 9400],
    [31, 4, 3100]
  ],
  "experiment_salt": "checkout-redesign-v1",
  "treatment_share": 0.5,
  "max_mahalanobis": 1.0,
  "max_attempts": 1000
}
```

The covariate order in this example is:

```text
[age, previous_orders, historical_revenue]
```

Therefore:

```text
U001 → age 25, previous orders 2, revenue 1500
U002 → age 38, previous orders 8, revenue 6200
```

The current API receives only the numerical matrix, so the column order must be documented separately. A more production-ready request should include column names explicitly.

For example:

```json
{
  "unit_ids": ["U001", "U002"],
  "covariate_names": [
    "age",
    "previous_orders",
    "historical_revenue"
  ],
  "covariates": [
    [25, 2, 1500],
    [38, 8, 6200]
  ]
}
```

## Which covariates should you select?

Good covariates should:

1. Be measured before treatment.
2. Potentially predict the primary KPI.
3. Be reliably recorded.
4. Have limited missing values.
5. Not be caused by treatment.
6. Not be nearly identical to another selected covariate.
7. Have enough variation across participants.
8. Be selected before viewing experimental outcomes.

You should not simply add every available column. Too many noisy or redundant covariates can make rerandomization unnecessarily difficult.

## Easy way to remember

Think of it this way:

> Covariates describe who the participants were before the experiment. KPIs measure what happened after the experiment.

For an e-commerce experiment:

```text
Before experiment:
historical purchases → covariate

During experiment:
new purchases → primary or secondary KPI
```
