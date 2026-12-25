"""Step 6: choose rules and thresholds within an alert budget."""
from __future__ import annotations

import numpy as np

from .common import load_yaml


def measure(alerts, frame) -> dict:
    """How a set of alerts did. `alerts` is a true/false array over `frame`."""
    alerts = np.asarray(alerts, dtype=bool)
    fraud = frame["is_fraud"].to_numpy(dtype=bool)
    amount = frame["amount"].to_numpy()
    caught, n = int((alerts & fraud).sum()), int(alerts.sum())
    return {
        "payments": len(frame), "frauds": int(fraud.sum()), "alerts": n,
        "alert_rate": n / len(frame), "frauds_caught": caught,
        "recall": caught / int(fraud.sum()) if fraud.any() else None,
        "precision": caught / n if n else None,
        "false_alarms_per_fraud": (n - caught) / caught if caught else None,
        "value_recall": float(amount[alerts & fraud].sum() / amount[fraud].sum()) if fraud.any() else None,
    }


def candidates(rules: dict) -> list[dict]:
    out = []
    for rule in rules["rules"]:
        for x in rule.get("grid", [None]):
            fill = lambda text: text if x is None else text.replace("{x}", str(x))
            out.append({"id": rule["id"], "threshold": x, "when": fill(rule["when"]),
                        "description": fill(rule["description"])})
    return out


def hits(con, frame, when: str) -> np.ndarray:
    """Evaluate one rule on a frame. A missing value never fires."""
    con.register("frame", frame)
    result = con.execute(f"select coalesce(({when}), false) as hit from frame").fetchnumpy()["hit"]
    con.unregister("frame")
    return np.asarray(result, dtype=bool)


def rule_pool(con, frame, path: str = "rules/behaviour_rules.yaml") -> dict:
    """Every candidate rule with the payments it hits. Slow, so do it once per frame."""
    settings = load_yaml(path)
    settings["pool"] = [{**c, "hits": hits(con, frame, c["when"])} for c in candidates(settings)]
    return settings


def choose_rules(settings: dict, frame, budget: float) -> list[dict]:
    """Add rules one at a time, best precision on the *extra* alerts first.

    Judging only the extra alerts stops two rules that catch the same fraud
    from both being kept.
    """
    pool = settings["pool"]
    fraud = frame["is_fraud"].to_numpy(dtype=bool)
    covered = np.zeros(len(frame), dtype=bool)
    chosen = []
    while True:
        best, best_precision = None, 0.0
        for c in pool:
            extra = c["hits"] & ~covered
            n, caught = int(extra.sum()), int((extra & fraud).sum())
            if caught < settings["min_new_frauds"] or caught / n < settings["min_precision"]:
                continue
            if (covered.sum() + n) / len(frame) > budget:
                continue
            if caught / n > best_precision:
                best, best_precision = c, caught / n
        if best is None:
            break
        covered |= best["hits"]
        chosen.append(best)

    # A looser threshold added later makes the stricter one redundant.
    chosen = [c for c in chosen if not any(
        o is not c and (c["hits"] <= o["hits"]).all() and c["hits"].sum() < o["hits"].sum()
        for o in chosen)]
    covered[:] = False
    out = []
    for c in chosen:
        extra = c["hits"] & ~covered
        covered |= c["hits"]
        n, caught = int(extra.sum()), int((extra & fraud).sum())
        out.append({k: v for k, v in c.items() if k != "hits"}
                   | {"extra_alerts": n, "extra_frauds": caught, "extra_precision": caught / n})
    return out


def apply_rules(con, frame, chosen: list[dict]) -> np.ndarray:
    alerts = np.zeros(len(frame), dtype=bool)
    for rule in chosen:
        alerts |= hits(con, frame, rule["when"])
    return alerts
