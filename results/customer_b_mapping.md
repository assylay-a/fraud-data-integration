# Customer B (European bank): field mapping

Generated from `mappings/customer_b.yaml`, which also holds the SQL for each field. "Assumed" means the customer still has to confirm it.

| Target field | Type | Required | Status | Note |
| --- | --- | --- | --- | --- |
| `txn_id` | VARCHAR | yes | assumed | The source has no transaction ID. Made from the row number. |
| `event_ts` | TIMESTAMP | yes | unavailable | Only seconds since the first payment. The publisher gives September 2013 but no start date. |
| `card_id` | VARCHAR | yes | unavailable | No card or customer identifier of any kind. |
| `amount` | DECIMAL(12,2) | yes | confirmed |  |
| `currency` | VARCHAR | yes | assumed | European cardholders. The file does not state a currency. |
| `txn_type` | VARCHAR | yes | assumed | No negative amounts. |
| `channel` | VARCHAR |  | unavailable |  |
| `entry_mode` | VARCHAR |  | unavailable |  |
| `merchant_id` | VARCHAR |  | unavailable |  |
| `mcc` | VARCHAR |  | unavailable |  |
| `merchant_city` | VARCHAR |  | unavailable |  |
| `merchant_region` | VARCHAR |  | unavailable |  |
| `merchant_country` | VARCHAR |  | unavailable |  |
| `merchant_zip` | VARCHAR |  | unavailable |  |
| `card_home_region` | VARCHAR |  | unavailable |  |
| `is_prepaid` | BOOLEAN |  | unavailable |  |
| `issuer_approved` | BOOLEAN |  | unavailable |  |
| `cvv_result` | VARCHAR |  | unavailable |  |
| `is_fraud` | BOOLEAN | yes | confirmed |  |
