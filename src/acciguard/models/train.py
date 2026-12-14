from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from acciguard.data.pipeline import validate_gold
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
    bundle = build_features(frame, test_fraction=model_config["test_fraction"])

    mlflow.set_tracking_uri(
        tracking_uri
        or os.getenv("MLFLOW_TRACKING_URI", config["experiment"]["tracking_uri"])
    )
    mlflow.set_experiment(config["experiment"]["name"])

    best_run_id = ""
    best_score = float("-inf")
    with mlflow.start_run(run_name="acciguard-model-comparison"):
        mlflow.log_param("dataset_sha256", _sha256(data_file))
        mlflow.log_param("split_strategy", "chronological_holdout")
        mlflow.log_param("test_start", bundle.test_start)
        mlflow.log_param("feature_columns", ",".join(bundle.X_train.columns))
        mlflow.log_param("target", model_config["target"])
        mlflow.log_param("random_seed", random_state)
        mlflow.log_param("label_classes", ",".join(sorted(frame["vulnerability_class"].unique())))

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

                with tempfile.TemporaryDirectory() as temp_dir:
                    report_path = Path(temp_dir) / "evaluation.json"
                    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2))
                    mlflow.log_artifact(str(report_path), artifact_path="evaluation")
                mlflow.sklearn.log_model(pipeline, artifact_path="model")

                if report["macro_f1"] > best_score:
                    best_score = report["macro_f1"]
                    best_run_id = child.info.run_id

        mlflow.log_metric("best_test_macro_f1", best_score)
        mlflow.set_tag("best_run_id", best_run_id)
    return best_run_id


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
