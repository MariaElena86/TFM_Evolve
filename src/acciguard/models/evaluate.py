from __future__ import annotations

from sklearn.metrics import (
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)


def evaluate_multiclass(y_true, y_pred, labels=("Alto", "Medio", "Bajo")) -> dict:
    return {
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=list(labels)).tolist(),
        "classification_report": classification_report(
            y_true, y_pred, labels=list(labels), output_dict=True, zero_division=0
        ),
    }
