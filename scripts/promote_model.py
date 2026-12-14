from __future__ import annotations

import argparse
import os

import mlflow
from mlflow.tracking import MlflowClient


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Registra un run revisado y, opcionalmente, lo promueve a champion."
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model-name", default="AcciGuardVulnerabilidad")
    parser.add_argument(
        "--promote-to-champion",
        action="store_true",
        help="Asigna alias champion; usar solo después de una revisión humana.",
    )
    parser.add_argument("--confirm-reviewed", action="store_true")
    args = parser.parse_args()

    if args.promote_to_champion and not args.confirm_reviewed:
        parser.error("--promote-to-champion requiere --confirm-reviewed")

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    run = client.get_run(args.run_id)
    if run.info.status != "FINISHED" or "test_macro_f1" not in run.data.metrics:
        parser.error("El run debe estar FINISHED y contener la métrica test_macro_f1")

    model_version = mlflow.register_model(
        model_uri=f"runs:/{args.run_id}/model",
        name=args.model_name,
    )
    client.set_registered_model_alias(
        args.model_name, "candidate", model_version.version
    )
    print(f"Versión candidata registrada: {args.model_name} v{model_version.version}")

    if args.promote_to_champion:
        client.set_registered_model_alias(
            args.model_name, "champion", model_version.version
        )
        print(f"Promovida a champion tras confirmación: v{model_version.version}")


if __name__ == "__main__":
    main()
