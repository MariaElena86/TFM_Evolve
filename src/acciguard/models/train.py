from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from mlflow.models import infer_signature
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from acciguard.data.pipeline import CLASSES, TARGET_COLUMN, validate_gold
from acciguard.features.build_features import build_features
from acciguard.models.baseline import make_baseline
from acciguard.models.evaluate import evaluate_multiclass


def candidate_estimators(model_config: dict, random_state: int) -> dict:
    config = model_config["models"]
    return {
        "baseline_mayoritario": make_baseline(random_state),
        "regresion_logistica": LogisticRegression(
            max_iter=config["logistic_regression"]["max_iter"],
            class_weight=config["logistic_regression"]["class_weight"],
            random_state=random_state,
        ),
        "arbol_decision": DecisionTreeClassifier(
            max_depth=config["decision_tree"]["max_depth"],
            class_weight=config["decision_tree"]["class_weight"],
            random_state=random_state,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=config["random_forest"]["n_estimators"],
            max_depth=config["random_forest"]["max_depth"],
            class_weight=config["random_forest"]["class_weight"],
            random_state=random_state,
            n_jobs=-1,
        ),
    }


def train(
    data_path: str | Path,
    tracking_uri: str | None = None,
    config_path: str | Path = "config/model_config.yaml",
) -> str:
    with Path(config_path).open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    model_config = config["model"]
    random_state = config["experiment"]["random_seed"]
    data_file = Path(data_path)
    frame = pd.read_csv(data_file)
    validate_gold(frame)
    target = model_config["target"]
    if target != TARGET_COLUMN:
        raise ValueError(f"El modelo debe entrenar sobre {TARGET_COLUMN}, no {target}")
    bundle = build_features(
        frame,
        test_fraction=model_config["test_fraction"],
        random_state=random_state,
    )

    mlflow.set_tracking_uri(
        tracking_uri
        or os.getenv("MLFLOW_TRACKING_URI", config["experiment"]["tracking_uri"])
    )
    mlflow.set_experiment(config["experiment"]["name"])

    best_run_id = ""
    best_score = float("-inf")
    candidate_rows: list[dict] = []
    with mlflow.start_run(run_name="acciguard-model-comparison"):
        mlflow.log_param("dataset_sha256", _sha256(data_file))
        mlflow.log_param("dataset_rows", len(frame))
        mlflow.log_param("split_strategy", model_config["split_strategy"])
        mlflow.log_param("split_detail", bundle.split_description)
        mlflow.log_param("test_fraction", model_config["test_fraction"])
        mlflow.log_param("feature_columns", ",".join(bundle.X_train.columns))
        mlflow.log_param("target", target)
        mlflow.log_param("random_seed", random_state)
        mlflow.log_param("label_classes", ",".join(sorted(frame[target].unique())))

        for name, estimator in candidate_estimators(model_config, random_state).items():
            pipeline = Pipeline(
                [("preprocessor", bundle.preprocessor), ("classifier", estimator)]
            )
            with mlflow.start_run(run_name=name, nested=True) as child:
                pipeline.fit(bundle.X_train, bundle.y_train)
                predictions = pipeline.predict(bundle.X_test)
                report = evaluate_multiclass(
                    bundle.y_test,
                    predictions,
                    labels=tuple(config["metrics"]["labels"]),
                )
                mlflow.log_param("candidate", name)
                mlflow.log_metric("test_macro_f1", report["macro_f1"])
                mlflow.log_metric("test_balanced_accuracy", report["balanced_accuracy"])
                for label in config["metrics"]["labels"]:
                    mlflow.log_metric(
                        f"test_recall_{label.casefold()}",
                        report["classification_report"][label]["recall"],
                    )

                signature = infer_signature(bundle.X_train, predictions)
                with tempfile.TemporaryDirectory() as temp_dir:
                    temp_path = Path(temp_dir)
                    report_path = temp_path / "evaluation.json"
                    report_path.write_text(
                        json.dumps(report, ensure_ascii=False, indent=2)
                    )
                    mlflow.log_artifact(str(report_path), artifact_path="evaluation")

                    confusion_path = temp_path / "confusion_matrix.png"
                    _write_confusion_plot(
                        confusion_path,
                        report["confusion_matrix"],
                        tuple(config["metrics"]["labels"]),
                    )
                    mlflow.log_artifact(str(confusion_path), artifact_path="plots")

                    summary_path = temp_path / "run_summary.md"
                    summary_path.write_text(
                        _run_summary(name, report, bundle.split_description),
                        encoding="utf-8",
                    )
                    mlflow.log_artifact(str(summary_path), artifact_path="reports")

                mlflow.sklearn.log_model(
                    pipeline,
                    artifact_path="model",
                    signature=signature,
                    input_example=bundle.X_train.head(5),
                    # Pickle explícito: mismo formato en MLflow 2.x (CI) y 3.x.
                    serialization_format="pickle",
                )

                candidate_rows.append(
                    {
                        "candidate": name,
                        "macro_f1": report["macro_f1"],
                        "balanced_accuracy": report["balanced_accuracy"],
                        "run_id": child.info.run_id,
                    }
                )
                if report["macro_f1"] > best_score:
                    best_score = report["macro_f1"]
                    best_run_id = child.info.run_id

        mlflow.log_metric("best_test_macro_f1", best_score)
        mlflow.set_tag("best_run_id", best_run_id)
        mlflow.set_tag("baseline_candidate", "baseline_mayoritario")
        comparison_path = Path(tempfile.mkdtemp()) / "model_comparison.csv"
        pd.DataFrame(candidate_rows).to_csv(comparison_path, index=False)
        mlflow.log_artifact(str(comparison_path), artifact_path="reports")
    return best_run_id


def _write_confusion_plot(path: Path, matrix: list[list[int]], labels: tuple[str, ...]) -> None:
    fig, axis = plt.subplots(figsize=(5, 4))
    axis.imshow(matrix, cmap="Blues")
    axis.set_xticks(range(len(labels)), labels)
    axis.set_yticks(range(len(labels)), labels)
    axis.set_xlabel("Predicho")
    axis.set_ylabel("Real")
    axis.set_title("Matriz de confusión")
    for row in range(len(labels)):
        for column in range(len(labels)):
            axis.text(
                column,
                row,
                str(matrix[row][column]),
                ha="center",
                va="center",
                color="black",
            )
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def _run_summary(name: str, report: dict, split_description: str) -> str:
    lines = [
        f"# Run: {name}",
        "",
        f"- Split: `{split_description}`",
        f"- Macro F1: {report['macro_f1']:.4f}",
        f"- Balanced accuracy: {report['balanced_accuracy']:.4f}",
        "",
        "## Recall por clase",
        "",
        "| Clase | Recall | Precision | F1-score |",
        "| --- | ---: | ---: | ---: |",
    ]
    for label in ("Alto", "Medio", "Bajo"):
        row = report["classification_report"][label]
        lines.append(
            f"| {label} | {row['recall']:.4f} | {row['precision']:.4f} | {row['f1-score']:.4f} |"
        )
    lines.extend(["", f"Clases evaluadas: {', '.join(CLASSES)}", ""])
    return "\n".join(lines)


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
