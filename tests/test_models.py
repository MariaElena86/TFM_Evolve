from pathlib import Path

import pandas as pd
import pytest

from acciguard.data.pipeline import TARGET_COLUMN
from acciguard.features.build_features import (
    FEATURE_COLUMNS,
    build_features,
    make_model_frame,
)
from acciguard.models.evaluate import evaluate_multiclass

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_features_do_not_leak_target_or_identifiers(gold_frame: pd.DataFrame):
    bundle = build_features(gold_frame)
    assert TARGET_COLUMN not in bundle.X_train.columns
    assert "tramo_id" not in bundle.X_train.columns
    assert "carretera" not in bundle.X_train.columns
    assert "score_vulnerabilidad" not in bundle.X_train.columns
    assert list(bundle.X_train.columns) == FEATURE_COLUMNS


def test_split_is_disjoint_stratified_and_reproducible(gold_frame: pd.DataFrame):
    first = build_features(gold_frame, test_fraction=0.2, random_state=42)
    second = build_features(gold_frame, test_fraction=0.2, random_state=42)

    assert set(first.X_train.index).isdisjoint(set(first.X_test.index))
    assert len(first.X_train) + len(first.X_test) == len(gold_frame)
    assert len(first.X_test) == pytest.approx(len(gold_frame) * 0.2, abs=1)
    assert set(first.X_test.index) == set(second.X_test.index)

    train_share = first.y_train.value_counts(normalize=True).sort_index()
    test_share = first.y_test.value_counts(normalize=True).sort_index()
    assert train_share.sub(test_share).abs().max() < 0.05
    assert "stratified" in first.split_description


def test_build_features_rejects_missing_target(gold_frame: pd.DataFrame):
    with pytest.raises(ValueError, match="variable objetivo"):
        build_features(gold_frame.drop(columns=[TARGET_COLUMN]))


def test_build_features_rejects_invalid_test_fraction(gold_frame: pd.DataFrame):
    with pytest.raises(ValueError, match="test_fraction"):
        build_features(gold_frame, test_fraction=0)


def test_make_model_frame_rejects_ratio_out_of_range(gold_frame: pd.DataFrame):
    broken = gold_frame.copy()
    broken.loc[0, "pct_corzo"] = 2.0
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        make_model_frame(broken)


def test_make_model_frame_requires_every_feature(gold_frame: pd.DataFrame):
    with pytest.raises(ValueError, match="Faltan columnas requeridas"):
        make_model_frame(gold_frame.drop(columns=["pct_jabali"]))


def test_training_dataset_matches_feature_contract():
    """El Gold versionado es exactamente el dataset que entrena el modelo."""
    dataset = REPO_ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"
    if not dataset.is_file():
        pytest.skip("Gold versionado no disponible")
    frame = pd.read_csv(dataset)
    bundle = build_features(frame, test_fraction=0.2, random_state=42)
    assert list(bundle.X_train.columns) == FEATURE_COLUMNS
    assert set(bundle.y_train) == {"Alto", "Medio", "Bajo"}
    assert set(bundle.y_test) == {"Alto", "Medio", "Bajo"}


def test_multiclass_evaluation_reports_macro_metrics():
    result = evaluate_multiclass(
        ["Alto", "Medio", "Bajo", "Alto"],
        ["Alto", "Bajo", "Bajo", "Medio"],
    )
    assert 0 <= result["macro_f1"] <= 1
    assert len(result["confusion_matrix"]) == 3
