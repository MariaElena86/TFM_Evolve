from __future__ import annotations

import time
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from mlflow.tracking import MlflowClient

from acciguard.features.build_features import FEATURE_COLUMNS, build_features
from acciguard.observability import metrics as metrics_module

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_DATASET = REPO_ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"
MODEL_NAME = "AcciGuardVulnerabilidad"

SAMPLE_PAYLOAD = {
    "tramo_id": "TR-001",
    "total_accidentes": 42,
    "promedio_anual_acc": 14.0,
    "pct_nocturno": 0.57,
    "pct_cinegetico": 0.97,
    "pct_corzo": 0.66,
    "pct_jabali": 0.24,
    "pct_meses_criticos": 0.31,
    "total_victimas": 8,
    "pct_victimas": 0.19,
}


@pytest.fixture(scope="module")
def model_uri(tmp_path_factory) -> str:
    """Entrena, registra y publica como champion una versión real del modelo."""
    workdir = tmp_path_factory.mktemp("mlflow")
    tracking_uri = f"sqlite:///{(workdir / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(tracking_uri)

    frame = pd.read_csv(GOLD_DATASET)
    bundle = build_features(frame, test_fraction=0.2, random_state=42)
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.pipeline import Pipeline

    pipeline = Pipeline(
        [
            ("preprocessor", bundle.preprocessor),
            ("classifier", RandomForestClassifier(n_estimators=25, random_state=42)),
        ]
    )
    pipeline.fit(bundle.X_train, bundle.y_train)

    with mlflow.start_run(run_name="api-contract-fixture") as run:
        mlflow.sklearn.log_model(pipeline, artifact_path="model", serialization_format="pickle")
        run_id = run.info.run_id

    mlflow.register_model(f"runs:/{run_id}/model", MODEL_NAME)
    client = MlflowClient(tracking_uri=tracking_uri)
    client.set_registered_model_alias(MODEL_NAME, "champion", "1")
    return tracking_uri


@pytest.fixture
def client(model_uri: str, monkeypatch: pytest.MonkeyPatch):
    from app import api_fastapi

    monkeypatch.setenv("MLFLOW_TRACKING_URI", model_uri)
    monkeypatch.setenv("ACCI_GUARD_MODEL_URI", f"models:/{MODEL_NAME}@champion")
    api_fastapi._load_model.cache_clear()
    metrics_module.reset()
    with TestClient(api_fastapi.app) as test_client:
        yield test_client
    api_fastapi._load_model.cache_clear()
    metrics_module.reset()


def test_health_endpoint_reports_ok(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "acciguard-api"}


def test_predict_returns_typed_prediction(client: TestClient):
    response = client.post("/predict", json=SAMPLE_PAYLOAD)
    assert response.status_code == 200, response.text

    body = response.json()
    assert body["tramo_id"] == SAMPLE_PAYLOAD["tramo_id"]
    assert body["vulnerability_class"] in {"Alto", "Medio", "Bajo"}
    assert set(body["probabilities"]) == {"Alto", "Medio", "Bajo"}
    assert sum(body["probabilities"].values()) == pytest.approx(1.0, abs=1e-6)
    assert body["model_uri"].endswith("@champion")


def test_model_is_loaded_from_the_registry(client: TestClient):
    from app import api_fastapi

    model = api_fastapi._load_model()
    assert hasattr(model, "predict")
    assert hasattr(model, "classes_")


@pytest.mark.parametrize(
    "payload,reason",
    [
        ({**SAMPLE_PAYLOAD, "pct_corzo": 1.4}, "proporción fuera de rango"),
        ({**SAMPLE_PAYLOAD, "total_victimas": -3}, "contador negativo"),
        ({key: value for key, value in SAMPLE_PAYLOAD.items() if key != "pct_jabali"},
         "campo obligatorio ausente"),
        ({**SAMPLE_PAYLOAD, "tramo_id": ""}, "identificador vacío"),
        ({**SAMPLE_PAYLOAD, "extra_field": 1}, "campo desconocido"),
        ({**SAMPLE_PAYLOAD, "weather_phenomenon": "Lluvia"}, "campo desconocido"),
    ],
)
def test_predict_rejects_invalid_input(client: TestClient, payload: dict, reason: str):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422, reason
    assert isinstance(response.json()["detail"], list)


def test_predict_latency_is_bounded(client: TestClient):
    client.post("/predict", json=SAMPLE_PAYLOAD)
    samples = []
    for _ in range(10):
        started = time.perf_counter()
        response = client.post("/predict", json=SAMPLE_PAYLOAD)
        samples.append((time.perf_counter() - started) * 1000)
        assert response.status_code == 200

    average = sum(samples) / len(samples)
    assert average < 1000, f"Latencia media demasiado alta: {average:.1f} ms"


def test_metrics_endpoint_derives_volume_and_latency(client: TestClient):
    client.post("/predict", json=SAMPLE_PAYLOAD)
    client.post("/predict", json={**SAMPLE_PAYLOAD, "pct_corzo": 9.9})

    snapshot = client.get("/metrics").json()
    assert snapshot["requests_total"] == 2
    assert snapshot["errors_total"] == 1
    assert snapshot["error_rate"] == 0.5
    endpoint = snapshot["endpoints"]["/predict"]
    assert endpoint["requests"] == 2
    assert endpoint["latency_ms_p50"] > 0
    assert endpoint["latency_ms_p95"] >= endpoint["latency_ms_p50"]


def test_feature_columns_match_the_model_contract():
    """El contrato de la API y el del modelo coinciden feature a feature."""
    from app.api_fastapi import RoadSegment

    declared = set(RoadSegment.model_fields) - {"tramo_id"}
    assert declared == set(FEATURE_COLUMNS)
