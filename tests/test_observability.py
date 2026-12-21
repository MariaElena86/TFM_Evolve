from __future__ import annotations

import io
import json
import logging
from pathlib import Path

import pandas as pd
import pytest

from acciguard.features.build_features import FEATURE_COLUMNS
from acciguard.observability import drift as drift_module
from acciguard.observability.drift import (
    build_baseline,
    detect_drift,
    evaluate_drift,
    population_stability_index,
)
from acciguard.observability.metrics import record_request, reset, snapshot
from acciguard.utils.logger import JsonFormatter, get_logger

REPO_ROOT = Path(__file__).resolve().parents[1]
BASELINE_FILE = REPO_ROOT / "config" / "drift_baseline.json"
GOLD_DATASET = REPO_ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@pytest.fixture
def gold() -> pd.DataFrame:
    return pd.read_csv(GOLD_DATASET)


# --- Logging estructurado -------------------------------------------------


def test_logger_emits_machine_parseable_json():
    logger = get_logger("acciguard.tests.json")
    stream = io.StringIO()
    logger.handlers[0].stream = stream

    logger.info("inference_started", extra={"tramo_id": "TR-001", "batch_size": 3})

    payload = json.loads(stream.getvalue())
    assert payload["level"] == "INFO"
    assert payload["logger"] == "acciguard.tests.json"
    assert payload["message"] == "inference_started"
    assert payload["tramo_id"] == "TR-001"
    assert payload["batch_size"] == 3
    assert "timestamp" in payload
    assert "T" in payload["timestamp"]


def test_json_formatter_serialises_errors_and_extra_fields():
    formatter = JsonFormatter()
    record = logging.LogRecord(
        "acciguard", logging.ERROR, __file__, 10, "boom", (), None
    )
    record.extra_field = "value"

    payload = json.loads(formatter.format(record))
    assert payload["level"] == "ERROR"
    assert payload["message"] == "boom"
    assert payload["extra_field"] == "value"


# --- Métricas derivadas de los logs --------------------------------------


def test_metrics_derive_volume_errors_and_latency_distribution():
    reset()
    record_request("/predict", 200, 12.0)
    record_request("/predict", 200, 30.0)
    record_request("/predict", 422, 5.0)
    record_request("/health", 200, 1.0)

    result = snapshot()
    assert result["requests_total"] == 4
    assert result["errors_total"] == 1
    assert result["error_rate"] == 0.25

    predict = result["endpoints"]["/predict"]
    assert predict["requests"] == 3
    assert predict["errors"] == 1
    assert predict["latency_ms_p50"] == 12.0
    assert predict["latency_ms_p50"] <= predict["latency_ms_p95"] <= predict["latency_ms_max"]
    assert predict["latency_ms_max"] == 30.0
    reset()


def test_metrics_start_empty_and_are_resettable():
    reset()
    assert snapshot()["requests_total"] == 0
    record_request("/health", 200, 1.0)
    assert snapshot()["requests_total"] == 1
    reset()
    assert snapshot()["requests_total"] == 0


# --- Drift y alerta -------------------------------------------------------


def test_psi_is_zero_for_identical_distributions():
    values = [0.2, 0.3, 0.5]
    assert population_stability_index(values, values) == pytest.approx(0.0, abs=1e-9)


def test_psi_detects_a_complete_distribution_shift():
    baseline = [0.9, 0.05, 0.05]
    shifted = [0.05, 0.05, 0.9]
    assert population_stability_index(baseline, shifted) > drift_module.DRIFT_THRESHOLD


def test_detect_drift_uses_the_documented_threshold():
    assert detect_drift(drift_module.DRIFT_THRESHOLD) is True
    assert detect_drift(drift_module.DRIFT_THRESHOLD - 0.01) is False
    assert detect_drift(0.3, threshold=0.25) is True


def test_drift_alert_is_emitted_only_above_threshold(gold: pd.DataFrame):
    baseline = build_baseline(gold, FEATURE_COLUMNS)

    capture = _Capture()
    drift_module.logger.addHandler(capture)
    try:
        clean = evaluate_drift(baseline, gold, threshold=drift_module.DRIFT_THRESHOLD)
        assert clean["drifted"] is False
        assert clean["drifted_features"] == []
        assert not [r for r in capture.records if r.getMessage() == "drift_alert"]

        capture.records.clear()
        shifted = gold.copy()
        shifted["pct_nocturno"] = 1.0 - shifted["pct_nocturno"]
        shifted["total_accidentes"] = shifted["total_accidentes"] * 50 + 500
        noisy = evaluate_drift(baseline, shifted, threshold=drift_module.DRIFT_THRESHOLD)
        assert noisy["drifted"] is True
        assert noisy["drifted_features"]

        alerts = [r for r in capture.records if r.getMessage() == "drift_alert"]
        assert alerts, "La alerta de drift no se emitió por encima del umbral"
        assert alerts[0].drifted_features == noisy["drifted_features"]
        assert alerts[0].threshold == drift_module.DRIFT_THRESHOLD
    finally:
        drift_module.logger.removeHandler(capture)


def test_evaluate_drift_requires_every_baseline_feature(gold: pd.DataFrame):
    baseline = build_baseline(gold, FEATURE_COLUMNS)
    with pytest.raises(ValueError, match="Faltan features"):
        evaluate_drift(baseline, gold.drop(columns=["pct_corzo"]))


# --- Baseline versionado ---------------------------------------------------


def test_versioned_drift_baseline_matches_the_gold_dataset(gold: pd.DataFrame):
    assert BASELINE_FILE.is_file(), "Falta config/drift_baseline.json versionado"
    stored = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))

    assert set(stored) == set(FEATURE_COLUMNS)
    for feature, catalog in stored.items():
        assert catalog["rows"] == len(gold)
        assert len(catalog["edges"]) == len(catalog["proportions"]) + 1
        assert sum(catalog["proportions"]) == pytest.approx(1.0, abs=1e-9)

    regenerated = build_baseline(gold, FEATURE_COLUMNS)
    for feature in FEATURE_COLUMNS:
        assert stored[feature]["edges"] == pytest.approx(regenerated[feature]["edges"])


def test_real_dataset_has_no_drift_against_its_own_baseline(gold: pd.DataFrame):
    stored = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    result = evaluate_drift(stored, gold)
    assert result["drifted"] is False
