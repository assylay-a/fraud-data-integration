"""Step 7: a baseline model, and how to combine it with the rules."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

from .features import MODEL_FEATURES
from .strategy import apply_rules, measure


def inputs(frame):
    x = frame[MODEL_FEATURES].copy()
    for column in x.columns:
        x[column] = x[column].astype("float64")  # codes such as mcc become numbers
    return x


def train(frame, seed: int = 7) -> HistGradientBoostingClassifier:
    """Gradient boosted trees. Early stopping is off so that runs repeat exactly."""
    model = HistGradientBoostingClassifier(
        max_iter=200, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=100,
        l2_regularization=1.0, early_stopping=False, random_state=seed)
    return model.fit(inputs(frame), frame["is_fraud"].astype(int))


def score(model, frame) -> np.ndarray:
    return model.predict_proba(inputs(frame))[:, 1]


def threshold_for(scores: np.ndarray, budget: float) -> float:
    """The lowest score at which alerts stay within the budget."""
    allowed = int(budget * len(scores))
    if allowed == 0:
        return float("inf")
    ranked = np.sort(scores)[::-1]
    cut = ranked[allowed - 1]
    if allowed < len(ranked) and ranked[allowed] == cut:  # ties would break the budget
        cut = np.nextafter(cut, np.inf)
    return float(cut)


def quality(scores: np.ndarray, frame) -> dict:
    y = frame["is_fraud"].astype(int)
    return {"average_precision": float(average_precision_score(y, scores)),
            "roc_auc": float(roc_auc_score(y, scores)), "fraud_rate": float(y.mean())}


def combine(con, frame, scores: np.ndarray, rules: list[dict], budget: float) -> dict:
    """Split one alert budget between the rules and the model.

    Tries the first 0, 1, 2 ... rules and gives the model what is left. Returns
    the split that catches the most fraud on the tuning window.
    """
    best = None
    for k in range(len(rules) + 1):
        by_rule = apply_rules(con, frame, rules[:k])
        left = int(budget * len(frame)) - int(by_rule.sum())
        if left < 0:
            break
        rest = np.where(by_rule, -1.0, scores)
        cut = threshold_for(rest, left / len(frame))
        result = measure(by_rule | (scores >= cut), frame)
        if best is None or result["frauds_caught"] > best["frauds_caught"]:
            best = {"rules": k, "threshold": cut, "frauds_caught": result["frauds_caught"]}
    return best
