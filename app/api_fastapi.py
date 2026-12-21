from __future__ import annotations

import os
import time
from functools import lru_cache
from typing import Literal

import mlflow.sklearn
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from mlflow.exceptions import MlflowException
from pydantic import BaseModel, Field

from acciguard.data.pipeline import CLASSES
from acciguard.features.build_features import FEATURE_COLUMNS, make_model_frame
from acciguard.observability.metrics import record_request
from acciguard.utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(title="AcciGuard Burgos API", version="0.2.0")


class RoadSegment(BaseModel):
    """Entrada tipada de inferencia: agregados de un tramo de la red de Burgos."""

    tramo_id: str = Field(min_length=1, description="Identificador del tramo kilométrico")
    total_accidentes: int = Field(ge=0, description="Accidentes acumulados 2023-2025")
    promedio_anual_acc: float = Field(ge=0, description="Accidentes por año")
    pct_nocturno: float = Field(ge=0, le=1, description="Proporción nocturna/crepuscular")
    pct_cinegetico: float = Field(ge=0, le=1, description="Proporción de fauna cinegética")
    pct_corzo: float = Field(ge=0, le=1, description="Proporción de colisiones con corzo")
    pct_jabali: float = Field(ge=0, le=1, description="Proporción de colisiones con jabalí")
    pct_meses_criticos: float = Field(ge=0, le=1, description="Proporción en meses de celo/caza")
    total_victimas: int = Field(ge=0, description="Víctimas acumuladas")
    pct_victimas: float = Field(ge=0, le=1, description="Proporción de accidentes con víctimas")

    model_config = {"extra": "forbid"}


class PredictionResponse(BaseModel):
    """Salida tipada de inferencia."""

    tramo_id: str
    vulnerability_class: Literal["Alto", "Medio", "Bajo"]
    probabilities: dict[str, float]
    model_uri: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str


def _default_model_uri() -> str:
    return os.getenv("ACCI_GUARD_MODEL_URI", "models:/AcciGuardVulnerabilidad@champion")


@lru_cache(maxsize=1)
def _load_model():
    model_uri = _default_model_uri()
    try:
        model = mlflow.sklearn.load_model(model_uri)
    except MlflowException as error:
        logger.error(
            "model_load_failed",
            extra={"model_uri": model_uri, "error": str(error)},
        )
        raise HTTPException(
            status_code=503,
            detail=f"Modelo AcciGuard no disponible en MLflow ({model_uri}): {error}",
        ) from error
    logger.info("model_loaded", extra={"model_uri": model_uri})
    return model


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="acciguard-api")


@app.get("/metrics")
def metrics() -> dict:
    """Métricas derivadas de los logs de inferencia (volumen, errores y latencia)."""
    from acciguard.observability.metrics import snapshot

    return snapshot()


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    """Instrumenta cada petición (incluidas las rechazadas por contrato)."""
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        latency_ms = (time.perf_counter() - started) * 1000
        record_request(endpoint=request.url.path, status=status, latency_ms=latency_ms)
        logger.info(
            "request_served",
            extra={
                "endpoint": request.url.path,
                "status": status,
                "latency_ms": round(latency_ms, 3),
                "method": request.method,
            },
        )


@app.post("/predict", response_model=PredictionResponse)
def predict(segment: RoadSegment) -> PredictionResponse:
    input_frame = pd.DataFrame([segment.model_dump()])
    model_frame = make_model_frame(input_frame)
    features = model_frame[FEATURE_COLUMNS]
    model = _load_model()
    prediction = str(model.predict(features)[0])
    probabilities = {
        str(label): float(probability)
        for label, probability in zip(model.classes_, model.predict_proba(features)[0])
    }
    if prediction not in CLASSES:
        raise HTTPException(status_code=422, detail=f"Clase no soportada: {prediction}")
    logger.info(
        "prediction_served",
        extra={
            "tramo_id": segment.tramo_id,
            "vulnerability_class": prediction,
            "model_uri": _default_model_uri(),
        },
    )
    return PredictionResponse(
        tramo_id=segment.tramo_id,
        vulnerability_class=prediction,  # type: ignore[arg-type]
        probabilities=probabilities,
        model_uri=_default_model_uri(),
    )
