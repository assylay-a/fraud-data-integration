# Model report

**The model is usable for customer A as long as it is retrained on recent fraud. An older version of the same model caught 3 of 2,036 frauds.**

## Feasibility

| Question | Customer A | Customer B |
| --- | --- | --- |
| Can card behaviour be profiled? | Yes | No, there is no card ID |
| Enough confirmed fraud? | 29,757 frauds | 473 frauds after duplicates, under our minimum of 1,000 |
| Enough history? | 29 years | 2 days |
| Labels complete? | No, whole periods are missing | No gaps visible in two days |
| Decision | Go with conditions | No-go |

A one-off model could still be trained on customer B's anonymised columns, as many public examples do. It could not be run on live payments without the customer's own anonymisation step, and it could never look at how a card behaves over time.

## Design

- **Model:** gradient boosted trees from scikit-learn, with 25 inputs. It is a baseline, not a tuned product.
- **Time order:** trained on January to August 2018, threshold set on September to November 2018, tested on January to 27 October 2019. December is skipped because its fraud would not have been confirmed yet.
- **No peeking:** merchant fraud history counts only frauds at least 30 days old. The issuer's answer to the current payment is left out.

## What went wrong with the old model

It was trained on 2015 and 2016, when most fraud was online. The fraud moved to foreign in-person payments and it had never seen any.

**The usual early warning did not work.** Score drift (PSI) stayed below 0.02 in every month, far under the usual 0.1 alarm level. Customers were spending as before and only the fraudsters had changed. The share of fraud caught showed the problem at once.

![Share of fraud caught each month](../results/monitoring.png)

## Monitoring to set up

| Signal | Check | Act when |
| --- | --- | --- |
| Fraud caught, by type and channel | Monthly, once labels arrive | It falls by 10 points |
| Alert rate | Daily | It leaves the agreed budget by a quarter |
| Label arrivals | Weekly | A busy week has no new fraud labels |
| Input and score drift | Monthly | PSI passes 0.1 |
| Random sample of payments that raised no alert | Monthly | It contains fraud nobody reported |

The "act when" values are starting points to agree with the customer.

## Limits

- The data is synthetic. Real fraud is less concentrated, and results would be lower.
- Frauds on negative amounts are not scored.
- The model has seen little recent online fraud. It caught 87.6% of fraud in December 2018, when some online fraud came back, against 98% or more in most months of 2019.
- Probabilities are not calibrated, so scores should be used to rank payments only.
