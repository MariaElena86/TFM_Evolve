from __future__ import annotations

import argparse
from pathlib import Path

from acciguard.data.pipeline import sha256_file

DATA_EXTENSIONS = {".csv", ".xlsx", ".parquet"}


def collect_data_files(root: Path) -> list[Path]:
    """Devuelve los ficheros de datos de todas las capas, ordenados y sin duplicados."""
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix.lower() in DATA_EXTENSIONS
        and not path.name.startswith(".")
    )


def build_manifest(root: Path, output: Path) -> Path:
    lines = [
        "# SHA-256 de las capas de datos del proyecto.",
        "# Solo data/gold está versionado en Git; el resto se recupera de la fuente",
        "# (DGT) y su hash permite comprobar que la copia local no se ha alterado.",
        "# Regenerar con: python scripts/build_data_manifest.py",
        "",
    ]
    for path in collect_data_files(root):
        relative = path.relative_to(root.parent).as_posix()
        lines.append(f"{sha256_file(path)}  {relative}")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera el catálogo de hashes de integridad de los datos."
    )
    parser.add_argument("--root", default="data")
    parser.add_argument("--output", default="data/manifest.sha256")
    args = parser.parse_args()

    root = Path(args.root)
    output = Path(args.output)
    manifest = build_manifest(root, output)
    entries = [
        line for line in manifest.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]
    print(f"Manifiesto escrito en {manifest} con {len(entries)} entradas")


if __name__ == "__main__":
    main()
