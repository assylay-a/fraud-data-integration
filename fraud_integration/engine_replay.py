"""Runs the real-time rules engine on the customer's payments.

This stands in for the target platform. It shows which starter rules the
customer's data can feed, and that the engine counts behaviour the same way as
the SQL features.
"""
from __future__ import annotations

from collections import Counter

from fraud_engine import Engine, RuleSet

from .common import ROOT

QUERY = """
    select t.txn_id, t.event_ts, t.card_id, t.amount, t.currency, t.channel, t.merchant_id, t.mcc,
        t.is_prepaid, t.issuer_approved, t.is_fraud,
        f.card_attempts_10m, f.card_attempts_24h, f.card_declines_1h
    from transactions t join features f using (txn_id)
    where t.event_ts >= ?::date and t.event_ts < ?::date + 1
    order by t.event_ts, t.source_row"""


def payment(row: dict) -> dict:
    """One row in the engine's format. The source has no time zone; UTC is assumed."""
    keep = ("txn_id", "card_id", "currency", "channel", "merchant_id", "mcc")
    out = {k: row[k] for k in keep}
    out |= {"timestamp": row["event_ts"].isoformat() + "+00:00", "amount": str(row["amount"]),
            "is_prepaid": bool(row["is_prepaid"]), "card_country": "US"}
    return out


def replay(con, warm_up, start, end, rules: str = "rules/card_payments.yaml") -> dict:
    engine = Engine(RuleSet.load(ROOT / rules))
    counts, cannot_run, fired = Counter(), Counter(), Counter()
    rows = con.execute(QUERY, [str(warm_up), str(end)])
    names = [d[0] for d in rows.description]
    scored = mismatches = 0
    while batch := rows.fetchmany(20_000):
        for values in batch:
            row = dict(zip(names, values))
            txn = payment(row)
            in_scope = str(row["event_ts"].date()) >= str(start)
            if in_scope:
                seen = behaviour(engine, txn)
                expected = tuple(row[k] for k in ("card_attempts_10m", "card_attempts_24h", "card_declines_1h"))
                mismatches += seen != expected
            decision = engine.score(txn)
            engine.record_outcome(txn["txn_id"], row["issuer_approved"])
            if in_scope:
                scored += 1
                counts[bool(row["is_fraud"]), decision.decision] += 1
                cannot_run.update(decision.not_evaluated)
                fired.update(r["rule"] for r in decision.reasons)
    frauds = sum(v for (fraud, _), v in counts.items() if fraud)
    alerts = sum(v for (_, d), v in counts.items() if d != "approve")
    caught = sum(v for (fraud, d), v in counts.items() if fraud and d != "approve")
    total_rules = [r.id for r in engine.ruleset.rules]
    return {
        "payments": scored, "frauds": frauds, "alerts": alerts, "frauds_caught": caught,
        "alert_rate": alerts / scored, "recall": caught / frauds if frauds else None,
        "precision": caught / alerts if alerts else None,
        "rules_total": len(total_rules),
        "rules_never_able_to_run": [r for r in total_rules if cannot_run[r] == scored],
        "rules_fired": dict(fired.most_common()),
        "feature_mismatches": mismatches,
    }


def behaviour(engine: Engine, txn: dict) -> tuple:
    """The engine's own counts for a payment it has not scored yet."""
    from fraud_engine.models import Transaction

    f = engine._history.features(Transaction.from_dict(txn), None)
    return f["card_attempts_10m"], f["card_attempts_24h"], f["card_issuer_declines_1h"]
