from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
import pytest
from mlflow.tracking import MlflowClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from acciguard.features.build_features import build_features

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_DATASET = REPO_ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"
PROMOTE_SCRIPT = REPO_ROOT / "scripts" / "promote_model.py"
MODEL_NAME = "AcciGuardVulnerabilidad"


@pytest.fixture(scope="module")
def registry(tmp_path_factory) -> tuple[str, MlflowClient]:
    workdir = tmp_path_factory.mktemp("registry")
    tracking_uri = f"sqlite:///{(workdir / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(tracking_uri)
    return tracking_uri, MlflowClient(tracking_uri=tracking_uri)


@pytest.fixture(scope="module")
def pipeline():
    frame = pd.read_csv(GOLD_DATASET)
    bundle = build_features(frame, test_fraction=0.2, random_state=42)
    model = Pipeline(
        [
            ("preprocessor", bundle.preprocessor),
            ("classifier", RandomForestClassifier(n_estimators=15, random_state=42)),
        ]
    )
    model.fit(bundle.X_train, bundle.y_train)
    return model


def log_run(model, score: float, run_name: str) -> str:
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_metric("test_macro_f1", score)
        mlflow.sklearn.log_model(
            model, artifact_path="model", serialization_format="pickle"
        )
        return run.info.run_id


def run_promote(args: list[str], tracking_uri: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["MLFLOW_TRACKING_URI"] = tracking_uri
    env["MLFLOW_DISABLE_AGENT_HINT"] = "1"
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "src"), existing])
    return subprocess.run(
        [sys.executable, str(PROMOTE_SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO_ROOT,
    )


def test_first_registered_version_is_marked_as_baseline(registry, pipeline):
    tracking_uri, client = registry
    run_id = log_run(pipeline, 0.41, "candidate-baseline")

    result = run_promote(["--run-id", run_id], tracking_uri)
    assert result.returncode == 0, result.stderr

    challenger = client.get_model_version_by_alias(MODEL_NAME, "challenger")
    baseline = client.get_model_version_by_alias(MODEL_NAME, "baseline")
    assert int(baseline.version) == 1
    assert int(challenger.version) == 1
    assert "baseline" in result.stdout
    assert client.get_model_version(MODEL_NAME, "1").tags["selection_metric"] == "test_macro_f1"


def test_promotion_requires_human_review(registry, pipeline):
    tracking_uri, client = registry
    run_id = log_run(pipeline, 0.42, "candidate-unreviewed")

    result = run_promote(["--run-id", run_id, "--promote-to-champion"], tracking_uri)
    assert result.returncode == 2
    assert "--confirm-reviewed" in result.stderr


def test_promotion_refuses_a_worse_challenger(registry, pipeline):
    tracking_uri, client = registry
    champion_run = log_run(pipeline, 0.55, "champion-run")
    promoted = run_promote(
        ["--run-id", champion_run, "--promote-to-champion", "--confirm-reviewed",
         "--force"],
        tracking_uri,
    )
    assert promoted.returncode == 0, promoted.stderr
    champion = client.get_model_version_by_alias(MODEL_NAME, "champion")
    assert champion.version is not None

    worse_run = log_run(pipeline, 0.10, "worse-run")
    worse = run_promote(
        ["--run-id", worse_run, "--promote-to-champion", "--confirm-reviewed"],
        tracking_uri,
    )
    assert worse.returncode == 2
    assert "no supera al champion" in worse.stderr
    assert int(client.get_model_version_by_alias(MODEL_NAME, "champion").version) == int(
        champion.version
    )


def test_challenger_alias_points_to_the_latest_candidate(registry, pipeline):
    tracking_uri, client = registry
    run_id = log_run(pipeline, 0.44, "latest-candidate")
    result = run_promote(["--run-id", run_id], tracking_uri)
    assert result.returncode == 0, result.stderr

    challenger = client.get_model_version_by_alias(MODEL_NAME, "challenger")
    latest = max(
        client.search_model_versions(f"name='{MODEL_NAME}'"),
        key=lambda version: int(version.version),
    )
    assert challenger.version == latest.version
    assert "challenger" in result.stdout
