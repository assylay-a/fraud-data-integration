# Customer A (card issuer): field mapping

Generated from `mappings/customer_a.yaml`, which also holds the SQL for each field. "Assumed" means the customer still has to confirm it.

| Target field | Type | Required | Status | Note |
| --- | --- | --- | --- | --- |
| `txn_id` | VARCHAR | yes | assumed | The source has no transaction ID. Made from the row number. |
| `event_ts` | TIMESTAMP | yes | assumed | Four columns joined. Minute precision, and no time zone in the source. |
| `card_id` | VARCHAR | yes | confirmed | Full card number replaced by a salted token. CVV and expiry are never carried over. |
| `amount` | DECIMAL(12,2) | yes | confirmed | Text such as $134.09 |
| `currency` | VARCHAR | yes | assumed | No currency column. All amounts show $, foreign ones included. |
| `txn_type` | VARCHAR | yes | assumed | Negative amounts read as refunds. Many are at fuel merchants, so they may be pre-authorisation releases. |
| `channel` | VARCHAR |  | confirmed |  |
| `entry_mode` | VARCHAR |  | confirmed |  |
| `merchant_id` | VARCHAR |  | confirmed | The source sends a hash that can be negative. |
| `mcc` | VARCHAR |  | confirmed |  |
| `merchant_city` | VARCHAR |  | confirmed |  |
| `merchant_region` | VARCHAR |  | confirmed | The state column holds a country name for foreign merchants. |
| `merchant_country` | VARCHAR |  | confirmed | Empty for online payments, so foreign online merchants are invisible. |
| `merchant_zip` | VARCHAR |  | confirmed | Sent as a decimal number (91750.0), which drops leading zeros. Restored. |
| `card_home_region` | VARCHAR |  | assumed | Current address only. Past moves are not visible. |
| `is_prepaid` | BOOLEAN |  | confirmed |  |
| `issuer_approved` | BOOLEAN |  | assumed | Any error is read as a decline, technical glitches included. |
| `cvv_result` | VARCHAR |  | confirmed | The source never reports a match. |
| `is_fraud` | BOOLEAN | yes | confirmed |  |
