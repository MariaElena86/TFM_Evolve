from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import mlflow
import pandas as pd
import pytest
from mlflow.models import get_model_info
from mlflow.tracking import MlflowClient

from acciguard.data.pipeline import sha256_file
from acciguard.features.build_features import FEATURE_COLUMNS
from acciguard.models.train import train

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "acciguard_smoke.csv"
GOLD_DATASET = REPO_ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"
CONFIG = REPO_ROOT / "config" / "model_config.yaml"
TRAIN_SCRIPT = REPO_ROOT / "scripts" / "train.py"
PREDICT_SCRIPT = REPO_ROOT / "scripts" / "predict.py"
EXPERIMENT = "acciguard-burgos"


@pytest.fixture(scope="module")
def tracking_uri(tmp_path_factory) -> str:
    uri = f"sqlite:///{(tmp_path_factory.mktemp('mlflow') / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(uri)
    return uri


@pytest.fixture(scope="module")
def trained_run_id(tracking_uri: str) -> str:
    return train(FIXTURE, tracking_uri=tracking_uri, config_path=CONFIG)


def all_runs(client: MlflowClient):
    experiment = client.get_experiment_by_name(EXPERIMENT)
    assert experiment is not None, "El experimento no se creó en MLflow"
    return client.search_runs([experiment.experiment_id])


def parent_run(client: MlflowClient):
    """Run raíz de la comparación (contiene los parámetros del experimento)."""
    parents = [run for run in all_runs(client) if "best_run_id" in run.data.tags]
    assert len(parents) == 1, "Debe existir exactamente un run raíz de comparación"
    return parents[0]


def test_train_records_the_dataset_version_and_a_comparable_metric(
    tracking_uri: str, trained_run_id: str
):
    client = MlflowClient(tracking_uri=tracking_uri)
    parent = parent_run(client)
    best = client.get_run(trained_run_id)

    assert best.data.params["candidate"]
    assert parent.data.params["dataset_sha256"] == sha256_file(FIXTURE)
    assert parent.data.params["dataset_rows"] == str(len(pd.read_csv(FIXTURE)))
    assert parent.data.params["target"] == "vulnerabilidad"
    assert parent.data.params["split_strategy"] == "stratified_holdout"
    assert "stratified" in parent.data.params["split_detail"]
    assert set(parent.data.params["feature_columns"].split(",")) == set(FEATURE_COLUMNS)
    assert 0 <= parent.data.metrics["best_test_macro_f1"] <= 1
    assert parent.data.tags["best_run_id"] == trained_run_id


def test_every_candidate_leaves_comparable_metrics_and_artifacts(
    tracking_uri: str, trained_run_id: str
):
    client = MlflowClient(tracking_uri=tracking_uri)
    runs = all_runs(client)
    candidates = [run for run in runs if "candidate" in run.data.params]
    assert len(candidates) == 4

    for run in candidates:
        assert {"test_macro_f1", "test_balanced_accuracy"}.issubset(run.data.metrics)
        assert run.data.params["candidate"] == run.info.run_name

        top_level = {item.path for item in client.list_artifacts(run.info.run_id)}
        assert {"evaluation", "plots", "reports"}.issubset(top_level)

        def files(subdir: str) -> set[str]:
            return {
                item.path for item in client.list_artifacts(run.info.run_id, subdir)
            }

        assert "evaluation/evaluation.json" in files("evaluation")
        assert "plots/confusion_matrix.png" in files("plots")
        assert "reports/run_summary.md" in files("reports")
        assert "model/MLmodel" in files("model")
        assert "model/input_example.json" in files("model"), "Falta el ejemplo de entrada"

    parent = parent_run(client)
    assert parent.data.params["random_seed"] == "42"
    parent_artifacts = {
        item.path for item in client.list_artifacts(parent.info.run_id, "reports")
    }
    assert "reports/model_comparison.csv" in parent_artifacts
    assert parent.data.tags["best_run_id"] == trained_run_id


def test_registered_candidate_model_carries_a_signature(tracking_uri: str, trained_run_id: str):
    info = get_model_info(f"runs:/{trained_run_id}/model")
    assert info.signature is not None
    assert set(info.signature.inputs.input_names()) == set(FEATURE_COLUMNS)
    assert info.signature.outputs is not None
    assert info.run_id == trained_run_id


def test_train_rejects_a_dataset_outside_the_contract(tmp_path: Path, tracking_uri: str):
    broken = tmp_path / "broken.csv"
    broken.write_text("segment_id,visibility_m\nA1,100\n", encoding="utf-8")
    with pytest.raises(ValueError, match="contrato"):
        train(broken, tracking_uri=tracking_uri, config_path=CONFIG)


def _env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["MLFLOW_DISABLE_AGENT_HINT"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), env.get("PYTHONPATH", "")])
    env.update(extra or {})
    return env


def test_documented_train_command_runs_without_errors(tmp_path: Path):
    """README §'Entrenar el modelo': `python scripts/train.py ...` no falla."""
    tracking_uri = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"
    result = subprocess.run(
        [
            sys.executable,
            str(TRAIN_SCRIPT),
            "--data-path",
            str(FIXTURE),
            "--tracking-uri",
            tracking_uri,
        ],
        capture_output=True,
        text=True,
        env=_env({"MLFLOW_TRACKING_URI": tracking_uri}),
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, result.stderr
    assert "mejor run" in result.stdout


def test_documented_predict_command_runs_without_errors(tmp_path: Path, trained_run_id: str):
    """README §'Obtener una predicción': `python scripts/predict.py ...` no falla."""
    payload = tmp_path / "input.json"
    payload.write_text(
        json.dumps(
            {
                "tramo_id": "TR-001",
                "total_accidentes": 42,
                "promedio_anual_acc": 14.0,
                "pct_nocturno": 0.57,
                "pct_cinegetico": 0.97,
                "pct_corzo": 0.66,
                "pct_jabali": 0.24,
                "pct_meses_criticos": 0.31,
                "total_victimas": 8,
                "pct_victimas": 0.19,
            }
        ),
        encoding="utf-8",
    )
    tracking_uri = mlflow.get_tracking_uri()
    result = subprocess.run(
        [
            sys.executable,
            str(PREDICT_SCRIPT),
            "--input",
            str(payload),
            "--model-uri",
            f"runs:/{trained_run_id}/model",
        ],
        capture_output=True,
        text=True,
        env=_env({"MLFLOW_TRACKING_URI": tracking_uri}),
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, result.stderr
    prediction = json.loads(result.stdout.strip().splitlines()[-1])
    assert prediction["predictions"][0] in {"Alto", "Medio", "Bajo"}


def test_training_on_the_versioned_gold_dataset_works(tracking_uri: str):
    """Entrena sobre el Gold versionado (el dataset real del TFM)."""
    if not GOLD_DATASET.is_file():
        pytest.skip("Gold versionado no disponible")
    run_id = train(GOLD_DATASET, tracking_uri=tracking_uri, config_path=CONFIG)
    assert run_id
