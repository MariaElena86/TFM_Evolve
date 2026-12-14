from __future__ import annotations

import argparse

from acciguard.data.pipeline import extract_bronze


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingesta un fichero inmutable en Bronze.")
    parser.add_argument("source")
    parser.add_argument("--destination", default="data/bronze")
    args = parser.parse_args()
    print(extract_bronze(args.source, args.destination))


if __name__ == "__main__":
    main()
