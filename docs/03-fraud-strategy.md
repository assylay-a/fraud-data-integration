# Fraud strategy for customer A

**Recommendation: run the new model as the main detector and keep the three rules running beside it in shadow mode.** The model caught more fraud with fewer false alarms, but the rules are what would have protected the customer while the old model was failing.

Full figures are in [the detection results](../results/customer_a_detection.md).

## What the history shows

- **Fraud moved.** In 2016, 85% of purchase fraud was online. In 2019, all of it was in person at foreign merchants.
- **It is concentrated.** Foreign payments were under 1% of purchases in 2019 and held all of the labelled purchase fraud.
- **Generic rules miss it.** The untuned starter rules caught none of September 2019's 138 frauds, because they had no rule for foreign in-person payments.

## How the rules were chosen

1. Eleven candidate rules were written on behavioural features, with several thresholds each.
2. Rules were added one at a time, taking the one with the best precision on alerts not already raised by another rule.
3. Selection stopped when the alert budget was used up.

Three rules survived. Two follow merchants with recent confirmed fraud, and one flags large foreign payments.

## Balance with false alarms

At the 0.25% budget, the rules raise 1.6 false alarms for each fraud caught and the new model raises 1.2. Doubling the budget lifts the model from 98.7% to only 99.6%, so more alerts buy little here.

Actual alert rates in the test period were higher than the budget, at 0.34% for the rules and 0.33% for the model. Thresholds need resetting regularly if the team's capacity is fixed.

## Combining rules and the model

| Situation | What happened | Advice |
| --- | --- | --- |
| New model plus rules | On the tuning period, giving rules part of the budget caught no extra fraud | Let the model use the whole budget |
| Old model plus rules | Fraud caught rose from 0.1% to 43.4% | Rules limit the damage from a failing model |
| Rules only | 87.3% caught | Better than the old model with rules, because the old model wasted most of the budget |

The split between the old model and the rules was set on a period that included a short return of online fraud in November 2018. It flattered the old model. This is why a tuning period should be checked for unusual months.

## Next questions for the customer

- Is foreign in-person fraud really new, or is online fraud no longer being labelled?
- What does it cost to interrupt a genuine traveller?
- Can device and 3-D Secure data be sent, so that online fraud is covered if it returns?
