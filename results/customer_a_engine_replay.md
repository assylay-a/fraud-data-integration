# Customer A: rules engine replay

The starter rules, untuned, on 134,903 purchases from 2019-09-01 to 2019-09-30.

- **Fraud caught:** 0 of 138, from 166 alerts.
- **Rules that can never run:** 11 of 22, because the customer does not send their fields: `blocked_device`, `blocked_ip`, `device_many_cards`, `cvv_mismatch`, `device_several_cards`, `ip_many_cards`, `ip_card_country_mismatch`, `shipping_billing_mismatch`, `proxy_ip`, `three_ds_failed`, `three_ds_passed`.
- **Feature agreement:** the engine and the SQL features disagreed on 0 payments. Three behaviour counts were compared on every payment.

## How often each rule fired

| Rule | Payments |
| --- | --- |
| `high_risk_merchant` | 6,482 |
| `amount_spike` | 1,519 |
| `large_amount` | 88 |
| `card_rapid_attempts` | 15 |
| `card_repeat_declines` | 2 |
| `high_daily_spend` | 1 |
