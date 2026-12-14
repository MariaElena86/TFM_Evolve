from __future__ import annotations

import os
from datetime import datetime
from functools import lru_cache
from typing import Literal

import mlflow.sklearn
import pandas as pd
from fastapi import FastAPI, HTTPException
from mlflow.exceptions import MlflowException
from pydantic import BaseModel, Field

from acciguard.features.build_features import make_model_frame

app = FastAPI(title="AcciGuard Burgos API", version="0.1.0")


class RoadCondition(BaseModel):
    segment_id: str = Field(min_length=1)
    event_datetime: datetime
    weather_phenomenon: Literal["Nieve", "Niebla", "Lluvia"]
    visibility_m: float = Field(ge=0)
    precipitation_mm: float = Field(ge=0)
    temperature_c: float


@lru_cache(maxsize=1)
def _load_model():
    model_uri = os.getenv("ACCI_GUARD_MODEL_URI", "models:/AcciGuardVulnerabilidad@champion")
    try:
        return mlflow.sklearn.load_model(model_uri)
    except MlflowException as error:
        raise HTTPException(
            status_code=503,
            detail=f"Modelo AcciGuard no disponible en MLflow ({model_uri}): {error}",
        ) from error


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "acciguard-api"}


@app.post("/predict")
def predict(condition: RoadCondition) -> dict:
    input_frame = pd.DataFrame([condition.model_dump()])
    model_frame = make_model_frame(input_frame)
    feature_columns = [
        "visibility_m",
        "precipitation_mm",
        "temperature_c",
        "segment_id",
        "weather_phenomenon",
        "time_period",
        "month",
    ]
    features = model_frame[feature_columns]
    model = _load_model()
    prediction = str(model.predict(features)[0])
    probabilities = {
        str(label): float(probability)
        for label, probability in zip(model.classes_, model.predict_proba(features)[0])
    }
    return {
        "segment_id": condition.segment_id,
        "vulnerability_class": prediction,
        "probabilities": probabilities,
        "model_uri": os.getenv(
            "ACCI_GUARD_MODEL_URI", "models:/AcciGuardVulnerabilidad@champion"
        ),
    }
