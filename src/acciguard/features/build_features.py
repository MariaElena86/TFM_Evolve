from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from acciguard.data.pipeline import CLASSES, ID_COLUMN, TARGET_COLUMN

#: Mismas features que usa el notebook 04_modelado_ml.ipynb, para que el
#: modelo servido en producción coincida con el modelo analizado en el TFM.
FEATURE_COLUMNS = [
    "total_accidentes",
    "promedio_anual_acc",
    "pct_nocturno",
    "pct_cinegetico",
    "pct_corzo",
    "pct_jabali",
    "pct_meses_criticos",
    "total_victimas",
    "pct_victimas",
]
NUMERIC_FEATURES = FEATURE_COLUMNS
CATEGORICAL_FEATURES: list[str] = []
RATIO_FEATURES = [
    "pct_nocturno",
    "pct_cinegetico",
    "pct_corzo",
    "pct_jabali",
    "pct_meses_criticos",
    "pct_victimas",
]


@dataclass
class FeatureBundle:
    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    preprocessor: ColumnTransformer
    split_description: str


def make_model_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Selecciona y valida las columnas de entrada del modelo (inferencia o train)."""
    required = {ID_COLUMN, *FEATURE_COLUMNS}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Faltan columnas requeridas para modelado: {sorted(missing)}")

    result = frame.copy()
    for column in FEATURE_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    invalid = [column for column in FEATURE_COLUMNS if result[column].isna().any()]
    if invalid:
        raise ValueError(f"Columnas numéricas con valores no convertibles: {sorted(invalid)}")

    out_of_range = [
        column
        for column in RATIO_FEATURES
        if ((result[column] < 0) | (result[column] > 1)).any()
    ]
    if out_of_range:
        raise ValueError(f"Proporciones fuera de [0, 1]: {sorted(out_of_range)}")

    negatives = [
        column
        for column in ("total_accidentes", "promedio_anual_acc", "total_victimas")
        if (result[column] < 0).any()
    ]
    if negatives:
        raise ValueError(f"Contadores negativos no permitidos: {sorted(negatives)}")

    return result[[ID_COLUMN, *FEATURE_COLUMNS]]


def build_features(
    frame: pd.DataFrame,
    test_fraction: float = 0.2,
    random_state: int = 42,
) -> FeatureBundle:
    """Construye train/test estratificados sobre el Gold.

    El Gold agrega por tramo y ya no conserva fechas, por lo que el corte es
    estratificado y reproducible (semilla fija) en lugar de temporal.
    """
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction debe estar entre 0 y 1")
    if TARGET_COLUMN not in frame:
        raise ValueError(f"Falta la variable objetivo {TARGET_COLUMN}")
    missing = set(FEATURE_COLUMNS).difference(frame.columns)
    if missing:
        raise ValueError(f"Faltan features: {sorted(missing)}")

    model_frame = make_model_frame(frame)
    labels = frame[TARGET_COLUMN].astype(str)
    if set(labels) != set(CLASSES):
        ausentes = sorted(set(CLASSES) - set(labels))
        raise ValueError(f"Se necesitan las tres clases para estratificar; faltan: {ausentes}")

    X = model_frame[FEATURE_COLUMNS]
    y = labels
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_fraction,
        stratify=y,
        random_state=random_state,
    )
    if X_train.empty or X_test.empty:
        raise ValueError("El split produjo un conjunto vacío")

    split_description = (
        f"stratified_shuffle_holdout(test_fraction={test_fraction}, random_state={random_state})"
    )
    numeric_pipe = StandardScaler()
    preprocessor = ColumnTransformer(
        [
            ("numeric", numeric_pipe, NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )
    return FeatureBundle(X_train, X_test, y_train, y_test, preprocessor, split_description)
