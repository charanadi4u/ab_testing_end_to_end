An A/A test was included to verify that the experiment pipeline does not report a treatment effect when both groups actually receive the same experience.

It was not used to measure the larger ATC button’s impact.

## A/B test versus A/A test

### A/B test

```text
Control group   → Existing product card
Treatment group → Product card with larger ATC button
```

Expected:

```text
A difference may exist because the experiences are different.
```

### A/A test

```text
Group A → Existing product card
Group A → Existing product card
```

Expected:

```text
No systematic difference because both groups receive the same experience.
```

If an A/A test repeatedly detects large or statistically significant differences, it can indicate problems in:

* Assignment logic
* KPI calculations
* Statistical-test implementation
* Event logging
* User identity handling
* Group contamination
* Data extraction
* Time-window handling

---

# What the project’s A/A test did

The project took only the original control users:

```python
source = frame[
    frame["is_control"] == 1
].copy()
```

That gave:

```text
Original control population = 5,000 users
```

All these users came from the same original experience:

```text
control_existing_card
```

The code then divided those control users into two new artificial groups using deterministic hashing:

```python
source["aa_arm"] = source["subject_key"].map(
    lambda key: assign_variant(
        str(key),
        "muse-product-card-v1:aa",
        0.50,
    )
)
```

The resulting A/A groups were:

```text
A/A Group A = 2,489 users
A/A Group B = 2,511 users
```

Both groups came from the original control population. Therefore, neither group received the larger ATC treatment.

## A/A hypothesis

```text
H0: ATC rate in A/A Group A = ATC rate in A/A Group B

H1: ATC rate in A/A Group A ≠ ATC rate in A/A Group B
```

Because ATC is binary, the same two-proportion testing logic was used.

---

# A/A result

| Result   |  Group A |  Group B |
| -------- | -------: | -------: |
| Users    |    2,489 |    2,511 |
| ATC rate | 13.2985% | 13.6201% |

The difference was:

```text
13.6201% − 13.2985%
= 0.3216 percentage points
```

The p-value was:

```text
p-value = 0.7391
alpha   = 0.05
```

Because:

```text
0.7391 > 0.05
```

we did not reject the A/A null hypothesis.

The result was:

```text
No unexpected difference detected.
```

This is what we would normally expect when two randomly created groups receive the same experience.

---

# Why the group sizes were not exactly equal

The A/A groups were assigned using stable hash bucketing.

Therefore:

```text
A/A Group A = 2,489
A/A Group B = 2,511
```

They were approximately 50:50 rather than exactly 50:50.

The difference is:

```text
22 users
```

That small variation is normal for hash-based assignment.

The original A/B synthetic data was deliberately created as exactly 5,000/5,000, but the A/A diagnostic used production-style deterministic hash assignment.

---

# What the A/A test checked

## 1. Assignment-code execution

It verified that the stable hashing process could divide users into independent groups.

## 2. Primary-KPI calculation

It verified that the pipeline calculated:

```text
ATC users / assigned users
```

separately for both groups.

## 3. Statistical-test implementation

It exercised the two-proportion testing path on groups where no treatment difference should exist.

## 4. False-positive behavior

The test checked whether this particular artificial split produced an unexpected statistically significant result.

It did not:

```text
p = 0.7391
```

## 5. End-to-end pipeline behavior

It confirmed that the project could perform:

```text
User assignment
→ group creation
→ KPI calculation
→ statistical comparison
→ p-value interpretation
```

without producing an obvious false treatment effect in this run.

The implementation is here:

[diagnostics.py](sandbox:/workspace/scratch/7287afc14d47/deliverables/muse-shopping-fastapi-python-stage-2/ab_testing_end_to_end/ab_testing/diagnostics.py)

---

# What the A/A test did not prove

An A/A test cannot prove that the entire experiment is perfectly randomized or error-free.

A non-significant A/A result does not guarantee:

* Assignment is correct in every production request
* Event logging is complete
* Cross-device identity resolution is correct
* Users cannot enter both variants
* Exposure logging is correct
* Future experiments will have no SRM
* All KPI SQL is correct
* There is no instrumentation bias

In this project, the A/A test is especially limited because the dataset is synthetic and already aggregated to one row per user.

It cannot test real production components such as:

```text
Frontend variant delivery
API assignment persistence
Event ingestion
Database joins
Late-arriving events
Timezone boundaries
Cross-device user identity
```

For that, a real A/A experiment should be run through the complete production system before launching the A/B experiment.

---

# A/A test versus SRM test

They check different things.

| Test     | Question                                                                       |
| -------- | ------------------------------------------------------------------------------ |
| A/A test | Do two groups receiving the same experience show an unexpected KPI difference? |
| SRM test | Do observed group counts match the planned allocation ratio?                   |

In this project:

```text
A/A p-value = 0.7391
Result       = No KPI difference detected

SRM p-value = 1.0
Result      = No sample-ratio mismatch detected
```

Both are implementation diagnostics. Neither is the treatment-effect test.

---

# Was A/A used in the final treatment decision?

No.

The A/A p-value was not combined with:

* The primary KPI p-value
* Secondary KPI p-values
* Holm correction
* MDE decision

The final treatment decision came from the actual A/B comparison:

```text
control_existing_card
versus
treatment_larger_atc
```

The A/A test appeared only in the diagnostic section.

## Simple summary

The reason for including A/A was:

> Before trusting a pipeline that says two different experiences are different, check whether it correctly says that two identical experiences are not detectably different.

In this synthetic project, the A/A test passed as a pipeline diagnostic, but it does not replace a real production A/A experiment or prove perfect randomization.
