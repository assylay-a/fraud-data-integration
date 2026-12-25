"""Replays labelled payments and measures how the rules did."""
from __future__ import annotations

from collections import Counter
from datetime import datetime

from .engine import Engine
from .models import Transaction
from .ruleset import RuleSet

LABELS = ("is_fraud", "issuer_approved", "scenario")


def split_labels(row: dict) -> tuple[Transaction, dict]:
    """Separate what is known at payment time from what is learned later."""
    labels = {k: row[k] for k in LABELS if k in row}
    return Transaction.from_dict({k: v for k, v in row.items() if k not in LABELS}), labels


def replay(ruleset: RuleSet, rows: list[dict]):
    engine = Engine(ruleset)
    pairs = sorted((split_labels(r) for r in rows), key=lambda p: p[0].timestamp)
    for txn, labels in pairs:
        decision = engine.score(txn)
        # A declined payment never reaches the issuer, so there is no answer to learn.
        if decision.decision != "decline" and labels.get("issuer_approved") is not None:
            engine.record_outcome(txn.txn_id, labels["issuer_approved"])
        yield txn, labels, decision


def backtest(ruleset: RuleSet, rows: list[dict]) -> dict:
    counts, scenarios = Counter(), {}
    hits, fraud_hits = Counter(), Counter()
    for txn, labels, d in replay(ruleset, rows):
        if not isinstance(labels.get("is_fraud"), bool):
            raise ValueError(f"{txn.txn_id}: a backtest needs is_fraud true or false on every payment")
        fraud = labels["is_fraud"]
        counts[fraud, d.decision] += 1
        scenarios.setdefault(labels.get("scenario", "unlabelled"), Counter())[d.decision] += 1
        for hit in d.reasons + d.shadow_hits:
            hits[hit["rule"]] += 1
            fraud_hits[hit["rule"]] += fraud
    return {
        "fraud": {k: counts[True, k] for k in ("decline", "review", "approve")},
        "genuine": {k: counts[False, k] for k in ("decline", "review", "approve")},
        "scenarios": scenarios,
        "rules": [
            {"id": r.id, "mode": r.mode, "hits": hits[r.id], "fraud_hits": fraud_hits[r.id]}
            for r in ruleset.rules
        ],
    }


def format_report(result: dict) -> str:
    def line(name, c):
        total = sum(c.values())
        cells = "".join(
            f"{c[k]:>7} ({c[k] / total:>4.0%})" if total else f"{0:>7}       "
            for k in ("decline", "review", "approve")
        )
        return f"{name:<24}{total:>7}{cells}"

    head = f"{'':<24}{'total':>7}{'declined':>14}{'reviewed':>14}{'approved':>14}"
    out = [head, line("Fraud", result["fraud"]), line("Genuine", result["genuine"]), "", "By scenario", head]
    out += [line(k, v) for k, v in sorted(result["scenarios"].items())]
    out += ["", f"{'Rule':<30}{'mode':<8}{'hits':>6}{'of which fraud':>16}"]
    for r in result["rules"]:
        share = f"{r['fraud_hits'] / r['hits']:.0%}" if r["hits"] else "-"
        out.append(f"{r['id']:<30}{r['mode']:<8}{r['hits']:>6}{share:>16}")
    return "\n".join(out)
