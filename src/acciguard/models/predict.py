from __future__ import annotations

import pandas as pd


def predict(model, frame: pd.DataFrame) -> dict:
    predictions = model.predict(frame)
    probabilities = model.predict_proba(frame) if hasattr(model, "predict_proba") else None
    return {
        "predictions": predictions.tolist(),
        "probabilities": probabilities.tolist() if probabilities is not None else None,
    }
