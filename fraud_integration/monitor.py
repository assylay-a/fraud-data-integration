"""Step 8: watch a model after it goes live."""
from __future__ import annotations

import numpy as np

from .features import MODEL_FEATURES


class Reference:
    """The values a model was trained on, cut into ten equal groups."""

    def __init__(self, values, bins: int = 10) -> None:
        values = np.asarray(values, dtype="float64")
        known = values[~np.isnan(values)]
        self.edges = np.unique(np.quantile(known, np.linspace(0, 1, bins + 1)[1:-1])) if len(known) else []
        self.shares = self._shares(values)

    def _shares(self, values) -> np.ndarray:
        missing = np.isnan(values)
        counts = np.bincount(np.searchsorted(self.edges, values[~missing], side="left"),
                             minlength=len(self.edges) + 1)
        return np.maximum(np.append(counts, missing.sum()) / len(values), 1e-6)

    def psi(self, values) -> float:
        """Population stability index. Above 0.1 is worth a look, above 0.25 is a large shift."""
        now = self._shares(np.asarray(values, dtype="float64"))
        return float(((now - self.shares) * np.log(now / self.shares)).sum())


def by_month(frame, scores: np.ndarray, threshold: float, ref_frame, ref_scores) -> list[dict]:
    """Alert rate, fraud caught and input drift for each month."""
    months = frame["event_ts"].dt.strftime("%Y-%m")
    reference = {f: Reference(ref_frame[f]) for f in MODEL_FEATURES}
    score_reference = Reference(ref_scores)
    fraud, rows = frame["is_fraud"].to_numpy(dtype=bool), []
    for month in sorted(months.unique()):
        m = (months == month).to_numpy()
        alerts = scores[m] >= threshold
        drift = {f: reference[f].psi(frame.loc[m, f]) for f in MODEL_FEATURES}
        worst = max(drift, key=drift.get)
        frauds, caught = int(fraud[m].sum()), int((alerts & fraud[m]).sum())
        rows.append({
            "month": month, "payments": int(m.sum()), "alerts": int(alerts.sum()),
            "alert_rate": float(alerts.mean()), "frauds": frauds, "frauds_caught": caught,
            "recall": caught / frauds if frauds else None,
            "score_psi": score_reference.psi(scores[m]),
            "worst_input": worst, "worst_input_psi": drift[worst],
        })
    return rows
