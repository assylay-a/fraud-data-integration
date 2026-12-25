# Discovery questionnaire

Questions for the first two workshops with a customer. The right-hand column says why each one matters, so the customer can send the right person.

## Business and fraud

| Question | Why it matters |
| --- | --- |
| Which fraud types cost you most today: stolen cards, online, account takeover, merchant fraud? | Decides which rules and features come first |
| What happens to a payment you suspect: decline, review, or a text to the cardholder? | Decides what an alert costs |
| How many alerts can your team review in a day? | Sets the alert budget |
| Which customers must not be interrupted? | Shapes exceptions and thresholds |
| What do you use today, and what do you dislike about it? | Gives the baseline to beat |

## Data

| Question | Why it matters |
| --- | --- |
| How is one transaction identified from authorisation to clearing? | Prevents duplicates and lost labels |
| Which time zone are timestamps in, and how precise are they? | Rapid-attempt rules depend on order |
| What does a negative amount mean? | Refunds must not count as spend |
| Are card numbers tokenised before they reach us? | Card numbers and CVVs must not be sent |
| Which fields exist at authorisation, and which arrive later? | Later fields cannot be used in a real-time decision |
| Is there a device ID, IP address or 3-D Secure result for online payments? | Most online fraud rules need them |

## Fraud labels

| Question | Why it matters |
| --- | --- |
| Who marks a payment as fraud, and from what evidence? | Sets how far labels can be trusted |
| How long does it take from payment to label? | Recent months look falsely clean |
| Were there periods when labels were not recorded? | Those months must stay out of training |
| Do chargebacks and customer reports both feed the label? | Shows what is missed |
