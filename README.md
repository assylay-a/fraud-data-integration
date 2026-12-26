# Fraud data integration

This project takes raw card data from two simulated customers, maps it to one schema, decides whether it is fit for fraud detection, then tunes rules and tests models on it. It covers a fraud analytics consultant's work from first workshop to handover, using SQL (DuckDB) and Python.

**Main finding:** fraud in the larger dataset moved from online payments to in-person payments abroad. A model trained before the move caught 3 of 2,036 frauds. The same model trained on recent data caught 2,009.

Made by [Assylay Amangeldiyeva](https://github.com/assylay-a) with the help of Claude, Anthropic's AI assistant.

Customer summary: [English](docs/customer-summary.en.md) · [Русский](docs/customer-summary.ru.md)

**Contents:** [1. Data sources](#1-data-sources) · [2. Methods](#2-methods) · [3. Results](#3-results) · [4. Discussion](#4-discussion) · [5. Run it](#5-run-it) · [6. Repository guide](#6-repository-guide) · [References](#references)

## 1. Data sources

| | Customer A, card issuer | Customer B, European bank |
| --- | --- | --- |
| Dataset | [Credit Card Transactions](https://www.kaggle.com/datasets/ealtman2019/credit-card-transactions) | [Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) |
| Publisher | Erik Altman, IBM | Machine Learning Group, Université Libre de Bruxelles (ULB), with Worldline |
| Real or synthetic | Synthetic, from a simulation of US consumers [1] | Real, anonymised by the publisher [2] |
| Transactions | 24,386,900 | 284,807 |
| Period | January 1991 to February 2020 | Two days in September 2013 |
| Labelled frauds | 29,757 | 492 |
| Contents | 15 transaction columns, plus files for 6,146 cards and 2,000 users | Time, amount, fraud label and 28 principal components |
| Licence | Apache 2.0 | Open Database License and Database Contents License |

No data is stored in this repository. The code downloads each file from the pages above.

## 2. Methods

### 2.1 Data integration

1. **Load.** Every column is loaded as text, so nothing changes silently.
2. **Map.** One file per customer maps each source column to a [target schema](mappings/target_schema.yaml) of 19 fields and marks the mapping as confirmed, assumed or unavailable ([customer A](mappings/customer_a.yaml), [customer B](mappings/customer_b.yaml)).
3. **Transform.** Dates and amounts are converted, ZIP codes repaired, and card numbers replaced by salted SHA-256 tokens. Security codes never reach the target tables.
4. **Reject.** Duplicates and unusable rows go to a separate table with a reason.

### 2.2 Data health check

[Seventeen SQL checks](checks/health.yaml) cover completeness, uniqueness, reconciliation, history length and fraud labels. A failed blocking check gives a no-go, and a failed warning gives a go with conditions. Only customers without a no-go continue.

### 2.3 Behavioural features

The model uses [25 inputs](fraud_integration/features.py), built in [SQL window functions](sql/features.sql):

| Group | Examples |
| --- | --- |
| Payment | Amount, merchant category, online or in person, foreign, hour |
| Card activity | Attempts in 10 minutes, 1 hour and 24 hours, spend in 24 hours, recent declines |
| Unusual for the card | Amount against its 30-day average, first use of a merchant, category or country |
| Movement | Used in person in two states or countries within 3 hours |
| Merchant | Confirmed frauds and payments over 60 days |

Features use only what was known before the payment. Merchant fraud counts wait 30 days, the assumed time to confirm a fraud.

### 2.4 Study design

Data is split by time, never at random, so each approach is tested on payments made after those it learned from.

| Window | Dates | Purchases | Frauds | Used for |
| --- | --- | --- | --- | --- |
| Old training | April 2015 to December 2016 | 2,849,015 | 6,614 | The model that is left to age |
| Training | January to August 2018 | 1,091,574 | 1,478 | Rules and the new model |
| Tuning | September to November 2018 | 408,373 | 717 | Alert thresholds |
| Test | 1 January to 27 October 2019 | 1,348,518 | 2,036 | Results below |

Months without fraud labels are left out. December 2018 is skipped because its frauds would not all have been confirmed when the test starts.

### 2.5 Fraud detection

- **Rules.** Eleven [candidate rules](rules/behaviour_rules.yaml), most with several thresholds. They are added one at a time, best precision on *extra* alerts first, until the alert budget is used.
- **Models.** Gradient boosted trees (scikit-learn's `HistGradientBoostingClassifier`: 200 trees, learning rate 0.06, up to 31 leaves). The old and new models differ only in their training window.
- **Combination.** One budget is split between rules and model, using the split that catches the most fraud on the tuning window.
- **Alert budget.** 0.25% of purchases, an assumption to agree with a real customer.
- **Real-time check.** The [rules engine](fraud_engine) replays one month, payment by payment, and its counts are compared with the SQL features.

### 2.6 Measures

| Measure | Meaning |
| --- | --- |
| Fraud caught (recall) | Share of frauds that raised an alert |
| Precision | Share of alerts that are fraud |
| False alarms per fraud | Genuine payments alerted for each fraud caught |
| Average precision | Quality of the ranking across all thresholds. Suits rare events better than accuracy |
| Population stability index (PSI) | How far a month's scores or inputs moved from the training data. Above 0.1 is usually worth a look |

## 3. Results

### 3.1 Data health

| | Customer A | Customer B |
| --- | --- | --- |
| Rows loaded | 24,386,834 | 283,726 |
| Rows rejected, all exact duplicates | 66 | 1,081 |
| Decision | **Go with conditions** | **No-go** |
| Main reason | Fraud labels are missing for whole periods | No card ID and no dates |
| Details | [Health report](results/customer_a_health.md), [11 issues](results/customer_a_issues.md) | [Health report](results/customer_b_health.md) |

### 3.2 How fraud changed

In 2016, 85% of customer A's purchase fraud was online. In 2019, all of it was in person at foreign merchants, which received under 1% of purchases.

### 3.3 Detection on the test window

| Approach | Fraud caught | Precision | False alarms per fraud | Purchases alerted |
| --- | --- | --- | --- | --- |
| New model | 98.7% | 45.7% | 1.2 | 0.33% |
| Rules only | 87.3% | 38.6% | 1.6 | 0.34% |
| Old model plus rules | 43.4% | 23.8% | 3.2 | 0.28% |
| Old model | 0.1% | 0.1% | 1,252 | 0.28% |

Adding rules to the new model caught no extra fraud on the tuning window, so the combination is the new model alone. [Full detection results](results/customer_a_detection.md)

![Fraud caught against share of payments alerted](results/tradeoff.png)

### 3.4 Monitoring

The old model caught under 4% of fraud in every labelled month but two. Its score PSI never passed 0.02. [Monthly figures](results/customer_a_monitoring.md)

![Share of fraud caught each month](results/monitoring.png)

### 3.5 Real-time check

The engine and the SQL features agreed on all 134,903 purchases replayed. The engine's untuned starter rules caught none of that month's 138 frauds, and 11 of its 22 rules lacked the data to run. [Replay results](results/customer_a_engine_replay.md)

## 4. Discussion

### 4.1 What the results mean

- **Recent training data mattered more than anything else.** The two models are identical apart from their training window.
- **Drift alarms can miss a failing model.** PSI looks at all payments, and genuine customers had not changed. Only the share of fraud caught showed the problem.
- **Rules are a useful safety net.** They caught far more than the old model. Combining them with it was worse than rules alone, because the old model wasted much of the alert budget.
- **A no-go is a result.** Customer B's data can train a one-off model, but it cannot support card behaviour profiles.

### 4.2 Limitations

- **Customer A is synthetic.** The results show that the method works, not how much real fraud it would catch.
- **The test is easier than real life.** Every fraud in both the training and test windows was in person and abroad.
- **Missing labels may hide fraud.** Online fraud may have stopped being labelled in 2019 instead of stopping.
- **The rule list is not fully blind.** It was written after seeing yearly fraud totals that included 2019, which may flatter the rules.
- **Alert rates drifted.** They ended above the 0.25% budget, because thresholds were fixed before the test.
- **Some fraud is out of scope.** 51 frauds on negative amounts in the test window were not scored.

### 4.3 Next steps

- Confirm with the customer whether the move from online fraud is real.
- Add device, IP address and 3-D Secure data to cover online fraud.
- Retrain on a schedule, and measure fraud caught by channel every month.
- Calibrate the model's scores before using them as probabilities.

## 5. Run it

    pip install -r requirements.txt
    python -m pytest                      # small generated sample, a few seconds
    python -m fraud_integration all       # downloads about 350 MB, needs about 10 GB of disk

The full run takes a few minutes on a 4-core machine with 15 GB of memory, and writes everything in `results/`. The published results used Python 3.13, DuckDB 2.0.1, pandas 3.1.2 and scikit-learn 1.10.0.

## 6. Repository guide

| Folder or file | Contents |
| --- | --- |
| [`docs/`](docs) | [Discovery questionnaire](docs/01-discovery-questionnaire.md), [requirements](docs/02-requirements.md), [fraud strategy](docs/03-fraud-strategy.md), [model report](docs/04-model-report.md), [handover pack](docs/05-handover.md) |
| [`mappings/`](mappings) | Target schema and one mapping file per customer |
| [`checks/`](checks) | Health checks and the queries behind the issue log |
| [`sql/`](sql), [`rules/`](rules) | Behavioural features and fraud rules |
| [`fraud_integration/`](fraud_integration) | The pipeline |
| [`fraud_engine/`](fraud_engine) | The real-time rules engine |
| [`results/`](results) | Reports and charts |
| [`tests/`](tests) | Automated tests |

This project is not connected to Visa or Featurespace. Their platforms are only open to customers, so the target schema and scoring engine are stand-ins designed for this project. The customers, workshops and teams are simulated.

## References

1. Altman, E. R. (2019). [Synthesizing Credit Card Transactions](https://arxiv.org/abs/1910.03033). arXiv:1910.03033.
2. Dal Pozzolo, A., Caelen, O., Johnson, R. A. and Bontempi, G. (2015). Calibrating Probability with Undersampling for Unbalanced Classification. IEEE Symposium on Computational Intelligence and Data Mining (CIDM). The citation requested on the [dataset page](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud).
