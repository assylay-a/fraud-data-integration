# Model report

**The model is usable for customer A as long as it is retrained on recent fraud. An older version of the same model caught 3 of 2,036 frauds.**

Data: [Credit Card Transactions](https://www.kaggle.com/datasets/ealtman2019/credit-card-transactions) by Erik Altman, IBM (customer A, synthetic), and [Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) by ULB (customer B, real and anonymised).

## Method

- **Feasibility first.** Each customer's data is checked for card IDs, dates, labels, history and at least 1,000 frauds before any model is trained.
- **Model.** Gradient boosted trees from scikit-learn, with 25 inputs. It is a baseline, not a tuned product.
- **Settings.** 200 trees, learning rate 0.06, up to 31 leaves, at least 100 payments per leaf, L2 penalty of 1.
- **Two versions.** The old model learned from April 2015 to December 2016, the new one from January to August 2018. Nothing else differs.
- **Time order.** Thresholds were set on September to November 2018 and tested on 1 January to 27 October 2019. December is skipped because its fraud would not all have been confirmed yet.
- **No peeking.** Merchant fraud history counts only frauds at least 30 days old. The issuer's answer to the current payment is left out.

## Results

### Feasibility

| Question | Customer A | Customer B |
| --- | --- | --- |
| Can card behaviour be profiled? | Yes | No, there is no card ID |
| Enough confirmed fraud? | Yes, 29,757 | No, 473 after duplicates |
| Enough history? | Yes, 29 years | No, 2 days |
| Labels complete? | No, whole periods are missing | No gaps visible in two days |
| **Decision** | **Go with conditions** | **No-go** |

### Quality on the test period

| Model | Average precision | ROC AUC | Fraud caught at the budget |
| --- | --- | --- | --- |
| New model | 0.918 | 0.998 | 2,009 of 2,036 |
| Old model | 0.003 | 0.648 | 3 of 2,036 |

A model that guessed at random would have an average precision of about 0.002, the fraud rate.

### Month by month

![Share of fraud caught each month](../results/monitoring.png)

The old model's score drift (PSI) stayed below 0.02 in every month, far under the usual 0.1 alarm level. [Monthly figures](../results/customer_a_monitoring.md)

## Discussion

### Why the old model failed

It was trained when most fraud was online, and had seen no fraud on foreign payments. Drift checks missed this because customers were spending as before and only the fraudsters had changed. The share of fraud caught showed the problem at once.

### What to monitor

| Signal | Check | Act when |
| --- | --- | --- |
| Fraud caught, by type and channel | Monthly, once labels arrive | It falls by 10 points |
| Alert rate | Daily | It leaves the agreed budget by a quarter |
| Label arrivals | Weekly | A busy week has no new fraud labels |
| Input and score drift | Monthly | PSI passes 0.1 |
| Random sample of payments that raised no alert | Monthly | It contains fraud nobody reported |

The "act when" values are starting points to agree with the customer.

### Limits

- The data is synthetic, and every fraud in both the training and test periods was in person and abroad. Real fraud is more varied, so results would be lower.
- The new model has learned no online fraud. It caught 87.6% of fraud in December 2018, when some online fraud came back, against about 98% or more in 2019.
- Frauds on negative amounts are not scored.
- Scores are not calibrated, so use them only to rank payments.
- Customer B's anonymised columns could train a one-off model, as many public examples do. It could not follow how a card behaves over time.
