# Customer B (European bank): data health report

**Decision: no-go**

284,807 rows received, 283,726 loaded and 1,081 rejected, so every row is accounted for.

## Checks

| Result | Check | Value | Limit | What it means |
| --- | --- | --- | --- | --- |
| block | `missing_card_id` | 1 | at most 0 | Share of rows without a card token. Behaviour cannot be profiled without it. |
| block | `missing_event_ts` | 1 | at most 0 | Share of rows without a usable timestamp. |
| block | `fraud_count` | 473 | at least 1000 | Confirmed frauds. Our minimum for a separate train and test period. |
| block | `history_days` | 0 | at least 180 | Days between the first and last payment. |
| warn | `zero_amount` | 0.00637 | at most 0.001 | Share of zero amounts. May be card checks and not payments. |
| warn | `missing_mcc` | 1 | at most 0.01 | Share of rows without a merchant category. |
| warn | `missing_channel` | 1 | at most 0.01 | Share of rows without a channel. |
| warn | `missing_country` | 1 | at most 0.05 | Share of rows without a merchant country. |
| pass | `missing_label` | 0 | at most 0 | Share of rows without a fraud label. |
| pass | `duplicate_txn_id` | 0 | at most 0 | Repeated transaction IDs. |
| pass | `card_number_exposed` | 0 | at most 0 | Card IDs that are not tokens. |
| pass | `reject_rate` | 0.0038 | at most 0.01 | Share of source rows rejected. |
| pass | `unreconciled_rows` | 0 | at most 0 | Source rows that are neither loaded nor rejected. |
| pass | `months_without_fraud` | 0 | at most 0 | Busy months after the first fraud with no fraud at all. Usually missing labels. |
| pass | `days_after_last_fraud` | 0 | at most 30 | Days of data after the last labelled fraud. |
| pass | `refund_share` | 0 | at most 0.02 | Share of negative amounts. Their meaning needs confirming. |
| pass | `fraud_on_refunds` | 0 | at most 0 | Frauds on negative amounts. They are not scored as purchases. |

## How complete each field is

| Field | Filled |
| --- | --- |
| `txn_id` | 100.0% |
| `event_ts` | 0.0% |
| `card_id` | 0.0% |
| `amount` | 100.0% |
| `currency` | 100.0% |
| `txn_type` | 100.0% |
| `channel` | 0.0% |
| `entry_mode` | 0.0% |
| `merchant_id` | 0.0% |
| `mcc` | 0.0% |
| `merchant_city` | 0.0% |
| `merchant_region` | 0.0% |
| `merchant_country` | 0.0% |
| `merchant_zip` | 0.0% |
| `card_home_region` | 0.0% |
| `is_prepaid` | 0.0% |
| `issuer_approved` | 0.0% |
| `cvv_result` | 0.0% |
| `is_fraud` | 100.0% |
