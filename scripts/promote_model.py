from __future__ import annotations

import argparse
import json
import os

import mlflow
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient

CHAMPION_ALIAS = "champion"
CHALLENGER_ALIAS = "challenger"
BASELINE_ALIAS = "baseline"
SELECTION_METRIC = "test_macro_f1"


def _metric_of_version(client: MlflowClient, name: str, version: str) -> float | None:
    """Recupera la métrica de selección del run que originó una versión."""
    try:
        model_version = client.get_model_version(name, version)
        if not model_version.run_id:
            return None
        run = client.get_run(model_version.run_id)
        return run.data.metrics.get(SELECTION_METRIC)
    except MlflowException:
        return None


def compare_challenger_vs_champion(
    client: MlflowClient, name: str, challenger_score: float
) -> dict:
    """Compara la métrica de la candidata con la del modelo en producción."""
    try:
        champion = client.get_model_version_by_alias(name, CHAMPION_ALIAS)
    except MlflowException:
        return {
            "champion_exists": False,
            "champion_version": None,
            "champion_score": None,
            "challenger_score": round(challenger_score, 6),
            "improves": True,
            "note": "Sin champion previo: la primera candidata se promueve como referencia.",
        }

    champion_score = _metric_of_version(client, name, champion.version)
    improves = champion_score is None or challenger_score > champion_score
    return {
        "champion_exists": True,
        "champion_version": champion.version,
        "champion_score": None if champion_score is None else round(champion_score, 6),
        "challenger_score": round(challenger_score, 6),
        "improves": bool(improves),
        "note": (
            "La candidata supera al champion."
            if improves
            else f"La candidata NO supera al champion ({SELECTION_METRIC})."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Registra un run revisado como candidata (alias challenger), lo compara "
            "con el champion y, opcionalmente, lo promueve a production."
        )
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model-name", default="AcciGuardVulnerabilidad")
    parser.add_argument(
        "--promote-to-champion",
        action="store_true",
        help="Asigna alias champion; usar solo después de una revisión humana.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Promueve aunque la candidata no supere al champion actual.",
    )
    parser.add_argument("--confirm-reviewed", action="store_true")
    args = parser.parse_args()

    if args.promote_to_champion and not args.confirm_reviewed:
        parser.error("--promote-to-champion requiere --confirm-reviewed")

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    run = client.get_run(args.run_id)
    if run.info.status != "FINISHED" or SELECTION_METRIC not in run.data.metrics:
        parser.error(f"El run debe estar FINISHED y contener la métrica {SELECTION_METRIC}")

    challenger_score = run.data.metrics[SELECTION_METRIC]
    model_version = mlflow.register_model(
        model_uri=f"runs:/{args.run_id}/model",
        name=args.model_name,
    )
    version = str(model_version.version)

    client.set_registered_model_alias(args.model_name, CHALLENGER_ALIAS, version)
    comparison = compare_challenger_vs_champion(client, args.model_name, challenger_score)

    if int(version) == 1:
        client.set_registered_model_alias(args.model_name, BASELINE_ALIAS, version)
        client.set_model_version_tag(args.model_name, version, "role", "baseline")
        print(f"Primera versión registrada: se marca como baseline ({args.model_name} v{version})")

    client.set_model_version_tag(args.model_name, version, "selection_metric", SELECTION_METRIC)
    client.set_model_version_tag(
        args.model_name, version, "selection_metric_value", str(round(challenger_score, 6))
    )

    print(f"Versión candidata registrada: {args.model_name} v{version} ({CHALLENGER_ALIAS})")
    print(json.dumps(comparison, ensure_ascii=False, indent=2))

    if args.promote_to_champion:
        if not comparison["improves"] and not args.force:
            parser.error(
                "La candidata no supera al champion actual; usa --force para promoverla igualmente."
            )
        client.set_registered_model_alias(args.model_name, CHAMPION_ALIAS, version)
        print(f"Promovida a champion tras confirmación: v{version}")
    else:
        print(
            "Promoción pendiente: ejecuta de nuevo con "
            "`--promote-to-champion --confirm-reviewed` cuando la revisión humana la apruebe."
        )


if __name__ == "__main__":
    main()
