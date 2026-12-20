"""Optional ML anomaly scoring with scikit-learn (sample/synthetic data).

An IsolationForest is trained on deterministically generated synthetic
"normal" transactions and scores how anomalous a new transaction looks.
This complements — never replaces — the explainable rules in checks.py.
If scikit-learn is unavailable, the function reports that cleanly.
"""

from __future__ import annotations


def _features(txn: dict) -> list[float]:
    try:
        amount = float(txn.get("amount") or 0)
    except (TypeError, ValueError):
        amount = 0.0
    return [amount, float(txn.get("hour") or 12), float(txn.get("recent_count_1h") or 0)]


def anomaly_score(txn: dict) -> dict:
    try:
        import numpy as np
        from sklearn.ensemble import IsolationForest
    except ImportError:
        return {"available": False, "detail": "scikit-learn not installed; rules score only."}

    rng = np.random.RandomState(42)
    normal = np.column_stack([
        rng.normal(3000, 1800, 400).clip(50, 15000),   # amount
        rng.normal(14, 3.5, 400).clip(6, 22),          # hour
        rng.poisson(1.2, 400),                          # recent count
    ])
    model = IsolationForest(contamination=0.02, random_state=42)
    model.fit(normal)
    raw = float(model.decision_function([_features(txn)])[0])
    # Map decision function (higher = more normal) to 0..100 anomaly score.
    score = max(0.0, min(100.0, 50.0 - raw * 120.0))
    return {
        "available": True,
        "anomaly_score": round(score, 2),
        "is_anomaly": bool(model.predict([_features(txn)])[0] == -1),
        "detail": "IsolationForest trained on synthetic sample transactions.",
    }
