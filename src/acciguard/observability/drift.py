"""Detección de drift de datos frente a un baseline versionado.

El baseline se construye una vez sobre el Gold de entrenamiento
(``scripts/build_drift_baseline.py``) y se guarda en
``config/drift_baseline.json``. En cada comprobación se calcula el
*Population Stability Index* (PSI) por feature y, si supera el umbral, se
emite una alerta estructurada.
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from acciguard.utils.logger import get_logger

logger = get_logger(__name__)

#: PSI >= 0.2 se considera drift relevante; 0.1-0.2 es revisión preventiva.
DRIFT_THRESHOLD = 0.2
BASELINE_BUCKETS = 10
_EPSILON = 1e-6


def population_stability_index(
    expected: Iterable[float],
    actual: Iterable[float],
    epsilon: float = _EPSILON,
) -> float:
    """PSI entre dos distribuciones ya segmentadas en los mismos intervalos."""
    expected_array = np.clip(np.asarray(list(expected), dtype=float), epsilon, None)
    actual_array = np.clip(np.asarray(list(actual), dtype=float), epsilon, None)
    if expected_array.sum() <= 0 or actual_array.sum() <= 0:
        raise ValueError("Las distribuciones deben tener masa positiva")
    expected_share = expected_array / expected_array.sum()
    actual_share = actual_array / actual_array.sum()
    return float(np.sum((actual_share - expected_share) * np.log(actual_share / expected_share)))


def detect_drift(psi: float, threshold: float = DRIFT_THRESHOLD) -> bool:
    return bool(psi >= threshold)


def _bin_counts(values: pd.Series, edges: list[float]) -> np.ndarray:
    counts, _ = np.histogram(values.to_numpy(dtype=float), bins=np.asarray(edges, dtype=float))
    return counts.astype(float)


def build_baseline(
    frame: pd.DataFrame,
    features: Iterable[str],
    buckets: int = BASELINE_BUCKETS,
) -> dict:
    """Construye el catálogo de distribución de referencia por feature."""
    baseline: dict[str, dict] = {}
    for feature in features:
        values = frame[feature].astype(float)
        quantiles = np.linspace(0, 1, buckets + 1)
        edges = np.unique(np.quantile(values, quantiles))
        if len(edges) < 3:
            edges = np.unique(np.concatenate([edges - 0.5, edges + 0.5]))
        counts = _bin_counts(values, [float(edge) for edge in edges])
        baseline[feature] = {
            "edges": [float(edge) for edge in edges],
            "proportions": [float(count) for count in counts / max(counts.sum(), 1)],
            "rows": int(len(values)),
        }
    return baseline


def evaluate_drift(
    baseline: dict[str, dict],
    frame: pd.DataFrame,
    threshold: float = DRIFT_THRESHOLD,
    alert: bool = True,
) -> dict:
    """Compara ``frame`` contra el baseline y alerta si algún feature deriva."""
    missing = [feature for feature in baseline if feature not in frame.columns]
    if missing:
        raise ValueError(f"Faltan features para medir drift: {sorted(missing)}")

    features: dict[str, dict] = {}
    for feature, catalog in baseline.items():
        counts = _bin_counts(frame[feature].astype(float), catalog["edges"])
        psi = population_stability_index(catalog["proportions"], counts)
        drifted = detect_drift(psi, threshold)
        features[feature] = {"psi": round(psi, 4), "drifted": drifted}

    drifted_features = sorted(name for name, item in features.items() if item["drifted"])
    result = {
        "threshold": threshold,
        "drifted": bool(drifted_features),
        "drifted_features": drifted_features,
        "features": features,
    }
    if alert and result["drifted"]:
        logger.warning(
            "drift_alert",
            extra={
                "threshold": threshold,
                "drifted_features": drifted_features,
                "max_psi": max((item["psi"] for item in features.values()), default=0.0),
            },
        )
    else:
        logger.info("drift_check_ok", extra={"threshold": threshold})
    return result
