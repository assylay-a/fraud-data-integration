# Customer A (card issuer): issue log

Every number comes from the query stored with the issue in `checks/issues_customer_a.yaml`.

## A-01 Fraud labels are missing for whole periods

- **Severity:** high
- **Evidence:** 1,365,259 purchases from January to October 2017 with 0 labelled frauds, and 613,134 purchases after 27 October 2019 with 0.
- **Impact:** A model trained on these months learns that fraud is genuine.
- **Action:** Months excluded from every training and test window. Ask the customer how and when fraud is confirmed.

## A-02 The type of fraud changed completely

- **Severity:** high
- **Evidence:** 85.0% of purchase fraud was online in 2016 and 0.0% in 2019. Foreign in-person frauds went from 0 to 2,036.
- **Impact:** A model trained on 2015 and 2016 has never seen the fraud of 2019.
- **Action:** Train on recent data and track fraud caught every month. See the model report.

## A-03 Full card numbers and security codes in the card file

- **Severity:** high
- **Evidence:** 6,146 cards sent with a full card number and a CVV.
- **Impact:** With real cards, storing a CVV after authorisation is not allowed under PCI DSS.
- **Action:** Numbers replaced by salted tokens and CVV never loaded into the target table. Ask the customer to send tokens only.

## A-04 Negative amounts have no stated meaning

- **Severity:** medium
- **Evidence:** 1,244,682 negative amounts, 88.0% of them at service stations and convenience shops (MCC 5541 and 5499), and 1,125 labelled as fraud.
- **Impact:** Counted as purchases, they would distort spend and averages. Left out, their fraud is not scored.
- **Action:** Loaded as refunds and not scored. Ask whether they are refunds or released fuel pre-authorisations.

## A-05 ZIP codes sent as decimal numbers

- **Severity:** medium
- **Evidence:** 21,508,765 codes such as 91750.0, of which 1,555,116 lost a leading zero.
- **Impact:** New England and New Jersey codes would not match any reference list.
- **Action:** Decimal removed and leading zeros restored.

## A-06 Country names inside the state column

- **Severity:** medium
- **Evidence:** 157,314 rows with a country name in place of a state, from 171 countries.
- **Impact:** Foreign payments, where most recent fraud is, would look like unknown US states.
- **Action:** Split into separate country and region fields.

## A-07 No location for online payments

- **Severity:** medium
- **Evidence:** 2,713,220 online payments, none with a merchant country.
- **Impact:** Rules on merchant country cannot see foreign online merchants.
- **Action:** Ask for the acquirer or merchant country code.

## A-08 No time zone, and minute precision only

- **Severity:** medium
- **Evidence:** 122,411 purchases share a card and a minute with another purchase.
- **Impact:** The order of rapid payments is unclear, and hours abroad may be local or home time.
- **Action:** File order used to break ties. Ask for UTC timestamps with seconds.

## A-09 No transaction ID, currency, device, IP address or 3-D Secure result

- **Severity:** medium
- **Evidence:** 11 of the 22 starter rules cannot run.
- **Impact:** Online fraud controls that depend on device and authentication are not possible.
- **Action:** IDs generated and US dollars assumed. Ask for these fields in the next delivery.

## A-10 Exact duplicate rows

- **Severity:** low
- **Evidence:** 66 rows repeat an earlier row in every column.
- **Impact:** Would inflate attempt counts slightly. Without an ID, two genuine identical payments look the same.
- **Action:** Moved to the rejects table, not deleted.

## A-11 Payments outside the card's valid dates

- **Severity:** low
- **Evidence:** 1,496 payments before the month the card was opened and 147 after the month it expired.
- **Impact:** The card file may describe a replacement card, not the one used.
- **Action:** Rows kept. Card age is not used as a feature.
