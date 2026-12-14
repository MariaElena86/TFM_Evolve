from __future__ import annotations

import argparse

from acciguard.data.pipeline import load_gold


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Valida y publica a Gold un CSV ya integrado según el contrato AcciGuard."
    )
    parser.add_argument("source", help="CSV integrado con el contrato Gold")
    parser.add_argument("--destination", default="data/gold")
    args = parser.parse_args()
    print(load_gold(args.source, args.destination))


if __name__ == "__main__":
    main()
