from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from acciguard.data.pipeline import CLASSES

#: Columnas del contrato Gold (mismas que `src/acciguard/data/pipeline.py`).
GOLD_COLUMNS = [
    "tramo_id",
    "carretera",
    "tipo_via",
    "titularidad_via",
    "total_accidentes",
    "promedio_anual_acc",
    "pct_nocturno",
    "pct_cinegetico",
    "pct_corzo",
    "pct_jabali",
    "pct_meses_criticos",
    "total_victimas",
    "pct_victimas",
    "score_vulnerabilidad",
    "vulnerabilidad",
]


def make_gold(rows: int = 30, seed: int = 42) -> pd.DataFrame:
    """Dataset Gold sintético, reproducible y con las tres clases presentes."""
    if rows < len(CLASSES):
        raise ValueError(f"Se necesitan al menos {len(CLASSES)} filas")
    rng = np.random.default_rng(seed)
    labels = [CLASSES[index % len(CLASSES)] for index in range(rows)]
    frame = pd.DataFrame(
        {
            "tramo_id": [f"TR-{index:03d}" for index in range(rows)],
            "carretera": [f"N-{(index % 5) + 1}" for index in range(rows)],
            "tipo_via": np.where(rng.random(rows) > 0.5, "Carretera", "Autovía"),
            "titularidad_via": np.where(rng.random(rows) > 0.5, "Autonómica", "Estatal"),
            "total_accidentes": rng.integers(1, 60, rows),
            "promedio_anual_acc": rng.uniform(0.3, 20.0, rows).round(2),
            "pct_nocturno": rng.random(rows).round(3),
            "pct_cinegetico": rng.random(rows).round(3),
            "pct_corzo": rng.random(rows).round(3),
            "pct_jabali": rng.random(rows).round(3),
            "pct_meses_criticos": rng.random(rows).round(3),
            "total_victimas": rng.integers(0, 25, rows),
            "pct_victimas": rng.random(rows).round(3),
            "score_vulnerabilidad": rng.random(rows).round(4),
            "vulnerabilidad": labels,
        }
    )
    return frame.sort_values("tramo_id").reset_index(drop=True)


@pytest.fixture
def gold_frame() -> pd.DataFrame:
    return make_gold()
