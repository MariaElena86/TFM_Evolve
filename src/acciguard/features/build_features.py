from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "vulnerability_class"
NUMERIC_FEATURES = ["visibility_m", "precipitation_mm", "temperature_c"]
CATEGORICAL_FEATURES = ["segment_id", "weather_phenomenon", "time_period", "month"]


@dataclass
class FeatureBundle:
    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    preprocessor: ColumnTransformer
    test_start: str


def make_model_frame(frame: pd.DataFrame) -> pd.DataFrame:
    required = {
        "segment_id",
        "event_datetime",
        "weather_phenomenon",
        *NUMERIC_FEATURES,
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Faltan columnas requeridas para modelado: {sorted(missing)}")

    result = frame.copy()
    timestamps = pd.to_datetime(result["event_datetime"], errors="coerce")
    if timestamps.isna().any():
        raise ValueError("event_datetime contiene fechas inválidas")
    result["event_datetime"] = timestamps
    result["time_period"] = timestamps.dt.hour.map(
        lambda hour: "Noche" if hour >= 22 or hour < 6 else "Día"
    )
    result["month"] = timestamps.dt.month.astype(str)
    return result


def build_features(frame: pd.DataFrame, test_fraction: float = 0.2) -> FeatureBundle:
    """Reserva el tramo temporal más reciente para test, evitando leakage temporal."""
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction debe estar entre 0 y 1")
    if TARGET not in frame:
        raise ValueError(f"Falta la variable objetivo {TARGET}")
    model_frame = make_model_frame(frame).sort_values("event_datetime")
    calendar_dates = model_frame["event_datetime"].dt.normalize()
    unique_dates = calendar_dates.drop_duplicates().sort_values()
    if len(unique_dates) < 2:
        raise ValueError("Se necesitan al menos dos marcas temporales distintas")

    split_index = max(1, min(len(unique_dates) - 1, int(len(unique_dates) * (1 - test_fraction))))
    test_start = str(unique_dates.iloc[split_index])
    train_mask = calendar_dates < pd.Timestamp(test_start)
    train = model_frame.loc[train_mask]
    test = model_frame.loc[~train_mask]
    if train.empty or test.empty:
        raise ValueError("El split temporal produjo un conjunto vacío")

    features = [*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]
    X_train = train[features]
    X_test = test[features]
    y_train = train[TARGET].astype(str)
    y_test = test[TARGET].astype(str)

    numeric_pipe = StandardScaler()
    preprocessor = ColumnTransformer(
        [
            ("numeric", numeric_pipe, NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )
    return FeatureBundle(X_train, X_test, y_train, y_test, preprocessor, test_start)
