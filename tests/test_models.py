from pathlib import Path

import pandas as pd

from acciguard.features.build_features import build_features
from acciguard.models.evaluate import evaluate_multiclass


def test_temporal_features_do_not_leak_label_or_accident_count():
    fixture = Path(__file__).parent / "fixtures" / "acciguard_smoke.csv"
    frame = pd.read_csv(fixture)
    bundle = build_features(frame)
    assert "vulnerability_class" not in bundle.X_train
    assert "accident_count" not in bundle.X_train
    train_dates = pd.to_datetime(frame.loc[bundle.X_train.index, "event_datetime"])
    test_dates = pd.to_datetime(frame.loc[bundle.X_test.index, "event_datetime"])
    assert train_dates.max() < test_dates.min()


def test_multiclass_evaluation_reports_macro_metrics():
    result = evaluate_multiclass(
        ["Alto", "Medio", "Bajo", "Alto"],
        ["Alto", "Bajo", "Bajo", "Medio"],
    )
    assert 0 <= result["macro_f1"] <= 1
    assert len(result["confusion_matrix"]) == 3
