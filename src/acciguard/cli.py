"""Puntos de entrada empaquetados del proyecto (``acciguard ...``).

Comandos paralelos a los de ``scripts/`` para que el paquete instalado desde
PyPI sea ejecutable sin necesidad de clonar el repositorio.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_MODEL_URI = "models:/AcciGuardVulnerabilidad@champion"
DEFAULT_BASELINE = "config/drift_baseline.json"


def _cmd_train(args: argparse.Namespace) -> int:
    from acciguard.models.train import train

    run_id = train(args.data_path, tracking_uri=args.tracking_uri)
    print(f"Entrenamiento registrado en MLflow; mejor run: {run_id}")
    return 0


def _cmd_predict(args: argparse.Namespace) -> int:
    import mlflow.sklearn
    import pandas as pd

    from acciguard.features.build_features import FEATURE_COLUMNS, make_model_frame

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    rows = payload if isinstance(payload, list) else [payload]
    frame = make_model_frame(pd.DataFrame(rows))
    model = mlflow.sklearn.load_model(args.model_uri)
    predictions = model.predict(frame[FEATURE_COLUMNS])
    print(
        json.dumps(
            {"model_uri": args.model_uri, "predictions": list(predictions)},
            ensure_ascii=False,
        )
    )
    return 0


def _cmd_build_baseline(args: argparse.Namespace) -> int:
    import pandas as pd

    from acciguard.features.build_features import FEATURE_COLUMNS
    from acciguard.observability.drift import build_baseline

    frame = pd.read_csv(args.data)
    baseline = build_baseline(frame, FEATURE_COLUMNS)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(baseline, indent=2), encoding="utf-8")
    print(f"Baseline de drift escrito en {output}")
    return 0


def _cmd_check_drift(args: argparse.Namespace) -> int:
    import pandas as pd

    from acciguard.observability.drift import evaluate_drift

    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    frame = pd.read_csv(args.data)
    result = evaluate_drift(baseline, frame, threshold=args.threshold)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["drifted"]:
        print(
            "ALERTA: drift detectado. Aplica la estrategia de reentrenamiento "
            "documentada en docs/operacion.md.",
            file=sys.stderr,
        )
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="acciguard", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    train_parser = commands.add_parser("train", help="Entrena y registra los candidatos")
    train_parser.add_argument("--data-path", required=True)
    train_parser.add_argument("--tracking-uri", default=None)
    train_parser.set_defaults(func=_cmd_train)

    predict_parser = commands.add_parser("predict", help="Predice desde un JSON")
    predict_parser.add_argument("--input", required=True, help="Fichero JSON (objeto o lista)")
    predict_parser.add_argument("--model-uri", default=DEFAULT_MODEL_URI)
    predict_parser.set_defaults(func=_cmd_predict)

    baseline_parser = commands.add_parser(
        "build-baseline", help="Construye el baseline de drift desde el Gold"
    )
    baseline_parser.add_argument("--data", default="data/gold/accidentalidad_burgos_gold.csv")
    baseline_parser.add_argument("--output", default=DEFAULT_BASELINE)
    baseline_parser.set_defaults(func=_cmd_build_baseline)

    drift_parser = commands.add_parser("check-drift", help="Mide drift frente al baseline")
    drift_parser.add_argument("--baseline", default=DEFAULT_BASELINE)
    drift_parser.add_argument("--data", required=True)
    drift_parser.add_argument("--threshold", type=float, default=0.2)
    drift_parser.set_defaults(func=_cmd_check_drift)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
