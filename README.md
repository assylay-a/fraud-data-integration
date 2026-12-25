# Fraud data integration

Takes raw card data from two simulated customers, maps it to one schema, decides whether it is fit for fraud detection, then builds and monitors the rules and model that use it.

It covers the work of a fraud analytics consultant from first workshop to handover, on 24 million transactions, with SQL (DuckDB) and Python.

**[Customer summary in English](docs/customer-summary.en.md) · [Краткий отчёт на русском](docs/customer-summary.ru.md)**

## Main results

| | Customer A, card issuer | Customer B, European bank |
| --- | --- | --- |
| Data | 24.4 million synthetic transactions | 284,807 real, anonymised transactions |
| Health check | Go with conditions | No-go: no card ID, no dates |
| Issues found | [11, each with its evidence](results/customer_a_issues.md) | [Health report](results/customer_b_health.md) |

For customer A, fraud moved from online payments to in-person payments abroad. A model trained before the move caught 3 of 2,036 frauds. The same model trained on recent data caught 2,009. The usual drift alarm never went off, so the project also shows [what to monitor instead](docs/04-model-report.md).

![Share of fraud caught each month](results/monitoring.png)

Customer A's data is synthetic. The results show that the method works, not how much real fraud it would catch.

## What is where

| Work | Where |
| --- | --- |
| Understand the customer | [Discovery questionnaire](docs/01-discovery-questionnaire.md), [requirements](docs/02-requirements.md) |
| Map and transform the data | [`mappings/`](mappings), [`transform.py`](fraud_integration/transform.py) |
| Check data health | [`checks/`](checks), [health report](results/customer_a_health.md) |
| Behavioural features, counted without looking ahead | [`sql/features.sql`](sql/features.sql) |
| Tune rules against false alarms | [Strategy](docs/03-fraud-strategy.md), [`strategy.py`](fraud_integration/strategy.py) |
| Test, combine and monitor models | [Model report](docs/04-model-report.md), [monitoring](results/customer_a_monitoring.md) |
| Hand over | [Handover pack](docs/05-handover.md) |
| Score in real time | [`fraud_engine/`](fraud_engine), [replay results](results/customer_a_engine_replay.md) |

The real-time engine and the SQL features count card behaviour separately. On 134,903 payments, they agreed every time.

## Run it

    pip install -r requirements.txt
    python -m pytest                      # small generated sample, a few seconds
    python -m fraud_integration all       # downloads about 350 MB, needs about 10 GB of disk

The full run took about four minutes on a 4-core machine with 15 GB of memory. Everything in `results/` is written by it.

## Data

No data is stored in this repository. The run downloads it from the publishers.

- **Customer A:** [Credit Card Transactions](https://www.kaggle.com/datasets/ealtman2019/credit-card-transactions) by Erik Altman, IBM, under Apache 2.0. Described in [Synthesizing Credit Card Transactions](https://arxiv.org/abs/1910.03033).
- **Customer B:** [Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) by the Machine Learning Group of ULB, under the Open Database License and Database Contents License.

## What this is not

- It is not connected to Visa or Featurespace. Their platforms are only open to customers, so the [target schema](mappings/target_schema.yaml) and the scoring engine are stand-ins designed for this project.
- The customers, workshops and teams are simulated.
- It is not ready for production. The [handover pack](docs/05-handover.md) lists what is missing.
