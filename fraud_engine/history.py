"""Recent payments, and the behaviour features computed from them.

This version keeps history in the memory of one process. To run several
instances, replace History with one backed by a shared store such as Redis.
"""
from __future__ import annotations

import bisect
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

from .models import Transaction

RETENTION = timedelta(days=30)
MIN_PAYMENTS_FOR_AVERAGE = 3
MIN_TRAVEL_KM = 100  # ignore small jumps caused by imprecise terminal locations

# Features a rule can use in addition to the payment's own fields.
FEATURE_TYPES = {
    "amount_base": "number",  # amount in the rule set's base currency
    "currency_supported": "flag",
    "card_attempts_10m": "number",
    "card_attempts_24h": "number",
    "card_spend_24h": "number",
    "card_issuer_declines_1h": "number",
    "device_distinct_cards_1h": "number",
    "device_distinct_cards_24h": "number",
    "ip_distinct_cards_1h": "number",
    "amount_vs_card_average": "number",
    "card_travel_kmh": "number",
}


@dataclass
class Event:
    timestamp: datetime
    txn: Transaction
    amount_base: float | None
    decision: str
    issuer_approved: bool | None = None


def _km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 6371 * 2 * math.asin(math.sqrt(min(1.0, a)))


class History:
    def __init__(self) -> None:
        self._events: dict[tuple[str, str], list[Event]] = defaultdict(list)

    @staticmethod
    def _keys(txn: Transaction):
        for kind in ("card_id", "device_id", "ip"):
            value = getattr(txn, kind)
            if value:
                yield kind, value

    def add(self, event: Event) -> None:
        cutoff = event.timestamp - RETENTION
        for key in self._keys(event.txn):
            events = self._events[key]
            bisect.insort(events, event, key=lambda e: e.timestamp)
            del events[: bisect.bisect_left(events, cutoff, key=lambda e: e.timestamp)]

    def drop_expired(self, now: datetime) -> None:
        """Forget cards, devices and IPs with no payment inside the retention period."""
        cutoff = now - RETENTION
        for key in [k for k, v in self._events.items() if v[-1].timestamp < cutoff]:
            del self._events[key]

    def _window(self, kind: str, value: str, end: datetime, length: timedelta) -> list[Event]:
        events = self._events.get((kind, value), [])
        # After `end - length`, up to and including `end`.
        lo = bisect.bisect_right(events, end - length, key=lambda e: e.timestamp)
        hi = bisect.bisect_right(events, end, key=lambda e: e.timestamp)
        return events[lo:hi]

    def features(self, txn: Transaction, amount_base: float | None) -> dict:
        """Features for `txn`. Counts and spend include `txn` itself."""
        now = txn.timestamp
        minutes, hour, day = timedelta(minutes=10), timedelta(hours=1), timedelta(days=1)
        card_day = self._window("card_id", txn.card_id, now, day)

        def distinct_cards(kind: str, length: timedelta) -> int | None:
            value = getattr(txn, kind)
            if not value:
                return None
            seen = {e.txn.card_id for e in self._window(kind, value, now, length)}
            return len(seen | {txn.card_id})

        spend = None
        if amount_base is not None:
            spend = amount_base + sum(
                e.amount_base
                for e in card_day
                if e.amount_base is not None
                and e.decision != "decline"
                and e.issuer_approved is not False
            )

        return {
            "amount_base": amount_base,
            "currency_supported": amount_base is not None,
            "card_attempts_10m": 1 + len(self._window("card_id", txn.card_id, now, minutes)),
            "card_attempts_24h": 1 + len(card_day),
            "card_spend_24h": spend,
            "card_issuer_declines_1h": sum(
                e.issuer_approved is False
                for e in self._window("card_id", txn.card_id, now, hour)
            ),
            "device_distinct_cards_1h": distinct_cards("device_id", hour),
            "device_distinct_cards_24h": distinct_cards("device_id", day),
            "ip_distinct_cards_1h": distinct_cards("ip", hour),
            "amount_vs_card_average": self._amount_ratio(txn, amount_base),
            "card_travel_kmh": self._travel_speed(txn, card_day),
        }

    def _amount_ratio(self, txn: Transaction, amount_base: float | None) -> float | None:
        """This amount divided by the card's average approved payment."""
        if amount_base is None:
            return None
        past = [
            e.amount_base
            for e in self._window("card_id", txn.card_id, txn.timestamp, RETENTION)
            if e.amount_base and e.decision == "approve" and e.issuer_approved is not False
        ]
        if len(past) < MIN_PAYMENTS_FOR_AVERAGE:
            return None
        return amount_base / (sum(past) / len(past))

    @staticmethod
    def _travel_speed(txn: Transaction, card_day: list[Event]) -> float | None:
        """Speed needed to get here from the card's last in-person payment."""
        if txn.channel != "card_present":
            return 0.0
        if txn.latitude is None or txn.longitude is None:
            return None
        for event in reversed(card_day):
            prev = event.txn
            if prev.channel == "card_present" and None not in (prev.latitude, prev.longitude):
                km = _km(prev.latitude, prev.longitude, txn.latitude, txn.longitude)
                if km < MIN_TRAVEL_KM:
                    return 0.0
                hours = (txn.timestamp - prev.timestamp).total_seconds() / 3600
                return km / max(hours, 1 / 60)
        return 0.0
