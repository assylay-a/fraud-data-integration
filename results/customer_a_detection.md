# Customer A: fraud detection results

Purchases only. Rules and models were built on 2018-01-01 to 2018-08-31, alert thresholds were set on 2018-09-01 to 2018-11-30 for a budget of 0.25% of payments, and everything below was measured on 2019-01-01 to 2019-10-27.

## Results on the test period

| Approach | Alerts | Alert rate | Fraud caught | Fraud value caught | Alerts that are fraud | False alarms per fraud |
| --- | --- | --- | --- | --- | --- | --- |
| Rules only | 4,603 | 0.34% | 1,778 of 2,036 (87.3%) | 89.5% | 38.6% | 1.6 |
| New model | 4,396 | 0.33% | 2,009 of 2,036 (98.7%) | 98.1% | 45.7% | 1.2 |
| Old model | 3,758 | 0.28% | 3 of 2,036 (0.1%) | 0.1% | 0.1% | 1251.7 |
| Old model plus rules | 3,713 | 0.28% | 884 of 2,036 (43.4%) | 55.8% | 23.8% | 3.2 |

Thresholds were fixed before the test period, so alert rates there drift from the budget.

The old model is the same model trained on 2015-04-01 to 2016-12-31. The data is synthetic, so these figures show that the method works, not how much real fraud it would catch. The list of candidate rules was written after looking at yearly fraud totals that included 2019, so the rule results may be slightly flattering.

## Chosen rules

| Rule | Description | Extra alerts | Extra fraud caught | Precision of extra alerts |
| --- | --- | --- | --- | --- |
| `risky_merchant_rate` | Merchant where at least 0.2 of recent payments were fraud | 803 | 601 | 74.8% |
| `foreign_amount` | Foreign payment of at least 400 | 171 | 51 | 29.8% |
| `foreign_risky_merchant` | Foreign merchant with at least 5 confirmed frauds in 60 days | 1,742 | 543 | 31.2% |

Counts are from the training period. "Extra" means not already caught by a rule above it.

## Fraud caught at other alert budgets

![Fraud caught against share of payments alerted](tradeoff.png)

| Budget | Rules only | New model | Old model |
| --- | --- | --- | --- |
| 0.05% | 4.6% | 30.3% | 0.0% |
| 0.10% | 43.4% | 70.1% | 0.0% |
| 0.25% | 87.3% | 98.7% | 0.1% |
| 0.50% | 97.8% | 99.6% | 0.9% |
| 1.00% | 97.8% | 99.8% | 2.6% |

## Model quality

| Model | Average precision | ROC AUC | Fraud rate |
| --- | --- | --- | --- |
| New model, test period | 0.918 | 0.998 | 0.15% |
| Old model, test period | 0.003 | 0.648 | 0.15% |

## Not covered

51 frauds in the test period are on negative amounts. They are not scored and not counted above.
