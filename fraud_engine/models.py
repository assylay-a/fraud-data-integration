"""The payment that is scored."""
from __future__ import annotations

import re
from dataclasses import dataclass, fields
from datetime import datetime
from decimal import Decimal, InvalidOperation


class TransactionError(ValueError):
    """The transaction is malformed and cannot be scored."""


def _looks_like_card_number(value: str) -> bool:
    digits = re.sub(r"[ -]", "", value)
    if not re.fullmatch(r"[0-9]{13,19}", digits):
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


@dataclass(frozen=True)
class Transaction:
    # Required
    txn_id: str
    timestamp: datetime
    card_id: str  # a token or hash, never the card number
    amount: Decimal  # major units: 12.50 means 12 dollars 50
    currency: str
    # Optional. A rule that needs a missing field does not fire.
    channel: str | None = None  # "ecommerce" or "card_present"
    merchant_id: str | None = None
    mcc: str | None = None
    card_bin: str | None = None
    card_country: str | None = None
    is_prepaid: bool | None = None
    ip: str | None = None
    ip_country: str | None = None
    ip_is_proxy: bool | None = None
    device_id: str | None = None
    billing_country: str | None = None
    shipping_country: str | None = None
    account_age_days: float | None = None
    three_ds: str | None = None  # "authenticated", "attempted", "failed", "none"
    # The issuer returns these two with its answer, so they are only known
    # when scoring after authorisation or after a card verification.
    avs_result: str | None = None  # "match", "partial", "no_match"
    cvv_result: str | None = None  # "match", "no_match"
    latitude: float | None = None  # terminal location, for card_present
    longitude: float | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        known = {f.name for f in fields(cls)}
        unknown = sorted(set(data) - known)
        if unknown:
            raise TransactionError(f"unknown fields: {', '.join(unknown)}")
        clean = {k: v for k, v in data.items() if v is not None}
        for name in REQUIRED:
            if clean.get(name) in (None, ""):
                raise TransactionError(f"missing required field: {name}")

        for name, value in clean.items():
            kind = FIELD_TYPES.get(name)
            ok = {
                "text": isinstance(value, str),
                "flag": isinstance(value, bool),
                "number": isinstance(value, (int, float)) and not isinstance(value, bool),
            }.get(kind, True)
            if not ok:
                raise TransactionError(f"{name} must be a {kind}")

        if _looks_like_card_number(clean["card_id"]):
            # Never echo the value here.
            raise TransactionError("card_id looks like a real card number; send a token instead")

        ts = clean["timestamp"]
        if isinstance(ts, str):
            try:
                ts = datetime.fromisoformat(ts)
            except ValueError:
                raise TransactionError("timestamp must be ISO 8601") from None
        if not isinstance(ts, datetime) or ts.tzinfo is None:
            raise TransactionError("timestamp must include a time zone")
        clean["timestamp"] = ts

        if isinstance(clean["amount"], bool):
            raise TransactionError("amount must be a number")
        try:
            clean["amount"] = Decimal(str(clean["amount"]))
        except InvalidOperation:
            raise TransactionError("amount must be a number") from None
        if not clean["amount"].is_finite() or clean["amount"] < 0:
            raise TransactionError("amount must be zero or more")

        for name in ("currency", "card_country", "ip_country", "billing_country", "shipping_country"):
            if name in clean:
                clean[name] = clean[name].upper()
        return cls(**clean)


REQUIRED = ("txn_id", "timestamp", "card_id", "amount", "currency")

# What each field holds, used to check both payments and rules.
FIELD_TYPES = {
    **{
        name: "text"
        for name in (
            "txn_id", "card_id", "currency", "channel", "merchant_id", "mcc", "card_bin",
            "card_country", "ip", "ip_country", "device_id", "billing_country",
            "shipping_country", "three_ds", "avs_result", "cvv_result",
        )
    },
    **{name: "number" for name in ("account_age_days", "latitude", "longitude")},
    **{name: "flag" for name in ("is_prepaid", "ip_is_proxy")},
}
