# From fraud needs to technical requirements

The customers here are simulated. Each need is written as a fraud manager might say it, then turned into something that can be built and tested.

| ID | Customer need | Technical requirement | Fields needed | Tested by |
| --- | --- | --- | --- | --- |
| R1 | "Stop someone hammering one card" | Count attempts per card over 10 minutes, 1 hour and 24 hours, including declined ones | `card_id`, `event_ts` | `test_sql_features_match_the_real_time_engine` |
| R2 | "Tell us when spending looks unlike the customer" | Compare the amount with the card's 30-day average. Needs at least 3 earlier payments | `card_id`, `amount`, `event_ts` | `test_features_do_not_look_ahead` |
| R3 | "Some merchants keep causing trouble" | Count confirmed frauds per merchant over 60 days, using only frauds already confirmed | `merchant_id`, `is_fraud` | `test_merchant_fraud_waits_for_the_label_delay` |
| R4 | "A card cannot be in two places at once" | Flag in-person use in two states or countries within 3 hours | `merchant_region`, `merchant_country`, `channel` | Not covered by a test of its own |
| R5 | "My team can only look at so many alerts" | Every rule set and threshold is chosen within an alert budget, 0.25% of payments by default | None | `test_threshold_never_breaks_the_budget_even_with_ties` |
| R6 | "Never lose a transaction" | Every source row is loaded, or rejected with a reason | All | `test_bad_rows_are_rejected_with_a_reason_and_none_vanish` |
| R7 | "Card numbers must not spread" | Card numbers become salted tokens and CVVs are never loaded | `card_id` | `test_card_numbers_never_reach_the_target_tables` |
| R8 | "Warn us when the model stops working" | Report fraud caught, alert rate and input drift every month | `is_fraud`, model score | `test_psi_is_zero_for_the_same_data_and_large_for_a_shift` |

## Rules that apply to all of them

- A feature may use only what was known before the payment.
- Real-time and batch counts must match exactly.
- The issuer's answer to the current payment is not a model input, because it does not exist yet.
