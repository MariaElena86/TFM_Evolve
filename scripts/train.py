from __future__ import annotations

import argparse

from acciguard.models.train import train


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrena y compara modelos de AcciGuard.")
    parser.add_argument(
        "--data-path",
        default="data/gold/accidentalidad_burgos_gold.csv",
        help="Dataset Gold versionado; contrato en src/acciguard/data/pipeline.py.",
    )
    parser.add_argument("--tracking-uri", default=None)
    args = parser.parse_args()
    run_id = train(args.data_path, tracking_uri=args.tracking_uri)
    print(f"Entrenamiento registrado en MLflow; mejor run: {run_id}")


if __name__ == "__main__":
    main()
