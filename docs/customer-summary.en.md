# Customer A: summary for the fraud team

[Русская версия](customer-summary.ru.md)

**Your data is ready for fraud detection, on four conditions. A model trained on recent fraud caught 98.7% of the fraud in our test, with 1.2 false alarms for each fraud caught.**

The customer is simulated and the data is synthetic, so these figures show the method, not what you would see in production.

## What we received

We received 24,386,900 transactions. All but 66 exact duplicates were loaded, and every row is accounted for.

## What we need from you before go-live

1. **Explain the gaps in fraud labels.** No fraud is marked on purchases from January to October 2017, or after 27 October 2019.
2. **Confirm that fraud moved abroad.** In 2016, 85% of purchase fraud was online. In 2019, all of it was in person outside the US.
3. **Stop sending card numbers and security codes.** Please send tokens.
4. **Tell us what negative amounts mean.** There are 1.2 million of them, mostly at service stations and convenience shops.

## What we found

| Approach | Fraud caught | False alarms per fraud caught |
| --- | --- | --- |
| New model, trained on 2018 | 98.7% | 1.2 |
| Three tuned rules | 87.3% | 1.6 |
| Old model, trained on 2015 and 2016 | 0.1% | 1,252 |

The test covers purchases from January to 27 October 2019.

The old model failed because fraud changed and the model did not. Its usual drift alarm stayed silent, because ordinary customers were spending as before.

## What we recommend

- Use the new model as the main detector, and run the three rules beside it as a safety net.
- Measure the share of fraud caught every month, by channel. Do not rely on drift alarms alone.
- Retrain when that share falls by 10 points.
- Send device and 3-D Secure data, so that online fraud is covered if it returns.
