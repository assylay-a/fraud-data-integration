# Customer A (card issuer): data health report

**Decision: go with conditions**

24,386,900 rows received, 24,386,834 loaded and 66 rejected, so every row is accounted for.

## Checks

| Result | Check | Value | Limit | What it means |
| --- | --- | --- | --- | --- |
| warn | `months_without_fraud` | 69 | at most 0 | Busy months after the first fraud with no fraud at all. Usually missing labels. |
| warn | `days_after_last_fraud` | 124 | at most 30 | Days of data after the last labelled fraud. |
| warn | `refund_share` | 0.05104 | at most 0.02 | Share of negative amounts. Their meaning needs confirming. |
| warn | `fraud_on_refunds` | 1,125 | at most 0 | Frauds on negative amounts. They are not scored as purchases. |
| warn | `missing_country` | 0.1116 | at most 0.05 | Share of rows without a merchant country. |
| pass | `missing_card_id` | 0 | at most 0 | Share of rows without a card token. Behaviour cannot be profiled without it. |
| pass | `missing_event_ts` | 0 | at most 0 | Share of rows without a usable timestamp. |
| pass | `missing_label` | 0 | at most 0 | Share of rows without a fraud label. |
| pass | `duplicate_txn_id` | 0 | at most 0 | Repeated transaction IDs. |
| pass | `card_number_exposed` | 0 | at most 0 | Card IDs that are not tokens. |
| pass | `reject_rate` | 0 | at most 0.01 | Share of source rows rejected. |
| pass | `unreconciled_rows` | 0 | at most 0 | Source rows that are neither loaded nor rejected. |
| pass | `fraud_count` | 29,757 | at least 1000 | Confirmed frauds. Our minimum for a separate train and test period. |
| pass | `history_days` | 10,649 | at least 180 | Days between the first and last payment. |
| pass | `zero_amount` | 0.00083 | at most 0.001 | Share of zero amounts. May be card checks and not payments. |
| pass | `missing_mcc` | 0 | at most 0.01 | Share of rows without a merchant category. |
| pass | `missing_channel` | 0 | at most 0.01 | Share of rows without a channel. |

## How complete each field is

| Field | Filled |
| --- | --- |
| `txn_id` | 100.0% |
| `event_ts` | 100.0% |
| `card_id` | 100.0% |
| `amount` | 100.0% |
| `currency` | 100.0% |
| `txn_type` | 100.0% |
| `channel` | 100.0% |
| `entry_mode` | 100.0% |
| `merchant_id` | 100.0% |
| `mcc` | 100.0% |
| `merchant_city` | 88.9% |
| `merchant_region` | 88.2% |
| `merchant_country` | 88.8% |
| `merchant_zip` | 88.2% |
| `card_home_region` | 100.0% |
| `is_prepaid` | 100.0% |
| `issuer_approved` | 100.0% |
| `cvv_result` | 0.0% |
| `is_fraud` | 100.0% |

## Fraud labels by month since 2015

Busy months with no fraud at all are treated as missing labels.

| Month | Transactions | Frauds |
| --- | --- | --- |
| 2015-01 | 143,002 | 0 |
| 2015-02 | 129,109 | 0 |
| 2015-03 | 144,297 | 15 |
| 2015-04 | 139,026 | 349 |
| 2015-05 | 144,288 | 283 |
| 2015-06 | 140,533 | 271 |
| 2015-07 | 145,189 | 416 |
| 2015-08 | 144,992 | 358 |
| 2015-09 | 140,114 | 277 |
| 2015-10 | 144,104 | 317 |
| 2015-11 | 140,387 | 353 |
| 2015-12 | 146,327 | 642 |
| 2016-01 | 145,038 | 459 |
| 2016-02 | 131,055 | 285 |
| 2016-03 | 144,684 | 319 |
| 2016-04 | 139,127 | 312 |
| 2016-05 | 145,431 | 327 |
| 2016-06 | 141,530 | 264 |
| 2016-07 | 145,180 | 264 |
| 2016-08 | 145,353 | 316 |
| 2016-09 | 140,056 | 322 |
| 2016-10 | 145,162 | 231 |
| 2016-11 | 141,363 | 306 |
| 2016-12 | 144,942 | 174 |
| 2017-01 | 145,658 | 0 |
| 2017-02 | 131,864 | 0 |
| 2017-03 | 145,754 | 0 |
| 2017-04 | 141,815 | 0 |
| 2017-05 | 146,541 | 0 |
| 2017-06 | 142,630 | 0 |
| 2017-07 | 146,659 | 0 |
| 2017-08 | 146,622 | 0 |
| 2017-09 | 141,862 | 0 |
| 2017-10 | 145,559 | 0 |
| 2017-11 | 142,150 | 58 |
| 2017-12 | 146,239 | 197 |
| 2018-01 | 146,357 | 145 |
| 2018-02 | 131,276 | 183 |
| 2018-03 | 146,272 | 229 |
| 2018-04 | 141,688 | 269 |
| 2018-05 | 145,438 | 167 |
| 2018-06 | 141,827 | 154 |
| 2018-07 | 146,638 | 156 |
| 2018-08 | 146,983 | 216 |
| 2018-09 | 141,557 | 262 |
| 2018-10 | 145,473 | 181 |
| 2018-11 | 141,842 | 300 |
| 2018-12 | 146,263 | 229 |
| 2019-01 | 146,097 | 203 |
| 2019-02 | 132,102 | 156 |
| 2019-03 | 147,200 | 215 |
| 2019-04 | 141,408 | 218 |
| 2019-05 | 145,647 | 260 |
| 2019-06 | 142,399 | 215 |
| 2019-07 | 146,599 | 156 |
| 2019-08 | 147,139 | 247 |
| 2019-09 | 141,744 | 142 |
| 2019-10 | 145,074 | 275 |
| 2019-11 | 141,945 | 0 |
| 2019-12 | 146,579 | 0 |
| 2020-01 | 170,731 | 0 |
| 2020-02 | 165,769 | 0 |
