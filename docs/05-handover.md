# Handover pack

What each team needs to take customer A forward. The teams are simulated.

## Implementation engineers

- Mapping: [`mappings/customer_a.yaml`](../mappings/customer_a.yaml), readable version in [results](../results/customer_a_mapping.md).
- Set `TOKEN_SALT` from a secret store. The default is public and only safe for synthetic cards.
- Payments must arrive in order for each card. The source has minute precision only.
- The rules engine keeps history in memory. Production needs a shared store.

## Data scientists

- Do not train on January to October 2017, or on anything after 27 October 2019. The labels are missing.
- The feature definitions are in [`sql/features.sql`](../sql/features.sql).
- Open work: online fraud coverage, probability calibration, and a model for negative amounts.

## Product and fraud managers

- Agree the alert budget. The 0.25% used here is an assumption.
- Decide what an alert does: decline, review or ask the cardholder.
- The case for retraining is in the [model report](04-model-report.md).

## Project managers

| Open item | Owner | Blocks go-live |
| --- | --- | --- |
| Explain the missing fraud labels (A-01) | Customer fraud team | Yes |
| Confirm that fraud really moved from online to abroad (A-02) | Customer fraud team | Yes |
| Send card tokens and stop sending CVVs (A-03) | Customer IT | Yes |
| Confirm what negative amounts mean (A-04) | Customer payments team | Yes |
| Add country, device and 3-D Secure fields (A-07, A-09) | Customer IT | No |
| Send UTC timestamps with seconds (A-08) | Customer IT | No |

Issue numbers refer to the [issue log](../results/customer_a_issues.md).
