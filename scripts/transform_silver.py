from __future__ import annotations

import argparse

from acciguard.data.pipeline import transform_silver


def main() -> None:
    parser = argparse.ArgumentParser(description="Normaliza un CSV de Bronze hacia Silver.")
    parser.add_argument("source")
    parser.add_argument("--destination", default="data/silver")
    args = parser.parse_args()
    print(transform_silver(args.source, args.destination))


if __name__ == "__main__":
    main()
