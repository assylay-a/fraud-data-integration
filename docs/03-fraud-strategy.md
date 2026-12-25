# Fraud strategy for customer A

**Recommendation: run the new model as the main detector and keep the three rules running beside it in shadow mode.** The model caught more fraud with fewer false alarms, but the rules are what would have protected the customer while the old model was failing.

Data: [Credit Card Transactions](https://www.kaggle.com/datasets/ealtman2019/credit-card-transactions) by Erik Altman, IBM. Synthetic, Apache 2.0.

## Method

1. Eleven candidate rules were written on behavioural features, most with several thresholds.
2. Rules were added one at a time on January to August 2018, taking the one with the best precision on alerts not already raised by another rule.
3. Selection stopped when no useful rule fitted the alert budget of 0.25% of purchases.
4. The chosen rules were tested on 1 January to 27 October 2019, alone and combined with each model.

## Results

### Where the fraud is

| | 2016 | 2019 |
| --- | --- | --- |
| Share of purchase fraud that was online | 85% | 0% |
| Foreign in-person frauds | 0 | 2,036 |

Foreign payments were under 1% of purchases in 2019. The untuned starter rules caught none of September 2019's 138 frauds, because none of them looks at foreign in-person payments.

### Rules chosen

| Rule | Extra fraud caught in training | Precision of extra alerts |
| --- | --- | --- |
| Merchant where at least 20% of recent payments were fraud | 601 | 74.8% |
| Foreign payment of at least 400 | 51 | 29.8% |
| Foreign merchant with at least 5 confirmed frauds in 60 days | 543 | 31.2% |

### Performance on the test period

| Approach | Fraud caught | False alarms per fraud | Purchases alerted |
| --- | --- | --- | --- |
| New model | 98.7% | 1.2 | 0.33% |
| Rules only | 87.3% | 1.6 | 0.34% |
| Old model plus rules | 43.4% | 3.2 | 0.28% |

Doubling the budget lifts the new model from 98.7% to only 99.6%. All figures are in the [detection results](../results/customer_a_detection.md).

## Discussion

- **New model plus rules.** On the tuning period, giving rules part of the budget caught no extra fraud. The model should use the whole budget while it is fresh.
- **Old model plus rules.** Rules lifted fraud caught from 0.1% to 43.4%, but rules alone did better. The split was set on a period with a short return of online fraud in November 2018, which flattered the old model. Check tuning periods for unusual months.
- **Thresholds.** Alert rates ended above the budget. They need resetting regularly if the team's capacity is fixed.
- **Limits.** The candidate rules were written after seeing yearly fraud totals that included 2019, so their results may be slightly flattering.

### Questions for the customer

- Is foreign in-person fraud really new, or is online fraud no longer being labelled?
- What does it cost to interrupt a genuine traveller?
- Can device and 3-D Secure data be sent, so that online fraud is covered if it returns?
