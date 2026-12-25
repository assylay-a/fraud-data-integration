"""Scores a payment against the rule set."""
from __future__ import annotations

import threading
from collections import deque
from dataclasses import asdict, dataclass

from .history import RETENTION, Event, History
from .models import Transaction, TransactionError
from .ruleset import Rule, RuleSet

CLEANUP_EVERY = 10_000  # payments


@dataclass(frozen=True)
class Decision:
    txn_id: str
    decision: str  # "approve", "review" or "decline"
    score: float  # 0 to 100
    reasons: list[dict]  # live rules that fired
    shadow_hits: list[dict]  # rules being tried out; they never affect the decision
    not_evaluated: list[str]  # rules that lacked data
    ruleset_version: str

    def to_dict(self) -> dict:
        return asdict(self)


class Engine:
    def __init__(self, ruleset: RuleSet) -> None:
        self.ruleset = ruleset
        self._history = History()
        self._scored: dict[str, tuple[Event, Decision]] = {}
        self._order: deque[str] = deque()
        self._since_cleanup = 0
        self._lock = threading.Lock()

    def score(self, txn: Transaction | dict) -> Decision:
        """Decide on a payment and remember it.

        Sending the same payment again returns the first decision, so a retry
        does not count as another attempt on the card.
        """
        if isinstance(txn, dict):
            txn = Transaction.from_dict(txn)
        with self._lock:
            if txn.txn_id in self._scored:
                event, decision = self._scored[txn.txn_id]
                if event.txn != txn:
                    raise TransactionError(f"txn_id {txn.txn_id} was already used for another payment")
                return decision

            rate = self.ruleset.fx_rates.get(txn.currency)
            amount_base = None if rate is None else float(txn.amount) * rate
            facts = {**vars(txn), **self._history.features(txn, amount_base)}
            decision = self._decide(txn.txn_id, facts)
            self._remember(Event(txn.timestamp, txn, amount_base, decision.decision), decision)
            return decision

    def record_outcome(self, txn_id: str, issuer_approved: bool) -> None:
        """Tell the engine how the card issuer answered."""
        with self._lock:
            if txn_id not in self._scored:
                raise KeyError(f"unknown txn_id: {txn_id}")
            self._scored[txn_id][0].issuer_approved = issuer_approved

    def _decide(self, txn_id: str, facts: dict) -> Decision:
        reasons, shadow, not_evaluated = [], [], []
        score, actions = 0, set()
        for rule in self.ruleset.rules:
            fired = self.ruleset.test(rule.when, facts)
            if fired is None:
                not_evaluated.append(rule.id)
            elif fired and rule.mode == "shadow":
                shadow.append(self._hit(rule, facts))
            elif fired:
                reasons.append(self._hit(rule, facts))
                actions.add(rule.action)
                score += rule.points

        score = max(0, min(100, score))
        if "decline" in actions or score >= self.ruleset.decline_at:
            result = "decline"
        elif "review" in actions or score >= self.ruleset.review_at:
            result = "review"
        else:
            result = "approve"
        return Decision(txn_id, result, score, reasons, shadow, not_evaluated, self.ruleset.version)

    @staticmethod
    def _hit(rule: Rule, facts: dict) -> dict:
        values = {
            f: round(facts[f], 2) if isinstance(facts[f], float) else facts[f] for f in rule.fields()
        }
        return {
            "rule": rule.id, "description": rule.description,
            "action": rule.action, "points": rule.points, "values": values,
        }

    def _remember(self, event: Event, decision: Decision) -> None:
        self._history.add(event)
        self._scored[event.txn.txn_id] = (event, decision)
        self._order.append(event.txn.txn_id)
        self._since_cleanup += 1
        if self._since_cleanup >= CLEANUP_EVERY:
            self._since_cleanup = 0
            self._history.drop_expired(event.timestamp)
            cutoff = event.timestamp - RETENTION
            while self._order and self._scored[self._order[0]][0].timestamp < cutoff:
                del self._scored[self._order.popleft()]
