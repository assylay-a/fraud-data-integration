"""Step 6: behavioural features, built in SQL."""
from __future__ import annotations

from .common import ROOT, scalar

# What the model sees. The issuer's answer to the current payment is left out:
# it does not exist yet when the payment is scored.
MODEL_FEATURES = [
    "amount", "mcc", "is_online", "is_swipe", "is_foreign", "is_out_of_state", "is_prepaid", "hour",
    "card_attempts_10m", "card_attempts_1h", "card_attempts_24h", "card_spend_24h",
    "card_new_merchants_24h", "card_declines_1h", "card_declines_24h", "card_payments_30d",
    "amount_vs_card_average", "card_online_share_30d", "minutes_since_last",
    "is_new_merchant", "is_new_mcc", "is_new_country", "moved_too_fast",
    "merchant_frauds_60d", "merchant_payments_60d",
]


def build(con, config: dict) -> int:
    con.execute(f"set variable features_from = timestamp '{config['features_from']}'")
    con.execute(f"set variable label_delay = {int(config['label_delay_days'])}")
    con.execute((ROOT / "sql/features.sql").read_text(encoding="utf-8"))
    return scalar(con, "select count(*) from features")


def window(con, dates, columns="*"):
    """Rows of `features` between two dates, both included, in time order."""
    start, end = dates
    return con.execute(
        f"select {columns} from features where event_ts >= ?::date "
        "and event_ts < ?::date + 1 order by event_ts, source_row", [str(start), str(end)]
    ).df()
